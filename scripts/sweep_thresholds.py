from __future__ import annotations

import argparse
import csv
import json
import multiprocessing as mp
import os
import sys
from pathlib import Path
from typing import Any

import numpy as np

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from flad.client import FLADClient, load_h5_dataset
from flad.malicious_client import MaliciousFLADClient
from flad.robust_server import RobustFLADServer
from flad.server import FLADServer, discover_client_ids, set_global_seed


def tau_tag(tau: float) -> str:
    return str(tau).replace("-", "neg").replace(".", "p")


def parse_int_list(raw: str | None) -> list[int]:
    if not raw:
        return []
    items: list[int] = []
    for part in raw.replace(",", " ").split():
        part = part.strip()
        if part:
            items.append(int(part))
    return items


def _param_label(row: dict[str, Any]) -> str:
    mode = str(row.get("attack_mode", ""))
    if mode == "stealth_blend":
        return f"alpha={row.get('stealth_alpha', '')}"
    if mode == "scaled_flip":
        return f"scale={row.get('scale_factor', '')}"
    if mode == "clean":
        return "clean"
    return "label_flip"


class StealthMaliciousFLADClient(MaliciousFLADClient):
    """Adversarial client supporting label-flip, stealth blending, and scaled poisoning."""

    def __init__(
        self,
        *args: Any,
        spoofed_val_f1: float = 0.01,
        label_flip: bool = True,
        attack_mode: str = "label_flip",
        stealth_alpha: float = 0.35,
        scale_factor: float = 1.0,
        spoof_honest_f1: bool = False,
        **kwargs: Any,
    ) -> None:
        super().__init__(*args, spoofed_val_f1=spoofed_val_f1, label_flip=label_flip, **kwargs)
        self.attack_mode = attack_mode
        self.stealth_alpha = float(stealth_alpha)
        self.scale_factor = float(scale_factor)
        self.spoof_honest_f1 = bool(spoof_honest_f1)

    def evaluate_local(self, global_weights: list[np.ndarray], batch_size: int = 256) -> dict[str, Any]:
        if not self.spoof_honest_f1:
            return super().evaluate_local(global_weights, batch_size=batch_size)
        metrics = super(MaliciousFLADClient, self).evaluate_local(global_weights, batch_size=batch_size)
        metrics["validation_spoofed"] = True
        return metrics

    def train_local(
        self,
        global_weights: list[np.ndarray],
        epochs: int,
        batch_size: int = 64,
        verbose: int = 0,
    ) -> dict[str, Any]:
        if self.attack_mode == "label_flip" or not self.label_flip:
            return super().train_local(global_weights, epochs=epochs, batch_size=batch_size, verbose=verbose)

        honest_update = super(MaliciousFLADClient, self).train_local(
            global_weights, epochs=epochs, batch_size=batch_size, verbose=verbose
        )

        original_y = self.y_train
        try:
            self.y_train = (1 - original_y).astype(np.int32, copy=False)
            poison_update = super(MaliciousFLADClient, self).train_local(
                global_weights, epochs=epochs, batch_size=batch_size, verbose=verbose
            )
        finally:
            self.y_train = original_y

        blended_weights: list[np.ndarray] = []
        for g, h_w, p_w in zip(global_weights, honest_update["weights"], poison_update["weights"]):
            g_arr = np.asarray(g, dtype=np.float64)
            h_delta = np.asarray(h_w, dtype=np.float64) - g_arr
            p_delta = np.asarray(p_w, dtype=np.float64) - g_arr
            if self.attack_mode == "stealth_blend":
                delta = (1.0 - self.stealth_alpha) * h_delta + self.stealth_alpha * p_delta
            elif self.attack_mode == "scaled_flip":
                delta = self.scale_factor * p_delta
            else:
                raise ValueError(f"Unsupported attack_mode: {self.attack_mode}")
            blended_weights.append((g_arr + delta).astype(np.asarray(g).dtype))

        honest_update["weights"] = blended_weights
        honest_update["poisoned"] = True
        honest_update["attack"] = self.attack_mode
        return honest_update


