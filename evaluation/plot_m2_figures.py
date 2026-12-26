import json
import os
import h5py
import matplotlib.pyplot as plt
import numpy as np
import seaborn as sns
from sklearn.metrics import f1_score, recall_score
from models.detector import build_cnn

# Cấu hình thẩm mỹ chuẩn bài báo IEEE / LaTeX
plt.rcParams.update({
    "font.size": 10.5,
    "axes.titlesize": 12,
    "axes.labelsize": 11,
    "legend.fontsize": 9.5,
    "figure.facecolor": "white",
    "axes.facecolor": "white",
    "axes.grid": True,
    "grid.alpha": 0.3,
    "grid.linestyle": "--",
})

FIG_DIR = os.path.join("evaluation", "figures")
RESULTS_DIR = "results"
CLASS_NAMES = ["Benign", "Syn", "UDP", "DNS", "NTP", "LDAP", "WebDDoS"]
CLIENT_LABELS = [
    "Client 0 (Syn)",
    "Client 1 (UDP)",
    "Client 2 (DNS)",
    "Client 3 (NTP)",
    "Client 4 (LDAP)",
    "Client 5 (WebDDoS)",
]


def load_json(filename: str) -> dict:
    path = os.path.join(RESULTS_DIR, filename)
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def get_series(data: dict, key: str):
    rounds = [r["round"] for r in data["rounds"]]
    values = [r[key] for r in data["rounds"]]
    return rounds, values


def plot_fig1_f1_convergence():
    """Fig 1: Tốc độ hội tụ F1 (Centralized vs FLAD vs FedAvg) trên dữ liệu thật CIC-DDoS2019."""
    cent_cnn = load_json("base_centralized_cnn_extreme.json")
    flad_cnn_ext = load_json("base_flad_cnn_extreme.json")
    fedavg_cnn_ext = load_json("base_fedavg_cnn_extreme.json")
    flad_cnn_mod = load_json("base_flad_cnn_moderate.json")
    fedavg_cnn_mod = load_json("base_fedavg_cnn_moderate.json")
    flad_cnn_iid = load_json("base_flad_cnn_iid.json")
    fedavg_cnn_iid = load_json("base_fedavg_cnn_iid.json")

    fig, axes = plt.subplots(1, 2, figsize=(13, 4.8), sharey=True)

    # Panel trái: Extreme Non-IID (JSD = 0.686)
    ax = axes[0]
    for data, label, color, marker, ls in [
        (cent_cnn, "Centralized (1D-CNN)", "#2C3E50", "s", "--"),
        (flad_cnn_ext, "FLAD (1D-CNN)", "#1F77B4", "o", "-"),
        (fedavg_cnn_ext, "FedAvg (1D-CNN)", "#D62728", "^", "-."),
    ]:
        r, f1 = get_series(data, "global_test_f1")
        ax.plot(r, f1, label=label, color=color, marker=marker, linestyle=ls, linewidth=2.0, markersize=5.5)
    ax.set_title("A. Extreme Non-IID (JSD = 0.6860)")
    ax.set_xlabel("Communication Round")
    ax.set_ylabel("Global Test F1-Score")
    ax.set_xticks(range(1, 16, 2))
    ax.set_ylim(-0.03, 1.05)
    ax.legend(loc="lower right", frameon=True)

    # Panel phải: Moderate Non-IID & IID
    ax = axes[1]
    for data, label, color, marker, ls in [
        (flad_cnn_mod, "FLAD – Moderate Non-IID", "#1F77B4", "o", "-"),
        (fedavg_cnn_mod, "FedAvg – Moderate Non-IID", "#FF7F0E", "^", "--"),
        (flad_cnn_iid, "FLAD – IID", "#2CA02C", "d", "-"),
        (fedavg_cnn_iid, "FedAvg – IID", "#9467BD", "x", ":"),
    ]:
        r, f1 = get_series(data, "global_test_f1")
        ax.plot(r, f1, label=label, color=color, marker=marker, linestyle=ls, linewidth=1.8, markersize=5)
    ax.set_title("B. Moderate Non-IID (0.4966) vs IID (0.0547)")
    ax.set_xlabel("Communication Round")
    ax.set_xticks(range(1, 16, 2))
    ax.legend(loc="lower right", frameon=True)

    fig.suptitle("So sánh tốc độ hội tụ F1-Score trên CIC-DDoS2019 (1D-CNN)", fontsize=13, fontweight="bold")
    plt.tight_layout(rect=[0, 0, 1, 0.94])
    out = os.path.join(FIG_DIR, "fig1_f1_convergence.png")
    fig.savefig(out, dpi=300, bbox_inches="tight")
    plt.close(fig)
    print(f"[OK] Saved {out}")


