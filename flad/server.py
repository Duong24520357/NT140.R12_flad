"""FLAD Server implementation (Doriguzzi-Corin & Siracusa, 2024) using TensorFlow/Keras."""

from __future__ import annotations

import argparse
import json
import os
import random
import re
import sys
import time
from pathlib import Path
from typing import Any

os.environ.setdefault("TF_CPP_MIN_LOG_LEVEL", "2")

import numpy as np
import tensorflow as tf
from sklearn.metrics import (
    accuracy_score,
    confusion_matrix,
    f1_score,
    precision_score,
    recall_score,
)

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from flad.client import (  # noqa: E402
    EXPECTED_FLOW_SHAPE,
    FLADClient,
    get_model_builder,
    load_h5_dataset,
)


def set_global_seed(seed: int) -> None:
    """Set random seeds across Python, NumPy, and TensorFlow for reproducibility."""
    random.seed(seed)
    np.random.seed(seed)
    tf.random.set_seed(seed)


def discover_client_ids(data_dir: str | Path) -> list[int]:
    """Discover sorted client IDs in data_dir from `client_{id}_train.h5` or `client_{id}.h5`."""
    base = Path(data_dir)
    if not base.is_dir():
        raise FileNotFoundError(f"Data directory not found: {base}")

    train_pattern = re.compile(r"^client_(\d+)_train\.h5$")
    single_pattern = re.compile(r"^client_(\d+)\.h5$")

    ids: set[int] = set()
    for entry in base.iterdir():
        if not entry.is_file():
            continue
        match = train_pattern.match(entry.name)
        if match:
            cid = int(match.group(1))
            if (base / f"client_{cid}_val.h5").is_file():
                ids.add(cid)
            continue
        match = single_pattern.match(entry.name)
        if match:
            ids.add(int(match.group(1)))

    if not ids:
        raise FileNotFoundError(
            f"No client dataset files found in '{base}'. "
            "Expected files like 'client_0_train.h5' or 'client_0.h5'."
        )

    return sorted(ids)


def compute_assigned_epochs(val_f1: float, max_epochs: int = 5) -> int:
    """Compute FLAD dynamic local epochs: e_t^k = max(1, round(E_max * (1 - val_f1_k)))."""
    clamped_f1 = min(1.0, max(0.0, float(val_f1)))
    return max(1, int(round(max_epochs * (1.0 - clamped_f1))))


def aggregate_weights(
    client_updates: list[dict[str, Any]],
    weighted: bool = False,
) -> list[np.ndarray]:
    """Aggregate model weights from selected clients (uniform mean or sample-weighted mean)."""
    if not client_updates:
        raise ValueError("Cannot aggregate weights from an empty list of client updates.")

    if weighted:
        total_samples = sum(u["num_train_samples"] for u in client_updates)
        if total_samples <= 0:
            raise ValueError("Total training samples across selected clients must be positive.")
        factors = [u["num_train_samples"] / total_samples for u in client_updates]
    else:
        factors = [1.0 / len(client_updates)] * len(client_updates)

    num_layers = len(client_updates[0]["weights"])
    aggregated: list[np.ndarray] = []
    for layer_idx in range(num_layers):
        layer_acc = np.zeros_like(client_updates[0]["weights"][layer_idx], dtype=np.float32)
        for factor, update in zip(factors, client_updates):
            layer_acc += np.float32(factor) * np.asarray(
                update["weights"][layer_idx], dtype=np.float32
            )
        aggregated.append(layer_acc)

    return aggregated