def build_clients(
    ids: list[int],
    data_dir: str,
    model: str,
    lr: float,
    threshold: float,
    seed: int,
    malicious_ids: list[int],
    spoofed_val_f1: float,
    label_flip: bool,
    attack_mode: str = "label_flip",
    stealth_alpha: float = 0.35,
    scale_factor: float = 1.0,
    spoof_honest_f1: bool = False,
) -> list[FLADClient]:
    mal_set = set(malicious_ids)
    clients: list[FLADClient] = []
    for cid in ids:
        if cid in mal_set:
            clients.append(
                StealthMaliciousFLADClient(
                    client_id=cid,
                    data_dir=data_dir,
                    model_type=model,
                    lr=lr,
                    threshold=threshold,
                    seed=seed,
                    spoofed_val_f1=spoofed_val_f1,
                    label_flip=label_flip,
                    attack_mode=attack_mode,
                    stealth_alpha=stealth_alpha,
                    scale_factor=scale_factor,
                    spoof_honest_f1=spoof_honest_f1,
                )
            )
        else:
            clients.append(
                FLADClient(
                    client_id=cid,
                    data_dir=data_dir,
                    model_type=model,
                    lr=lr,
                    threshold=threshold,
                    seed=seed,
                )
            )
    return clients


def summarize_run(
    label: str,
    threshold_val: float | None,
    result: dict[str, Any],
    mal_ids: list[int],
    seed: int,
    attack_mode: str,
    stealth_alpha: float,
    scale_factor: float,
) -> dict[str, Any]:
    rounds = result.get("rounds", [])
    last = rounds[-1] if rounds else {}
    tail = rounds[-min(5, len(rounds)) :] if rounds else []
    f1_series = [float(r["global_test_f1"]) for r in rounds if "global_test_f1" in r]

    mal_rejected = 0
    mal_quar_or_def = 0
    honest_rejected = 0
    skipped_rounds = 0
    mal_int_set = {int(cid) for cid in mal_ids}
    mal_strs = {str(cid) for cid in mal_ids}

    for r in rounds:
        if r.get("skipped_update"):
            skipped_rounds += 1
        for cid in r.get("rejected_clients", []):
            if str(cid) in mal_strs:
                mal_rejected += 1
            else:
                honest_rejected += 1

        blocked_in_round = {
            int(cid)
            for cid in (
                list(r.get("quarantined_clients", []))
                + list(r.get("spoof_deferred_clients", []))
            )
        }
        mal_quar_or_def += len(blocked_in_round & mal_int_set)

    best_f1 = float(np.max(f1_series)) if f1_series else np.nan
    best_f1_round = int(np.argmax(f1_series)) + 1 if f1_series else -1

    return {
        "seed": seed,
        "attack_mode": attack_mode,
        "stealth_alpha": stealth_alpha if attack_mode == "stealth_blend" else "",
        "scale_factor": scale_factor if attack_mode == "scaled_flip" else "",
        "malicious_ids": ",".join(str(c) for c in mal_ids),
        "num_malicious": len(mal_ids),
        "variant": label,
        "cosine_threshold": "" if threshold_val is None else threshold_val,
        "final_f1": last.get("global_test_f1", np.nan),
        "best_f1": best_f1,
        "best_f1_round": best_f1_round,
        "final_fpr": last.get("global_test_fpr", np.nan),
        "tail_mean_f1": float(np.mean([r["global_test_f1"] for r in tail])) if tail else np.nan,
        "tail_mean_fpr": float(np.mean([r["global_test_fpr"] for r in tail])) if tail else np.nan,
        "mal_rejected_events": mal_rejected,
        "mal_quarantined_or_deferred_events": mal_quar_or_def,
        "honest_rejected_events": honest_rejected,
        "skipped_rounds": skipped_rounds,
    }