def plot_fig2_comm_overhead():
    """Fig 2: Tổng băng thông truyền tải (MB) & Tổng thời gian huấn luyện (giây) – Extreme Non-IID."""
    experiments = [
        ("Centralized\n(1D-CNN)", "base_centralized_cnn_extreme.json", "#2C3E50"),
        ("FedAvg\n(1D-CNN)", "base_fedavg_cnn_extreme.json", "#D62728"),
        ("FLAD\n(1D-CNN)", "base_flad_cnn_extreme.json", "#1F77B4"),
        ("FedAvg\n(MLP)", "base_fedavg_mlp_extreme.json", "#E377C2"),
        ("FLAD\n(MLP)", "base_flad_mlp_extreme.json", "#17BECF"),
    ]

    labels, comm_mb, total_sec, colors = [], [], [], []
    for label, fname, color in experiments:
        data = load_json(fname)
        c_mb = sum(r["round_comm_bytes"] for r in data["rounds"]) / (1024 * 1024)
        t_s = sum(r["round_time_sec"] for r in data["rounds"])
        labels.append(label)
        comm_mb.append(c_mb)
        total_sec.append(t_s)
        colors.append(color)

    fig, axes = plt.subplots(1, 2, figsize=(12.5, 4.8))

    # Panel trái: Tổng băng thông (MB)
    bars1 = axes[0].bar(labels, comm_mb, color=colors, width=0.58, edgecolor="#333333", linewidth=0.7)
    axes[0].set_title("A. Tổng băng thông truyền tải (15 Rounds)")
    axes[0].set_ylabel("Communication Overhead (MB)")
    for b in bars1:
        h = b.get_height()
        axes[0].text(b.get_x() + b.get_width() / 2, h + 0.08, f"{h:.2f} MB", ha="center", va="bottom", fontsize=9)
    axes[0].set_ylim(0, max(comm_mb) * 1.18)

    # Panel phải: Tổng thời gian (s)
    bars2 = axes[1].bar(labels, total_sec, color=colors, width=0.58, edgecolor="#333333", linewidth=0.7)
    axes[1].set_title("B. Tổng thời gian huấn luyện (15 Rounds)")
    axes[1].set_ylabel("Total Training Time (seconds)")
    for b in bars2:
        h = b.get_height()
        axes[1].text(b.get_x() + b.get_width() / 2, h + 1.0, f"{h:.1f}s", ha="center", va="bottom", fontsize=9)
    axes[1].set_ylim(0, max(total_sec) * 1.18)

    fig.suptitle("Chi phí truyền thông và thời gian hội tụ – Kịch bản Extreme Non-IID", fontsize=13, fontweight="bold")
    plt.tight_layout(rect=[0, 0, 1, 0.94])
    out = os.path.join(FIG_DIR, "fig2_comm_overhead.png")
    fig.savefig(out, dpi=300, bbox_inches="tight")
    plt.close(fig)
    print(f"[OK] Saved {out}")


def plot_fig3_adaptive_heatmap():
    """Fig 3: Heatmap lịch sử chọn Client & số epoch thích ứng của FLAD (1D-CNN, Extreme Non-IID)."""
    flad = load_json("base_flad_cnn_extreme.json")
    num_clients = 6
    num_rounds = len(flad["rounds"])

    epoch_matrix = np.zeros((num_clients, num_rounds), dtype=np.int32)
    for col, r_log in enumerate(flad["rounds"]):
        for cid_str, ep in r_log["assigned_epochs"].items():
            epoch_matrix[int(cid_str), col] = int(ep)

    fig, ax = plt.subplots(figsize=(12.2, 4.6))
    sns.heatmap(
        epoch_matrix,
        annot=True,
        fmt="d",
        cmap="Blues",
        vmin=0,
        vmax=5,
        linewidths=0.6,
        linecolor="#E0E0E0",
        xticklabels=[f"R{r['round']}" for r in flad["rounds"]],
        yticklabels=CLIENT_LABELS,
        cbar_kws={"label": "Số epoch cục bộ được cấp (0 = không chọn)"},
        ax=ax,
    )
    ax.set_title("Lịch sử chọn Client & cấp phát epoch thích ứng – FLAD (1D-CNN, Extreme Non-IID)", fontsize=12.5, fontweight="bold")
    ax.set_xlabel("Communication Round")
    ax.set_ylabel("")
    plt.tight_layout()
    out = os.path.join(FIG_DIR, "fig3_adaptive_heatmap.png")
    fig.savefig(out, dpi=300, bbox_inches="tight")
    plt.close(fig)
    print(f"[OK] Saved {out}")


