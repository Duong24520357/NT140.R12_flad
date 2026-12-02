import argparse
import glob
import json
import os
import time
import h5py
import numpy as np
from sklearn.metrics import accuracy_score, precision_score, recall_score, f1_score, confusion_matrix
from models.detector import build_cnn, build_mlp


def load_h5(filepath: str) -> tuple[np.ndarray, np.ndarray]:
    with h5py.File(filepath, "r") as f:
        return f["X"][:], f["y"][:]


def evaluate_global(model, X_test: np.ndarray, y_test: np.ndarray) -> dict:
    probs = model.predict(X_test, verbose=0).flatten()
    preds = (probs >= 0.5).astype(np.int32)
    tn, fp, fn, tp = confusion_matrix(y_test, preds, labels=[0, 1]).ravel()
    fpr = float(fp / (fp + tn)) if (fp + tn) > 0 else 0.0
    return {
        "accuracy": float(accuracy_score(y_test, preds)),
        "precision": float(precision_score(y_test, preds, zero_division=0)),
        "recall": float(recall_score(y_test, preds, zero_division=0)),
        "f1": float(f1_score(y_test, preds, zero_division=0)),
        "fpr": fpr
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--data-dir", type=str, default="dummy_data")
    parser.add_argument("--model", type=str, default="1D-CNN", choices=["1D-CNN", "MLP"])
    parser.add_argument("--rounds", type=int, default=10)
    parser.add_argument("--epochs", type=int, default=2)
    parser.add_argument("--sample-fraction", type=float, default=0.5)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--output", type=str, default="results/fedavg_metrics.json")
    args = parser.parse_args()

    rng = np.random.default_rng(args.seed)
    train_files = sorted(glob.glob(os.path.join(args.data_dir, "client_*_train.h5")))
    num_clients = len(train_files)
    X_test, y_test = load_h5(os.path.join(args.data_dir, "global_test.h5"))

    build_fn = build_cnn if args.model == "1D-CNN" else build_mlp
    global_model = build_fn()
    model_bytes = sum(w.nbytes for w in global_model.get_weights())

    history = []
    print(f"=== Running Standard FedAvg ({args.model}) on {num_clients} Clients ===")

    for r in range(1, args.rounds + 1):
        t0 = time.time()
        global_weights = global_model.get_weights()

        # FedAvg chọn ngẫu nhiên một tỷ lệ Client và train số epoch cố định
        m = max(1, int(num_clients * args.sample_fraction))
        selected = sorted(rng.choice(num_clients, size=m, replace=False).tolist())

        local_weights_list = []
        local_sizes = []
        client_val_f1 = {}
        assigned_epochs = {}

        for cid in range(num_clients):
            X_val, y_val = load_h5(os.path.join(args.data_dir, f"client_{cid}_val.h5"))
            val_probs = global_model.predict(X_val, verbose=0).flatten()
            val_preds = (val_probs >= 0.5).astype(np.int32)
            client_val_f1[str(cid)] = round(float(f1_score(y_val, val_preds, zero_division=0)), 4)

        for cid in selected:
            X_train, y_train = load_h5(os.path.join(args.data_dir, f"client_{cid}_train.h5"))
            local_model = build_fn()
            local_model.set_weights(global_weights)
            local_model.fit(X_train, y_train, epochs=args.epochs, batch_size=32, verbose=0)

            local_weights_list.append(local_model.get_weights())
            local_sizes.append(len(y_train))
            assigned_epochs[str(cid)] = args.epochs

        # Weighted Average theo số lượng mẫu
        total_samples = sum(local_sizes)
        new_weights = []
        for layer_idx in range(len(global_weights)):
            weighted_layer = sum(
                local_weights_list[i][layer_idx] * (local_sizes[i] / total_samples)
                for i in range(len(selected))
            )
            new_weights.append(weighted_layer)
        global_model.set_weights(new_weights)

        metrics = evaluate_global(global_model, X_test, y_test)
        # Băng thông: gửi xuống K clients + nhận lên m clients
        comm_bytes = model_bytes * (num_clients + len(selected))
        elapsed = round(time.time() - t0, 3)

        round_log = {
            "round": r,
            "selected_clients": selected,
            "client_val_f1": client_val_f1,
            "assigned_epochs": assigned_epochs,
            "global_test_accuracy": round(metrics["accuracy"], 4),
            "global_test_precision": round(metrics["precision"], 4),
            "global_test_recall": round(metrics["recall"], 4),
            "global_test_f1": round(metrics["f1"], 4),
            "global_test_fpr": round(metrics["fpr"], 4),
            "round_comm_bytes": comm_bytes,
            "round_time_sec": elapsed
        }
        history.append(round_log)
        print(f"Round {r:02d} | Selected: {selected} | Global F1: {metrics['f1']:.4f} | FPR: {metrics['fpr']:.4f}")

    os.makedirs(os.path.dirname(args.output), exist_ok=True)
    result = {
        "algorithm": "FedAvg",
        "model_type": args.model,
        "scenario": "non_iid_dummy",
        "seed": args.seed,
        "rounds": history
    }
    with open(args.output, "w") as f:
        json.dump(result, f, indent=2)
    print(f"[OK] Saved FedAvg metrics to {args.output}")


if __name__ == "__main__":
    main()