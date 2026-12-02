import json
import os
import matplotlib.pyplot as plt
import seaborn as sns
import numpy as np


def load_metrics(filepath: str) -> dict:
    with open(filepath, "r") as f:
        return json.load(f)


def main():
    flad_path = "results/flad_metrics.json"
    fedavg_path = "results/fedavg_metrics.json"
    out_dir = "evaluation/figures"
    os.makedirs(out_dir, exist_ok=True)

    flad_data = load_metrics(flad_path)
    fedavg_data = load_metrics(fedavg_path)

    flad_rounds = [r["round"] for r in flad_data["rounds"]]
    flad_f1 = [r["global_test_f1"] for r in flad_data["rounds"]]
    fedavg_rounds = [r["round"] for r in fedavg_data["rounds"]]
    fedavg_f1 = [r["global_test_f1"] for r in fedavg_data["rounds"]]

    # ---------------------------------------------------------
    # Biểu đồ 1: So sánh tốc độ hội tụ F1-Score (FLAD vs FedAvg)
    # ---------------------------------------------------------
    plt.figure(figsize=(8, 4.8), dpi=300)
    sns.set_style("whitegrid")
    plt.plot(flad_rounds, flad_f1, marker="o", linewidth=2.5, color="#2563EB", label="FLAD (Adaptive Selection)")
    plt.plot(fedavg_rounds, fedavg_f1, marker="s", linestyle="--", linewidth=2.2, color="#DC2626", label="Standard FedAvg")

    plt.title("So sánh Tốc độ Hội tụ F1-Score trên Dữ liệu Non-IID", fontsize=13, fontweight="bold", pad=12)
    plt.xlabel("Communication Round", fontsize=11)
    plt.ylabel("Global Test F1-Score", fontsize=11)
    plt.ylim(0.0, 1.05)
    plt.xticks(flad_rounds)
    plt.legend(fontsize=10.5, loc="lower right")
    plt.tight_layout()

    fig1_path = os.path.join(out_dir, "midterm_f1_comparison.png")
    plt.savefig(fig1_path)
    plt.close()
    print(f"[OK] Saved {fig1_path}")

    # ---------------------------------------------------------
    # Biểu đồ 2: Heatmap chọn Client thích ứng của FLAD
    # ---------------------------------------------------------
    all_client_ids = sorted(flad_data["rounds"][0]["client_val_f1"].keys(), key=int)
    num_clients = len(all_client_ids)
    num_rounds = len(flad_rounds)

    # Ma trận số epoch được cấp phát cho từng Client ở mỗi Round
    epoch_matrix = np.zeros((num_clients, num_rounds), dtype=int)
    for r_idx, r_info in enumerate(flad_data["rounds"]):
        assigned = r_info.get("assigned_epochs", {})
        for cid_str, ep in assigned.items():
            epoch_matrix[int(cid_str), r_idx] = ep

    plt.figure(figsize=(8.5, 4.5), dpi=300)
    sns.heatmap(
        epoch_matrix,
        annot=True,
        fmt="d",
        cmap="Blues",
        cbar_kws={"label": "Assigned Local Epochs"},
        xticklabels=flad_rounds,
        yticklabels=[f"Client {cid}" for cid in all_client_ids]
    )
    plt.title("Lịch sử Chọn Client Thích ứng & Cấp phát Epoch của FLAD", fontsize=13, fontweight="bold", pad=12)
    plt.xlabel("Communication Round", fontsize=11)
    plt.ylabel("Client Nodes (Non-IID Profiles)", fontsize=11)
    plt.tight_layout()

    fig2_path = os.path.join(out_dir, "midterm_adaptive_heatmap.png")
    plt.savefig(fig2_path)
    plt.close()
    print(f"[OK] Saved {fig2_path}")


if __name__ == "__main__":
    main()