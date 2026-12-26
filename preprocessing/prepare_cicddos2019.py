import json
import os
import h5py
import numpy as np
import pandas as pd
from scipy.spatial.distance import jensenshannon
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import MinMaxScaler

SEED = 42
NUM_CLIENTS = 6
WINDOW_SIZE = 10  # Chuẩn LUCID: (N, 10, 11)

# 11 đặc trưng header/thời gian mạng gần nhất với LUCID
SELECTED_FEATURES = [
    "Protocol",
    "Flow Duration",
    "Flow IAT Mean",
    "Packet Length Min",
    "Packet Length Max",
    "Packet Length Mean",
    "Fwd Header Length",
    "SYN Flag Count",
    "ACK Flag Count",
    "RST Flag Count",
    "Init Fwd Win Bytes",
]

# Mapping đúng 6 lớp tấn công trong Build_Plan.md + Benign
LABEL_MAP = {
    "Benign": 0,
    "Syn": 1,
    "UDP": 2,
    "DrDoS_UDP": 2,
    "DrDoS_DNS": 3,
    "DrDoS_NTP": 4,
    "LDAP": 5,
    "DrDoS_LDAP": 5,
    "WebDDoS": 6,
}

CLASS_NAMES = ["Benign", "Syn", "UDP", "DNS", "NTP", "LDAP", "WebDDoS"]

# Giới hạn số dòng thô mỗi lớp để cân bằng và train nhanh trên CPU
MAX_ROWS_PER_CLASS = {
    0: 40000,  # Benign -> ~4000 windows
    1: 12000,  # Syn    -> ~1200 windows
    2: 12000,  # UDP    -> ~1200 windows
    3: 3669,   # DNS    -> ~366 windows
    4: 12000,  # NTP    -> ~1200 windows
    5: 3346,   # LDAP   -> ~334 windows
    6: 51,     # WebDDoS (sliding stride=1) -> 42 windows
}


def save_h5(filepath: str, X: np.ndarray, y: np.ndarray) -> None:
    os.makedirs(os.path.dirname(filepath), exist_ok=True)
    with h5py.File(filepath, "w") as f:
        f.create_dataset("X", data=X.astype(np.float32), dtype="float32")
        f.create_dataset("y", data=y.astype(np.int32), dtype="int32")


def make_windows(arr: np.ndarray, class_id: int, window_size: int = WINDOW_SIZE):
    stride = 1 if class_id == 6 else window_size  # riêng WebDDoS ít mẫu nên dùng stride=1
    if len(arr) < window_size:
        return np.empty((0, window_size, arr.shape[1]), dtype=np.float32)
    windows = [arr[i : i + window_size] for i in range(0, len(arr) - window_size + 1, stride)]
    return np.stack(windows, axis=0).astype(np.float32)


def compute_avg_jsd(client_y_list, num_classes=len(CLASS_NAMES)) -> float:
    dists = []
    for y_c in client_y_list:
        counts = np.bincount(y_c, minlength=num_classes).astype(np.float64)
        dists.append(counts / (counts.sum() + 1e-12))
    jsds = [
        float(jensenshannon(dists[i], dists[j], base=2.0))
        for i in range(len(dists))
        for j in range(i + 1, len(dists))
    ]
    return float(np.mean(jsds))


def split_iid(y_multi, num_clients, rng):
    idx = rng.permutation(len(y_multi))
    return [arr for arr in np.array_split(idx, num_clients)]


def split_moderate_non_iid(y_multi, num_clients, rng, alpha=0.5):
    client_idxs = [[] for _ in range(num_clients)]
    for c in np.unique(y_multi):
        c_idx = np.where(y_multi == c)[0]
        rng.shuffle(c_idx)
        props = rng.dirichlet(np.repeat(alpha, num_clients))
        cuts = (np.cumsum(props) * len(c_idx)).astype(int)[:-1]
        for cid, chunk in enumerate(np.split(c_idx, cuts)):
            client_idxs[cid].extend(chunk.tolist())
    return [np.array(x, dtype=np.int64) for x in client_idxs]


def split_extreme_non_iid(y_multi, num_clients, rng):
    client_idxs = [[] for _ in range(num_clients)]
    benign_idx = np.where(y_multi == 0)[0]
    rng.shuffle(benign_idx)
    for cid, chunk in enumerate(np.array_split(benign_idx, num_clients)):
        client_idxs[cid].extend(chunk.tolist())

    attack_classes = [c for c in sorted(np.unique(y_multi)) if c > 0]
    for i, c in enumerate(attack_classes):
        c_idx = np.where(y_multi == c)[0]
        rng.shuffle(c_idx)
        client_idxs[i % num_clients].extend(c_idx.tolist())
    return [np.array(x, dtype=np.int64) for x in client_idxs]