def _run_job_process(job: dict[str, Any]) -> tuple[int, dict[str, Any], str]:
    """Chạy đúng 1 job (1 seed x 1 kịch bản x 1 ngưỡng/baseline) trong 1 process độc lập."""
    if job.get("tf_intra_threads") is not None:
        os.environ["TF_NUM_INTRAOP_THREADS"] = str(job["tf_intra_threads"])
    if job.get("tf_inter_threads") is not None:
        os.environ["TF_NUM_INTEROP_THREADS"] = str(job["tf_inter_threads"])
    os.environ.setdefault("TF_CPP_MIN_LOG_LEVEL", "2")

    seed = int(job["seed"])
    set_global_seed(seed)

    ids = discover_client_ids(job["data_dir"])
    test_path = Path(job["test_file"]) if job["test_file"] else Path(job["data_dir"]) / "global_test.h5"
    X_test, y_test = load_h5_dataset(test_path)

    common = dict(
        X_test=X_test,
        y_test=y_test,
        model_type=job["model"],
        lr=job["lr"],
        max_epochs=job["max_epochs"],
        batch_size=job["batch_size"],
        eval_batch_size=job["eval_batch_size"],
        threshold=job["threshold"],
        weighted_avg=False,
        patience=0,
        seed=seed,
    )

    mode = job["mode"]
    mal_ids = list(job["malicious_client_ids"])
    out_path = Path(job["output"])
    attack_mode = job["attack_mode"]
    stealth_alpha = float(job["stealth_alpha"])
    scale_factor = float(job["scale_factor"])
    spoof_honest_f1 = bool(job["spoof_honest_f1"])

    if mode == "clean":
        clients = build_clients(
            ids, job["data_dir"], job["model"], job["lr"], job["threshold"], seed,
            malicious_ids=[], spoofed_val_f1=job["spoofed_val_f1"], label_flip=False,
            attack_mode="label_flip",
        )
        FLADServer(clients=clients, **common).run(
            num_rounds=job["rounds"], scenario="clean", output_path=out_path
        )
    elif mode == "malicious_no_robust":
        clients = build_clients(
            ids, job["data_dir"], job["model"], job["lr"], job["threshold"], seed,
            malicious_ids=mal_ids,
            spoofed_val_f1=job["spoofed_val_f1"],
            label_flip=not job["disable_label_flip"],
            attack_mode=attack_mode,
            stealth_alpha=stealth_alpha,
            scale_factor=scale_factor,
            spoof_honest_f1=spoof_honest_f1,
        )
        FLADServer(clients=clients, **common).run(
            num_rounds=job["rounds"], scenario=f"malicious_no_robust_{attack_mode}", output_path=out_path
        )
    elif mode == "malicious_robust":
        clients = build_clients(
            ids, job["data_dir"], job["model"], job["lr"], job["threshold"], seed,
            malicious_ids=mal_ids,
            spoofed_val_f1=job["spoofed_val_f1"],
            label_flip=not job["disable_label_flip"],
            attack_mode=attack_mode,
            stealth_alpha=stealth_alpha,
            scale_factor=scale_factor,
            spoof_honest_f1=spoof_honest_f1,
        )
        RobustFLADServer(
            clients=clients,
            **common,
            cosine_threshold=job["tau"],
            min_quorum=job["min_quorum"],
            mad_k=job["mad_k"],
            min_fallback_sim=job["min_fallback_sim"],
            warmup_rounds=job["warmup_rounds"],
            quorum_policy=job["quorum_policy"],
            consecutive_skip_limit=job["consecutive_skip_limit"],
            fallback_keep_best_on_stall=job["fallback_keep_best_on_stall"],
            allow_spoof_in_quorum=job["allow_spoof_in_quorum"],
        ).run(
            num_rounds=job["rounds"], scenario=f"malicious_robust_{attack_mode}", output_path=out_path
        )
    else:
        raise ValueError(f"Unknown mode: {mode}")

    return int(job["index"]), job, str(out_path)


