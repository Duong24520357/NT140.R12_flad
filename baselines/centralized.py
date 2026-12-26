import argparse
import glob
import json
import os
import time
import h5py
import numpy as np
from sklearn.metrics import accuracy_score, precision_score, recall_score, f1_score, confusion_matrix
from models.detector import build_cnn, build_mlp


def load_h5(filepath: str):
    with h5py.File(filepath, "r") as f:
        return f["X"][:], f["y"][:]


def evaluate_global(model, X_test, y_test):
    probs = model.predict(X_test, verbose=0).flatten()
    preds = (probs >= 0.5).astype(np.int32)
    tn, fp, fn, tp = confusion_matrix(y_test, preds, labels=[0, 1]).ravel()
    fpr = float(fp / (fp + tn)) if (fp + tn) > 0 else 0.0
    return {
        "accuracy": float(accuracy_score(y_test, preds)),
        "precision": float(precision_score(y_test, preds, zero_division=0)),
        "recall": float(recall_score(y_test, preds, zero_division=0)),
        "f1": float(f1_score(y_test, preds, zero_division=0)),
        "fpr": fpr,
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--data-dir", type=str, default="dataset/extreme_non_iid")
    parser.add_argument("--model", type=str, default="1D-CNN", choices=["1D-CNN", "MLP"])
    parser.add_argument("--scenario", type=str, default="extreme_non_iid")
    parser.add_argument("--rounds", type=int, default=15)
    parser.add_argument("--epochs-per-round", type=int, default=1)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--output", type=str, default="results/base_centralized_cnn_extreme.json")
    args = parser.parse_args()

    train_files = sorted(glob.glob(os.path.join(args.data_dir, "client_*_train.h5")))
    X_all = np.concatenate([load_h5(p)[0] for p in train_files], axis=0)
    y_all = np.concatenate([load_h5(p)[1] for p in train_files], axis=0)
    X_test, y_test = load_h5(os.path.join(args.data_dir, "global_test.h5"))

    build_fn = build_cnn if args.model == "1D-CNN" else build_mlp
    model = build_fn()
    raw_bytes = int(X_all.nbytes + y_all.nbytes)

    history = []
    print(f"=== Running Centralized ({args.model}) on {len(X_all)} samples ===")
    for r in range(1, args.rounds + 1):
        t0 = time.time()
        model.fit(X_all, y_all, epochs=args.epochs_per_round, batch_size=32, verbose=0)
        m = evaluate_global(model, X_test, y_test)
        elapsed = round(time.time() - t0, 3)

        history.append({
            "round": r,
            "selected_clients": list(range(len(train_files))),
            "client_val_f1": {},
            "assigned_epochs": {str(i): args.epochs_per_round for i in range(len(train_files))},
            "global_test_accuracy": round(m["accuracy"], 4),
            "global_test_precision": round(m["precision"], 4),
            "global_test_recall": round(m["recall"], 4),
            "global_test_f1": round(m["f1"], 4),
            "global_test_fpr": round(m["fpr"], 4),
            "round_comm_bytes": raw_bytes if r == 1 else 0,
            "round_time_sec": elapsed,
        })
        print(f"Round {r:02d} | Global F1: {m['f1']:.4f} | FPR: {m['fpr']:.4f}")

    os.makedirs(os.path.dirname(args.output), exist_ok=True)
    with open(args.output, "w", encoding="utf-8") as f:
        json.dump({
            "algorithm": "Centralized",
            "model_type": args.model,
            "scenario": args.scenario,
            "seed": args.seed,
            "rounds": history,
        }, f, indent=2)
    print(f"[OK] Saved Centralized metrics to {args.output}")


if __name__ == "__main__":
    main()