def plot_fig4_per_attack_f1():
    """Fig 4: F1-Score chi tiết trên 6 loại tấn công (Syn, UDP, DNS, NTP, LDAP, WebDDoS)."""
    test_h5 = os.path.join("dataset", "extreme_non_iid", "global_test.h5")
    attack_lbl_path = os.path.join("dataset", "extreme_non_iid", "global_test_attack_labels.npy")
    weights_path = os.path.join("models", "flad_cnn_extreme_best.weights.h5")

    with h5py.File(test_h5, "r") as f:
        X_test = f["X"][:]
        y_bin = f["y"][:]
    y_multi = np.load(attack_lbl_path)

    model = build_cnn(input_shape=X_test.shape[1:])
    model.load_weights(weights_path)
    probs = model.predict(X_test, verbose=0).flatten()
    preds = (probs >= 0.5).astype(np.int32)

    attack_names = CLASS_NAMES[1:]  # 6 loại tấn công
    f1_scores = []
    recalls = []
    counts = []

    print("\n=== Per-Attack Metrics (FLAD 1D-CNN, Extreme Non-IID, threshold=0.5) ===")
    for cid in range(1, len(CLASS_NAMES)):
        mask_cls = y_multi == cid
        mask_pair = mask_cls | (y_multi == 0)  # đánh giá lớp tấn công c so với Benign
        f1_c = float(f1_score(y_bin[mask_pair], preds[mask_pair], zero_division=0))
        rec_c = float(recall_score(y_bin[mask_cls], preds[mask_cls], zero_division=0))
        n_c = int(mask_cls.sum())
        f1_scores.append(f1_c)
        recalls.append(rec_c)
        counts.append(n_c)
        print(f"  - {CLASS_NAMES[cid]:8s} (n={n_c:3d}): Binary F1 = {f1_c:.4f} | Detection Recall = {rec_c:.4f}")

    x = np.arange(len(attack_names))
    width = 0.36
    fig, ax = plt.subplots(figsize=(10.5, 4.8))
    b1 = ax.bar(x - width / 2, f1_scores, width, label="F1-Score (vs Benign)", color="#1F77B4", edgecolor="#333333", linewidth=0.7)
    b2 = ax.bar(x + width / 2, recalls, width, label="Detection Rate (Recall)", color="#2CA02C", edgecolor="#333333", linewidth=0.7)

    for bars in (b1, b2):
        for b in bars:
            h = b.get_height()
            ax.text(b.get_x() + b.get_width() / 2, h + 0.012, f"{h:.3f}", ha="center", va="bottom", fontsize=8.8)

    ax.set_xticks(x)
    ax.set_xticklabels([f"{name}\n(n={n})" for name, n in zip(attack_names, counts)])
    ax.set_ylim(0, 1.12)
    ax.set_ylabel("Score")
    ax.set_title("Hiệu năng phát hiện chi tiết theo từng loại tấn công – FLAD (1D-CNN, Extreme Non-IID)", fontsize=12, fontweight="bold")
    ax.legend(loc="lower right", frameon=True)
    plt.tight_layout()
    out = os.path.join(FIG_DIR, "fig4_per_attack_f1.png")
    fig.savefig(out, dpi=300, bbox_inches="tight")
    plt.close(fig)
    print(f"[OK] Saved {out}")


def main():
    os.makedirs(FIG_DIR, exist_ok=True)
    plot_fig1_f1_convergence()
    plot_fig2_comm_overhead()
    plot_fig3_adaptive_heatmap()
    plot_fig4_per_attack_f1()
    print("\n[DONE] Đã xuất đủ 4 biểu đồ M2 vào evaluation/figures/!")


if __name__ == "__main__":
    main()