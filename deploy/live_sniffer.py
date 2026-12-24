import argparse
import cmd
import json
import os
import subprocess
import time
from collections import defaultdict
from datetime import datetime, timezone
from typing import Optional

import numpy as np

from deploy.mitigator import IPBlockMitigator

TIME_WINDOW = 10.0
MAX_PACKETS = 10
NUM_FEATURES = 11

TSHARK_FIELDS = [
    "-e", "frame.time_epoch",
    "-e", "ip.src",
    "-e", "ip.dst",
    "-e", "ip.proto",
    "-e", "tcp.srcport",
    "-e", "tcp.dstport",
    "-e", "udp.srcport",
    "-e", "udp.dstport",
    "-e", "frame.len",
    "-e", "ip.flags",
    "-e", "tcp.len",
    "-e", "tcp.ack",
    "-e", "tcp.flags",
    "-e", "tcp.window_size_value",
    "-e", "udp.length",
    "-e", "icmp.type",
]


def _to_float(val: str, default: float = 0.0) -> float:
    if not val:
        return default
    val = val.split(",")[0].strip()
    try:
        if val.startswith("0x"):
            return float(int(val, 16))
        return float(val)
    except ValueError:
        return default


def parse_tshark_line(line: str) -> Optional[tuple[tuple, str, list[float], float]]:
    parts = line.rstrip("\n").split("\t")
    if len(parts) < len(TSHARK_FIELDS) // 2:
        return None

    ts = _to_float(parts[0])
    src_ip = parts[1].split(",")[0].strip()
    dst_ip = parts[2].split(",")[0].strip()
    if not src_ip or not dst_ip:
        return None

    proto = _to_float(parts[3])
    sport = _to_float(parts[4] or parts[6])
    dport = _to_float(parts[5] or parts[7])
    pkt_len = _to_float(parts[8])
    ip_flags = _to_float(parts[9])
    tcp_len = _to_float(parts[10])
    tcp_ack = _to_float(parts[11])
    tcp_flags = _to_float(parts[12])
    tcp_win = _to_float(parts[13])
    udp_len = _to_float(parts[14])
    icmp_type = _to_float(parts[15])

    # 11 đặc trưng chuẩn LUCID (đưa xấp xỉ về [0, 1] cho inference online)
    features = [
        0.0,  # inter-arrival time (sẽ tính so với gói đầu của flow)
        min(pkt_len / 1500.0, 1.0),
        min(proto / 255.0, 1.0),
        min(ip_flags / 7.0, 1.0),
        min(proto / 255.0, 1.0),
        min(tcp_len / 1500.0, 1.0),
        min(tcp_ack / 1e6, 1.0),
        min(tcp_flags / 255.0, 1.0),
        min(tcp_win / 65535.0, 1.0),
        min(udp_len / 1500.0, 1.0),
        min(icmp_type / 255.0, 1.0),
    ]
    flow_key = (src_ip, dst_ip, int(sport), int(dport), int(proto))
    return flow_key, src_ip, features, ts


def build_flow_tensor(packets: list[tuple[float, list[float]]]) -> np.ndarray:
    arr = np.zeros((MAX_PACKETS, NUM_FEATURES), dtype=np.float32)
    t0 = packets[0][0]
    for idx, (ts, feat) in enumerate(packets[:MAX_PACKETS]):
        feat_copy = list(feat)
        feat_copy[0] = min(max(ts - t0, 0.0) / TIME_WINDOW, 1.0)
        arr[idx] = feat_copy
    return arr


def load_detector(model_path: str):
    if model_path and os.path.exists(model_path):
        import tensorflow as tf
        print(f"[SNIFFER] Loaded model from {model_path}")
        return tf.keras.models.load_model(model_path)
    print("[SNIFFER] No model file found -> using SYN/UDP burst heuristic fallback for demo.")
    return None


def predict_flow(model, flow_tensor: np.ndarray, pkt_count: int) -> float:
    if model is not None:
        batch = np.expand_dims(flow_tensor, axis=0)
        return float(model.predict(batch, verbose=0).flatten()[0])
    # Fallback nhẹ khi chưa truyền file trọng số .keras/.h5
    syn_like = float(np.mean(flow_tensor[:, 7]))
    rate_score = min(pkt_count / 20.0, 1.0)
    return min(0.99, 0.65 * rate_score + 0.35 * (1.0 if syn_like > 0.0 else 0.2))


def append_alert(log_path: str, payload: dict) -> None:
    os.makedirs(os.path.dirname(log_path), exist_ok=True)
    with open(log_path, "a", encoding="utf-8") as f:
        f.write(json.dumps(payload, ensure_ascii=False) + "\n")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--client-id", default=os.getenv("CLIENT_ID", "client-a"))
    parser.add_argument("--iface", default=os.getenv("IFACE", "eth0"))
    parser.add_argument("--model-path", default=os.getenv("MODEL_PATH", "results/global_model.keras"))
    parser.add_argument("--threshold", type=float, default=float(os.getenv("THRESHOLD", "0.85")))
    parser.add_argument("--block-seconds", type=int, default=int(os.getenv("BLOCK_SECONDS", "300")))
    parser.add_argument("--auto-block", action="store_true")
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()

    model = load_detector(args.model_path)
    mitigator = IPBlockMitigator(block_seconds=args.block_seconds, dry_run=args.dry_run)
    alert_log = os.path.join("results", f"live_alerts_{args.client_id}.jsonl")

    cmd = ["tshark", "-l", "-n", "-i", args.iface, "-T", "fields", "-E", "separator=\t"] + TSHARK_FIELDS
    print(f"[SNIFFER] Listening on {args.iface} ({args.client_id}) | threshold={args.threshold} | auto_block={args.auto_block}")
    proc = subprocess.Popen(cmd, stdout=subprocess.PIPE, text=True, bufsize=1)
    flows: dict[tuple, list[tuple[float, list[float]]]] = defaultdict(list)
    window_start = time.time()

    try:
        assert proc.stdout is not None
        for line in proc.stdout:
            parsed = parse_tshark_line(line)
            if parsed is not None:
                key, _src_ip, feat, ts = parsed
                flows[key].append((ts, feat))

            now = time.time()
            if now - window_start >= TIME_WINDOW:
                for key, pkts in list(flows.items()):
                    src_ip, dst_ip, sport, dport, proto = key
                    tensor = build_flow_tensor(pkts)
                    prob = predict_flow(model, tensor, len(pkts))
                    print(f"[WINDOW] {src_ip} -> {dst_ip}:{dport} | pkts={len(pkts)} | prob={prob:.2f}")
                    if prob >= args.threshold:
                        blocked = False
                        if args.auto_block:
                            blocked = mitigator.block_ip(src_ip, reason=f"prob={prob:.2f}")
                        event = {
                            "timestamp": datetime.now(timezone.utc).isoformat(),
                            "client_id": args.client_id,
                            "src_ip": src_ip,
                            "dst_ip": dst_ip,
                            "dst_port": dport,
                            "proto": proto,
                            "packets_in_window": len(pkts),
                            "ddos_prob": round(prob, 4),
                            "blocked": blocked,
                        }
                        append_alert(alert_log, event)
                        print(f"[ALERT] {args.client_id}: {src_ip} -> {dst_ip}:{dport} | p={prob:.2f} | blocked={blocked}")
                flows.clear()
                window_start = now
    except KeyboardInterrupt:
        print("\n[SNIFFER] Stopping...")
    finally:
        proc.terminate()


if __name__ == "__main__":
    main()