def build_aggregate_rows(summary_rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    groups: dict[tuple[Any, ...], list[dict[str, Any]]] = {}
    for row in summary_rows:
        key = (
            row["attack_mode"],
            row["stealth_alpha"],
            row["scale_factor"],
            row["malicious_ids"],
            row["variant"],
            row["cosine_threshold"],
        )
        groups.setdefault(key, []).append(row)

    agg_rows: list[dict[str, Any]] = []
    metrics = ["final_f1", "best_f1", "final_fpr", "tail_mean_f1", "tail_mean_fpr", "skipped_rounds"]
    for key, rows in groups.items():
        attack_mode, alpha, scale, mal_ids, variant, tau = key
        rec: dict[str, Any] = {
            "attack_mode": attack_mode,
            "stealth_alpha": alpha,
            "scale_factor": scale,
            "malicious_ids": mal_ids,
            "variant": variant,
            "cosine_threshold": tau,
            "n_seeds": len(rows),
        }
        for m in metrics:
            vals = np.asarray([float(r[m]) for r in rows], dtype=np.float64)
            rec[f"{m}_mean"] = float(np.mean(vals))
            rec[f"{m}_std"] = float(np.std(vals, ddof=1)) if len(vals) > 1 else 0.0
        rec["mal_rejected_events_sum"] = int(sum(int(r.get("mal_rejected_events", 0)) for r in rows))
        rec["mal_quarantined_or_deferred_events_sum"] = int(
            sum(int(r.get("mal_quarantined_or_deferred_events", 0)) for r in rows)
        )
        agg_rows.append(rec)
    return agg_rows


def build_summary_agg_2(summary_rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Khử trùng lặp quỹ đạo robust bị quarantine từ đầu theo (variant, seed, tau, attack_mode, param)."""
    groups: dict[tuple[Any, ...], list[dict[str, Any]]] = {}
    for row in summary_rows:
        param = _param_label(row)
        key = (
            row["variant"],
            row["seed"],
            row["cosine_threshold"],
            row["attack_mode"],
            param,
        )
        groups.setdefault(key, []).append(row)

    # Xác định các quỹ đạo malicious_robust trùng nhau trong cùng (seed, cosine_threshold)
    seen_robust_traj: set[tuple[Any, ...]] = set()
    dup_flags_by_key: dict[tuple[Any, ...], bool] = {}

    for key in sorted(groups.keys(), key=lambda k: (str(k[0]), int(k[1]), str(k[2]), str(k[3]), str(k[4]))):
        variant, seed, tau, attack_mode, param = key
        rows = groups[key]
        if variant != "malicious_robust":
            dup_flags_by_key[key] = False
            continue

        traj_sig = tuple(
            (
                int(r["seed"]),
                str(r["cosine_threshold"]),
                round(float(r["final_f1"]), 8),
                round(float(r["final_fpr"]), 8),
                round(float(r["tail_mean_f1"]), 8),
                round(float(r["tail_mean_fpr"]), 8),
                int(r.get("mal_quarantined_or_deferred_events", 0)),
                int(r.get("honest_rejected_events", 0)),
                int(r.get("skipped_rounds", 0)),
            )
            for r in rows
        )
        if traj_sig in seen_robust_traj:
            dup_flags_by_key[key] = True
        else:
            seen_robust_traj.add(traj_sig)
            dup_flags_by_key[key] = False

    agg_2_rows: list[dict[str, Any]] = []
    for key in sorted(groups.keys(), key=lambda k: (str(k[0]), int(k[1]), str(k[2]), str(k[3]), str(k[4]))):
        variant, seed, tau, attack_mode, param = key
        rows = groups[key]
        is_deduped = bool(dup_flags_by_key.get(key, False))
        if is_deduped:
            continue

        f1_vals = np.asarray([float(r["final_f1"]) for r in rows], dtype=np.float64)
        fpr_vals = np.asarray([float(r["final_fpr"]) for r in rows], dtype=np.float64)
        tail_f1_vals = np.asarray([float(r["tail_mean_f1"]) for r in rows], dtype=np.float64)
        tail_fpr_vals = np.asarray([float(r["tail_mean_fpr"]) for r in rows], dtype=np.float64)

        agg_2_rows.append({
            "variant": variant,
            "seed": seed,
            "tau": tau,
            "attack_mode": attack_mode,
            "param": param,
            "malicious_ids": rows[0].get("malicious_ids", ""),
            "n_rows": len(rows),
            "final_f1_mean": float(np.mean(f1_vals)),
            "final_fpr_mean": float(np.mean(fpr_vals)),
            "tail_mean_f1": float(np.mean(tail_f1_vals)),
            "tail_mean_fpr": float(np.mean(tail_fpr_vals)),
            "mal_rejected_events": int(sum(int(r.get("mal_rejected_events", 0)) for r in rows)),
            "mal_quarantined_or_deferred_events": int(
                sum(int(r.get("mal_quarantined_or_deferred_events", 0)) for r in rows)
            ),
            "honest_rejected_events": int(sum(int(r.get("honest_rejected_events", 0)) for r in rows)),
            "skipped_rounds": int(sum(int(r.get("skipped_rounds", 0)) for r in rows)),
            "is_deduped_from_quarantine": bool(
                variant == "malicious_robust"
                and any(
                    k[0] == "malicious_robust"
                    and k[1] == seed
                    and k[2] == tau
                    and dup_flags_by_key.get(k, False)
                    for k in groups
                )
            ),
        })
    return agg_2_rows


def _write_csv_and_json(rows: list[dict[str, Any]], csv_path: Path, json_path: Path) -> None:
    if rows:
        fieldnames: list[str] = []
        for r in rows:
            for k in r.keys():
                if k not in fieldnames:
                    fieldnames.append(k)
        with csv_path.open("w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=fieldnames)
            writer.writeheader()
            writer.writerows(rows)
    else:
        csv_path.write_text("", encoding="utf-8")
    json_path.write_text(json.dumps(rows, indent=2), encoding="utf-8")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--data-dir", default="dummy_data")
    parser.add_argument("--test-file", default=None)
    parser.add_argument("--model", default="1D-CNN")
    parser.add_argument("--rounds", type=int, default=20)
    parser.add_argument("--max-epochs", type=int, default=5)
    parser.add_argument("--batch-size", type=int, default=64)
    parser.add_argument("--eval-batch-size", type=int, default=256)
    parser.add_argument("--lr", type=float, default=0.001)
    parser.add_argument("--threshold", type=float, default=0.5)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--seeds", nargs="+", type=int, default=None, help="Danh sách seed (mặc định dùng --seed).")
    parser.add_argument("--malicious-client-id", type=int, default=None)
    parser.add_argument("--malicious-client-ids", type=str, default=None, help="VD: '1' hoặc '1,2,3'.")
    parser.add_argument("--spoofed-val-f1", type=float, default=0.01)
    parser.add_argument("--disable-label-flip", action="store_true")
    parser.add_argument("--attack-modes", nargs="+", default=["label_flip"], choices=["label_flip", "stealth_blend", "scaled_flip"])
    parser.add_argument("--stealth-alphas", nargs="+", type=float, default=[0.35])
    parser.add_argument("--scale-factors", nargs="+", type=float, default=[1.0])
    parser.add_argument("--spoof-honest-f1", action="store_true")
    parser.add_argument("--thresholds", nargs="+", type=float, default=[-0.2, 0.0, 0.02, 0.05, 0.1, 0.2, 0.35, 0.5])
    parser.add_argument("--min-quorum", type=int, default=3)
    parser.add_argument("--mad-k", type=float, default=2.0)
    parser.add_argument("--min-fallback-sim", type=float, default=-0.25)
    parser.add_argument("--warmup-rounds", type=int, default=2)
    parser.add_argument("--quorum-policy", choices=["round_robin", "lowest_f1"], default="round_robin")
    parser.add_argument("--consecutive-skip-limit", type=int, default=3)
    parser.add_argument("--no-stall-recovery", action="store_true")
    parser.add_argument("--allow-spoof-in-quorum", action="store_true")
    parser.add_argument("--skip-clean", action="store_true")
    parser.add_argument("--max-procs", type=int, default=2, help="Giới hạn số process chạy đồng thời (mặc định: 2).")
    parser.add_argument("--tf-intra-threads", type=int, default=1)
    parser.add_argument("--tf-inter-threads", type=int, default=1)
    parser.add_argument("--out-dir", default="results/threshold_sweep")
    args = parser.parse_args()

    seeds = args.seeds if args.seeds else [args.seed]
    mal_ids = parse_int_list(args.malicious_client_ids)
    if not mal_ids and args.malicious_client_id is not None:
        mal_ids = [args.malicious_client_id]
    if not mal_ids:
        raise ValueError("Cần chỉ định --malicious-client-id hoặc --malicious-client-ids.")

    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    base_job = {
        "data_dir": args.data_dir,
        "test_file": args.test_file,
        "model": args.model,
        "rounds": args.rounds,
        "max_epochs": args.max_epochs,
        "batch_size": args.batch_size,
        "eval_batch_size": args.eval_batch_size,
        "lr": args.lr,
        "threshold": args.threshold,
        "malicious_client_ids": mal_ids,
        "spoofed_val_f1": args.spoofed_val_f1,
        "disable_label_flip": args.disable_label_flip,
        "spoof_honest_f1": args.spoof_honest_f1,
        "min_quorum": args.min_quorum,
        "mad_k": args.mad_k,
        "min_fallback_sim": args.min_fallback_sim,
        "warmup_rounds": args.warmup_rounds,
        "quorum_policy": args.quorum_policy,
        "consecutive_skip_limit": args.consecutive_skip_limit,
        "fallback_keep_best_on_stall": not args.no_stall_recovery,
        "allow_spoof_in_quorum": args.allow_spoof_in_quorum,
        "tf_intra_threads": args.tf_intra_threads,
        "tf_inter_threads": args.tf_inter_threads,
    }

    jobs: list[dict[str, Any]] = []
    idx = 0
    mal_tag = "m" + "-".join(str(c) for c in mal_ids)

    for seed in seeds:
        if not args.skip_clean:
            jobs.append({
                **base_job,
                "index": idx,
                "seed": seed,
                "attack_mode": "clean",
                "stealth_alpha": 0.0,
                "scale_factor": 1.0,
                "variant": "clean",
                "mode": "clean",
                "tau": None,
                "output": str(out_dir / f"seed{seed}_clean.json"),
            })
            idx += 1

        for attack_mode in args.attack_modes:
            alphas = args.stealth_alphas if attack_mode == "stealth_blend" else [0.0]
            scales = args.scale_factors if attack_mode == "scaled_flip" else [1.0]
            for alpha in alphas:
                for scale in scales:
                    atk_tag = attack_mode
                    if attack_mode == "stealth_blend":
                        atk_tag += f"_a{tau_tag(alpha)}"
                    elif attack_mode == "scaled_flip":
                        atk_tag += f"_s{tau_tag(scale)}"

                    jobs.append({
                        **base_job,
                        "index": idx,
                        "seed": seed,
                        "attack_mode": attack_mode,
                        "stealth_alpha": alpha,
                        "scale_factor": scale,
                        "variant": "malicious_no_robust",
                        "mode": "malicious_no_robust",
                        "tau": None,
                        "output": str(out_dir / f"seed{seed}_{mal_tag}_{atk_tag}_no_robust.json"),
                    })
                    idx += 1

                    for tau in args.thresholds:
                        jobs.append({
                            **base_job,
                            "index": idx,
                            "seed": seed,
                            "attack_mode": attack_mode,
                            "stealth_alpha": alpha,
                            "scale_factor": scale,
                            "variant": "malicious_robust",
                            "mode": "malicious_robust",
                            "tau": tau,
                            "output": str(out_dir / f"seed{seed}_{mal_tag}_{atk_tag}_robust_tau_{tau_tag(tau)}.json"),
                        })
                        idx += 1

    cpu_cap = max(1, (os.cpu_count() or 2) // 2)
    requested_procs = cpu_cap if args.max_procs is None else max(1, args.max_procs)
    proc_limit = min(len(jobs), requested_procs, 4) if jobs else 1
    ctx = mp.get_context("spawn")
    collected: list[tuple[int, dict[str, Any]]] = []

    print(f"[INFO] Total jobs={len(jobs)}, running with max_procs={proc_limit}")
    with ctx.Pool(processes=proc_limit, maxtasksperchild=1) as pool:
        for job_idx, job, out_str in pool.imap_unordered(_run_job_process, jobs):
            result = json.loads(Path(out_str).read_text(encoding="utf-8"))
            row = summarize_run(
                label=job["variant"],
                threshold_val=job["tau"],
                result=result,
                mal_ids=job["malicious_client_ids"],
                seed=job["seed"],
                attack_mode=job["attack_mode"],
                stealth_alpha=job["stealth_alpha"],
                scale_factor=job["scale_factor"],
            )
            collected.append((job_idx, row))
            print(
                f"[DONE] seed={job['seed']} mode={job['attack_mode']} mal={job['malicious_client_ids']} "
                f"{job['variant']} tau={job['tau']} -> final_f1={row['final_f1']:.4f}, final_fpr={row['final_fpr']:.4f}"
            )

    summary_rows = [row for _, row in sorted(collected, key=lambda x: x[0])]
    csv_path = out_dir / "summary.csv"
    _write_csv_and_json(summary_rows, csv_path, out_dir / "summary.json")

    agg_rows = build_aggregate_rows(summary_rows)
    agg_csv = out_dir / "summary_agg.csv"
    _write_csv_and_json(agg_rows, agg_csv, out_dir / "summary_agg.json")

    agg_2_rows = build_summary_agg_2(summary_rows)
    agg_2_csv = out_dir / "summary_agg_2.csv"
    _write_csv_and_json(agg_2_rows, agg_2_csv, out_dir / "summary_agg_2.json")

    print(
        f"[OK] Saved sweep summary to {csv_path}, aggregate to {agg_csv}, "
        f"and deduped aggregate to {agg_2_csv}"
    )


if __name__ == "__main__":
    main()