def save_scenario(name, client_idxs, X_tv, yb_tv, ym_tv, X_test, yb_test, ym_test, out_root):
    scen_dir = os.path.join(out_root, name)
    os.makedirs(scen_dir, exist_ok=True)

    # Lưu global_test.h5 đúng contract + nhãn đa lớp riêng phục vụ vẽ fig4
    save_h5(os.path.join(scen_dir, "global_test.h5"), X_test, yb_test)
    np.save(os.path.join(scen_dir, "global_test_attack_labels.npy"), ym_test.astype(np.int32))

    stats = {"scenario": name, "clients": {}}
    y_list = []
    for cid, idxs in enumerate(client_idxs):
        X_c, yb_c, ym_c = X_tv[idxs], yb_tv[idxs], ym_tv[idxs]
        tr_idx, va_idx = train_test_split(
            np.arange(len(idxs)), test_size=0.2, random_state=SEED + cid, shuffle=True
        )
        save_h5(os.path.join(scen_dir, f"client_{cid}_train.h5"), X_c[tr_idx], yb_c[tr_idx])
        save_h5(os.path.join(scen_dir, f"client_{cid}_val.h5"), X_c[va_idx], yb_c[va_idx])

        counts = np.bincount(ym_c, minlength=len(CLASS_NAMES)).tolist()
        stats["clients"][f"client_{cid}"] = {
            "total": int(len(idxs)),
            "train": int(len(tr_idx)),
            "val": int(len(va_idx)),
            "class_counts": {CLASS_NAMES[i]: int(counts[i]) for i in range(len(CLASS_NAMES))},
        }
        y_list.append(ym_c)

    stats["avg_jsd"] = round(compute_avg_jsd(y_list), 4)
    print(f"[OK] {name:18s} | avg JSD = {stats['avg_jsd']:.4f} | -> {scen_dir}")
    return stats


def main():
    csv_path = os.path.join("dataset", "raw", "cicddos2019_dataset.csv")
    out_root = "dataset"
    stats_path = os.path.join("results", "data_stats.json")
    os.makedirs("results", exist_ok=True)

    print(f"[INFO] Reading {csv_path} ...")
    df = pd.read_csv(csv_path)
    df = df[df["Label"].isin(LABEL_MAP.keys())].copy()
    df["class_id"] = df["Label"].map(LABEL_MAP).astype(np.int32)

    # Làm sạch Inf / NaN
    X_raw = df[SELECTED_FEATURES].replace([np.inf, -np.inf], np.nan).fillna(0.0).to_numpy(dtype=np.float32)
    y_cls_raw = df["class_id"].to_numpy(dtype=np.int32)

    rng = np.random.default_rng(SEED)
    all_X, all_ym = [], []
    print("[INFO] Building (N, 10, 11) windows per class:")
    for cid in range(len(CLASS_NAMES)):
        c_idx = np.where(y_cls_raw == cid)[0]
        max_n = MAX_ROWS_PER_CLASS[cid]
        if len(c_idx) > max_n:
            c_idx = rng.choice(c_idx, size=max_n, replace=False)
        X_win = make_windows(X_raw[c_idx], cid, WINDOW_SIZE)
        y_win = np.full((len(X_win),), cid, dtype=np.int32)
        all_X.append(X_win)
        all_ym.append(y_win)
        print(f"       - {CLASS_NAMES[cid]:8s} ({cid}): {len(c_idx):6d} rows -> {len(X_win):5d} windows")

    X = np.concatenate(all_X, axis=0)
    y_multi = np.concatenate(all_ym, axis=0)
    y_bin = (y_multi > 0).astype(np.int32)

    X_tv, X_test, yb_tv, yb_test, ym_tv, ym_test = train_test_split(
        X, y_bin, y_multi, test_size=0.2, random_state=SEED, stratify=y_multi
    )

    # Fit MinMaxScaler CHỈ trên tập Train/Val (đúng Integration Contract)
    n_tv, n_pkt, n_feat = X_tv.shape
    scaler = MinMaxScaler(feature_range=(0.0, 1.0))
    X_tv = scaler.fit_transform(X_tv.reshape(-1, n_feat)).reshape(n_tv, n_pkt, n_feat).astype(np.float32)
    X_test = np.clip(
        scaler.transform(X_test.reshape(-1, n_feat)).reshape(len(X_test), n_pkt, n_feat), 0.0, 1.0
    ).astype(np.float32)

    all_stats = {
        "source": "CIC-DDoS2019 (Mendeley DOI: 10.17632/ssnc74xm6r.1 / Kaggle dhoogla/cicddos2019)",
        "selected_features": SELECTED_FEATURES,
        "total_windows": int(len(X)),
        "train_val_windows": int(len(X_tv)),
        "global_test_windows": int(len(X_test)),
        "input_shape": [n_pkt, n_feat],
        "dtype": "float32",
        "class_window_counts": {CLASS_NAMES[i]: int((y_multi == i).sum()) for i in range(len(CLASS_NAMES))},
        "scenarios": {},
    }

    for name, idxs in [
        ("iid", split_iid(ym_tv, NUM_CLIENTS, rng)),
        ("moderate_non_iid", split_moderate_non_iid(ym_tv, NUM_CLIENTS, rng, alpha=0.5)),
        ("extreme_non_iid", split_extreme_non_iid(ym_tv, NUM_CLIENTS, rng)),
    ]:
        all_stats["scenarios"][name] = save_scenario(
            name, idxs, X_tv, yb_tv, ym_tv, X_test, yb_test, ym_test, out_root
        )

    with open(stats_path, "w", encoding="utf-8") as f:
        json.dump(all_stats, f, indent=2, ensure_ascii=False)
    print(f"[DONE] Saved stats -> {stats_path}")


if __name__ == "__main__":
    main()