class FLADServer:
    """Central FLAD coordinator: global validation scoring, adaptive selection, and aggregation."""

    def __init__(
        self,
        clients: list[FLADClient],
        X_test: np.ndarray,
        y_test: np.ndarray,
        model_type: str = "1D-CNN",
        lr: float = 0.001,
        max_epochs: int = 5,
        batch_size: int = 64,
        eval_batch_size: int = 256,
        threshold: float = 0.5,
        weighted_avg: bool = False,
        patience: int = 0,
        seed: int = 42,
    ) -> None:
        if not clients:
            raise ValueError("FLADServer requires at least one client.")

        self.clients = clients
        self.X_test = X_test
        self.y_test = y_test
        self.model_type, model_builder = get_model_builder(model_type)
        self.lr = lr
        self.max_epochs = max_epochs
        self.batch_size = batch_size
        self.eval_batch_size = eval_batch_size
        self.threshold = threshold
        self.weighted_avg = weighted_avg
        self.patience = patience
        self.seed = seed

        self.global_model: tf.keras.Model = model_builder(input_shape=EXPECTED_FLOW_SHAPE, lr=lr)
        self.global_weights: list[np.ndarray] = self.global_model.get_weights()
        self.model_bytes: int = sum(int(w.nbytes) for w in self.global_weights)

        self.best_mean_val_f1: float = -1.0
        self.best_weights: list[np.ndarray] | None = None
        self.best_round: int = 0
        self.no_improve_rounds: int = 0

    def evaluate_global(self, weights: list[np.ndarray]) -> dict[str, float]:
        """Evaluate global weights on the shared Global Test Set."""
        self.global_model.set_weights(weights)
        y_prob = self.global_model.predict(
            self.X_test, batch_size=self.eval_batch_size, verbose=0
        ).reshape(-1)
        y_pred = (y_prob >= self.threshold).astype(np.int32)

        tn, fp, _, _ = confusion_matrix(self.y_test, y_pred, labels=[0, 1]).ravel()
        fpr = float(fp / (fp + tn)) if (fp + tn) > 0 else 0.0

        return {
            "global_test_accuracy": float(accuracy_score(self.y_test, y_pred)),
            "global_test_precision": float(precision_score(self.y_test, y_pred, zero_division=0)),
            "global_test_recall": float(recall_score(self.y_test, y_pred, zero_division=0)),
            "global_test_f1": float(f1_score(self.y_test, y_pred, zero_division=0)),
            "global_test_fpr": fpr,
        }

    def run_round(self, round_idx: int) -> tuple[dict[str, Any], float]:
        """Execute a single FLAD communication round and return (round_record, mean_val_f1)."""
        round_start = time.perf_counter()

        # Step 1: Broadcast global weights to all clients for local validation (no training)
        client_val_f1: dict[str, float] = {}
        for client in self.clients:
            eval_res = client.evaluate_local(
                self.global_weights, batch_size=self.eval_batch_size
            )
            client_val_f1[str(client.client_id)] = round(float(eval_res["val_f1"]), 6)

        # Step 2: Compute network-wide mean validation F1 and select weak clients (val_f1 <= mean_f1)
        mean_f1 = float(np.mean(list(client_val_f1.values())))
        selected_clients: list[int] = []
        assigned_epochs: dict[str, int] = {}

        for client in self.clients:
            cid = client.client_id
            val_f1 = client_val_f1[str(cid)]
            if val_f1 <= mean_f1 + 1e-12:
                selected_clients.append(cid)
                assigned_epochs[str(cid)] = compute_assigned_epochs(
                    val_f1, max_epochs=self.max_epochs
                )

        # Step 3: Train only selected clients with epochs inversely proportional to val_f1
        updates: list[dict[str, Any]] = []
        client_map = {c.client_id: c for c in self.clients}
        for cid in selected_clients:
            epochs = assigned_epochs[str(cid)]
            update = client_map[cid].train_local(
                self.global_weights,
                epochs=epochs,
                batch_size=self.batch_size,
                verbose=0,
            )
            updates.append(update)

        # Step 4: Aggregate selected client updates into new global weights
        self.global_weights = aggregate_weights(updates, weighted=self.weighted_avg)
        self.global_model.set_weights(self.global_weights)

        # Step 5: Evaluate updated global model on Global Test Set
        test_metrics = self.evaluate_global(self.global_weights)

        # Step 6: Compute communication cost (broadcast to K clients + upload from selected clients)
        round_comm_bytes = int((len(self.clients) + len(selected_clients)) * self.model_bytes)
        round_time_sec = round(time.perf_counter() - round_start, 4)

        round_record: dict[str, Any] = {
            "round": int(round_idx),
            "selected_clients": selected_clients,
            "client_val_f1": client_val_f1,
            "assigned_epochs": assigned_epochs,
            "global_test_accuracy": round(test_metrics["global_test_accuracy"], 6),
            "global_test_precision": round(test_metrics["global_test_precision"], 6),
            "global_test_recall": round(test_metrics["global_test_recall"], 6),
            "global_test_f1": round(test_metrics["global_test_f1"], 6),
            "global_test_fpr": round(test_metrics["global_test_fpr"], 6),
            "round_comm_bytes": round_comm_bytes,
            "round_time_sec": round_time_sec,
        }
        return round_record, mean_f1

    def run(
        self,
        num_rounds: int = 10,
        scenario: str = "dummy",
        output_path: str | Path = "results/flad_metrics.json",
        save_weights_path: str | Path | None = None,
    ) -> dict[str, Any]:
        """Run FLAD training for num_rounds (or until early stopping) and save metrics JSON."""
        rounds_log: list[dict[str, Any]] = []

        print(
            f"=== Starting FLAD | model={self.model_type} | clients={len(self.clients)} "
            f"| rounds={num_rounds} | E_max={self.max_epochs} | scenario={scenario} ==="
        )

        for r in range(1, num_rounds + 1):
            record, mean_f1 = self.run_round(r)
            rounds_log.append(record)

            if mean_f1 > self.best_mean_val_f1:
                self.best_mean_val_f1 = mean_f1
                self.best_weights = [w.copy() for w in self.global_weights]
                self.best_round = r
                self.no_improve_rounds = 0
            else:
                self.no_improve_rounds += 1

            print(
                f"[Round {r:02d}/{num_rounds:02d}] "
                f"mean_val_f1={mean_f1:.4f} | "
                f"selected={record['selected_clients']} | "
                f"epochs={record['assigned_epochs']} | "
                f"test_f1={record['global_test_f1']:.4f} | "
                f"test_fpr={record['global_test_fpr']:.4f} | "
                f"comm={record['round_comm_bytes'] / 1024:.1f}KB | "
                f"time={record['round_time_sec']:.2f}s"
            )

            if self.patience > 0 and self.no_improve_rounds >= self.patience:
                print(
                    f"[Early Stopping] No mean_val_f1 improvement for {self.patience} rounds. "
                    f"Best round: {self.best_round} (mean_val_f1={self.best_mean_val_f1:.4f})."
                )
                break

        results = {
            "algorithm": "FLAD",
            "model_type": self.model_type,
            "scenario": scenario,
            "seed": int(self.seed),
            "rounds": rounds_log,
        }

        out_file = Path(output_path)
        out_file.parent.mkdir(parents=True, exist_ok=True)
        with out_file.open("w", encoding="utf-8") as f:
            json.dump(results, f, indent=2)
        print(f"[OK] Saved FLAD metrics to {out_file}")

        if save_weights_path is not None and self.best_weights is not None:
            weights_file = Path(save_weights_path)
            weights_file.parent.mkdir(parents=True, exist_ok=True)
            self.global_model.set_weights(self.best_weights)
            self.global_model.save_weights(str(weights_file))
            print(f"[OK] Saved best global weights (round {self.best_round}) to {weights_file}")

        return results


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Run FLAD (Adaptive Federated Learning for DDoS Attack Detection)."
    )
    parser.add_argument(
        "--data-dir",
        type=str,
        default="dummy_data",
        help="Directory containing client_{id}_train.h5, client_{id}_val.h5, and global_test.h5.",
    )
    parser.add_argument(
        "--test-file",
        type=str,
        default=None,
        help="Optional explicit path to global_test.h5 (defaults to <data-dir>/global_test.h5).",
    )
    parser.add_argument(
        "--model",
        type=str,
        default="1D-CNN",
        choices=["1D-CNN", "MLP", "cnn", "mlp"],
        help="Detector architecture from models/detector.py.",
    )
    parser.add_argument("--rounds", type=int, default=10, help="Maximum communication rounds.")
    parser.add_argument("--max-epochs", type=int, default=5, help="E_max for adaptive epoch scaling.")
    parser.add_argument("--batch-size", type=int, default=64, help="Client local training batch size.")
    parser.add_argument("--eval-batch-size", type=int, default=256, help="Inference batch size.")
    parser.add_argument("--lr", type=float, default=0.001, help="Model learning rate.")
    parser.add_argument("--threshold", type=float, default=0.5, help="Classification threshold.")
    parser.add_argument(
        "--weighted-avg",
        action="store_true",
        help="Weight aggregated client updates by local training sample count.",
    )
    parser.add_argument(
        "--patience",
        type=int,
        default=0,
        help="Adaptive early stopping patience in rounds (0 disables early stopping).",
    )
    parser.add_argument("--num-clients", type=int, default=None, help="Optional limit on number of clients.")
    parser.add_argument("--scenario", type=str, default="dummy", help="Experiment scenario label in JSON log.")
    parser.add_argument("--seed", type=int, default=42, help="Random seed.")
    parser.add_argument(
        "--output",
        type=str,
        default="results/flad_metrics.json",
        help="Output JSON metrics file path.",
    )
    parser.add_argument(
        "--save-weights",
        type=str,
        default=None,
        help="Optional path to save best global model weights (.weights.h5).",
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    set_global_seed(args.seed)

    client_ids = discover_client_ids(args.data_dir)
    if args.num_clients is not None:
        client_ids = client_ids[: args.num_clients]

    test_path = Path(args.test_file) if args.test_file else Path(args.data_dir) / "global_test.h5"
    X_test, y_test = load_h5_dataset(test_path)

    clients = [
        FLADClient(
            client_id=cid,
            data_dir=args.data_dir,
            model_type=args.model,
            lr=args.lr,
            threshold=args.threshold,
            seed=args.seed,
        )
        for cid in client_ids
    ]

    server = FLADServer(
        clients=clients,
        X_test=X_test,
        y_test=y_test,
        model_type=args.model,
        lr=args.lr,
        max_epochs=args.max_epochs,
        batch_size=args.batch_size,
        eval_batch_size=args.eval_batch_size,
        threshold=args.threshold,
        weighted_avg=args.weighted_avg,
        patience=args.patience,
        seed=args.seed,
    )
    server.run(
        num_rounds=args.rounds,
        scenario=args.scenario,
        output_path=args.output,
        save_weights_path=args.save_weights,
    )


if __name__ == "__main__":
    main()
