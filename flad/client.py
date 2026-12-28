"""FLAD Client implementation using TensorFlow/Keras and LUCID HDF5 datasets."""

from __future__ import annotations

import os
import sys
from pathlib import Path
from typing import Any, Callable

os.environ.setdefault("TF_CPP_MIN_LOG_LEVEL", "2")

import h5py
import numpy as np
import tensorflow as tf
from sklearn.metrics import f1_score
from sklearn.model_selection import train_test_split

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from models.detector import build_cnn, build_mlp  # noqa: E402

EXPECTED_FLOW_SHAPE = (10, 11)


def get_model_builder(model_type: str) -> tuple[str, Callable[..., tf.keras.Model]]:
    """Return canonical model name and builder function from models/detector.py."""
    normalized = model_type.strip().lower()
    if normalized in {"1d-cnn", "cnn", "1dcnn"}:
        return "1D-CNN", build_cnn
    if normalized == "mlp":
        return "MLP", build_mlp
    raise ValueError(f"Unsupported model_type '{model_type}'. Expected '1D-CNN' or 'MLP'.")


def load_h5_dataset(filepath: str | Path) -> tuple[np.ndarray, np.ndarray]:
    """Load and validate a LUCID-formatted HDF5 dataset (X: float32 (N,10,11), y: int32 (N,))."""
    path = Path(filepath)
    if not path.is_file():
        raise FileNotFoundError(f"Dataset file not found: {path}")

    with h5py.File(path, "r") as hf:
        if "X" not in hf or "y" not in hf:
            raise KeyError(f"HDF5 file {path} must contain 'X' and 'y' datasets.")
        X = np.asarray(hf["X"][:], dtype=np.float32)
        y = np.asarray(hf["y"][:], dtype=np.int32).reshape(-1)

    if X.ndim != 3 or X.shape[1:] != EXPECTED_FLOW_SHAPE:
        raise ValueError(
            f"Invalid X shape in {path}: got {X.shape}, expected (N, {EXPECTED_FLOW_SHAPE[0]}, {EXPECTED_FLOW_SHAPE[1]})."
        )
    if len(X) != len(y):
        raise ValueError(f"Mismatched sample counts in {path}: X={len(X)}, y={len(y)}.")

    return X, y


def load_client_data(
    data_dir: str | Path,
    client_id: int,
    val_ratio: float = 0.2,
    seed: int = 42,
) -> tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
    """Load client's local train and validation splits from data_dir.

    Follows integration-contract.md naming (`client_{id}_train.h5` and `client_{id}_val.h5`),
    with a fallback to `client_{id}.h5` (stratified split) if split files are absent.
    """
    base = Path(data_dir)
    train_path = base / f"client_{client_id}_train.h5"
    val_path = base / f"client_{client_id}_val.h5"

    if train_path.is_file() and val_path.is_file():
        X_train, y_train = load_h5_dataset(train_path)
        X_val, y_val = load_h5_dataset(val_path)
        return X_train, y_train, X_val, y_val

    single_path = base / f"client_{client_id}.h5"
    if single_path.is_file():
        X_all, y_all = load_h5_dataset(single_path)
        stratify = y_all if len(np.unique(y_all)) > 1 else None
        X_train, X_val, y_train, y_val = train_test_split(
            X_all,
            y_all,
            test_size=val_ratio,
            random_state=seed + client_id,
            stratify=stratify,
        )
        return (
            np.asarray(X_train, dtype=np.float32),
            np.asarray(y_train, dtype=np.int32),
            np.asarray(X_val, dtype=np.float32),
            np.asarray(y_val, dtype=np.int32),
        )

    raise FileNotFoundError(
        f"Missing data files for client {client_id} in '{base}'. "
        f"Expected '{train_path.name}' & '{val_path.name}' (or '{single_path.name}')."
    )


class FLADClient:
    """Federated client for FLAD: evaluates global weights on local validation and trains when selected."""

    def __init__(
        self,
        client_id: int,
        data_dir: str | Path = "dummy_data",
        model_type: str = "1D-CNN",
        lr: float = 0.001,
        threshold: float = 0.5,
        seed: int = 42,
    ) -> None:
        self.client_id = client_id
        self.data_dir = Path(data_dir)
        self.canonical_model_type, model_builder = get_model_builder(model_type)
        self.lr = lr
        self.threshold = threshold
        self.seed = seed

        self.X_train, self.y_train, self.X_val, self.y_val = load_client_data(
            self.data_dir, client_id=client_id, seed=seed
        )
        self.model: tf.keras.Model = model_builder(input_shape=EXPECTED_FLOW_SHAPE, lr=lr)

    @property
    def num_train_samples(self) -> int:
        return int(len(self.y_train))

    @property
    def num_val_samples(self) -> int:
        return int(len(self.y_val))

    def _reset_optimizer_state(self) -> None:
        """Reset optimizer slot variables while preserving learning rate."""
        optimizer = getattr(self.model, "optimizer", None)
        if optimizer is None:
            return
        lr_var = getattr(optimizer, "_learning_rate", None)
        for var in getattr(optimizer, "variables", []):
            if var is lr_var:
                continue
            name = getattr(var, "name", "").split(":")[0].split("/")[-1].lower()
            if name in {"learning_rate", "lr", "learning_rate_schedule"}:
                continue
            if "iteration" in name or "step" in name:
                continue
            var.assign(tf.zeros_like(var))

    def evaluate_local(
        self,
        global_weights: list[np.ndarray],
        batch_size: int = 256,
    ) -> dict[str, Any]:
        """Evaluate global weights on local validation set (inference only, no training)."""
        self.model.set_weights(global_weights)

        y_prob = self.model.predict(self.X_val, batch_size=batch_size, verbose=0).reshape(-1)
        y_pred = (y_prob >= self.threshold).astype(np.int32)
        val_f1 = float(f1_score(self.y_val, y_pred, zero_division=0))

        # Binary cross-entropy on validation predictions for monitoring/logging
        eps = 1e-7
        y_prob_clipped = np.clip(y_prob, eps, 1.0 - eps)
        val_loss = float(
            -np.mean(
                self.y_val * np.log(y_prob_clipped)
                + (1.0 - self.y_val) * np.log(1.0 - y_prob_clipped)
            )
        )

        return {
            "client_id": self.client_id,
            "val_f1": val_f1,
            "val_loss": val_loss,
            "num_val_samples": self.num_val_samples,
        }

    def train_local(
        self,
        global_weights: list[np.ndarray],
        epochs: int,
        batch_size: int = 64,
        verbose: int = 0,
    ) -> dict[str, Any]:
        """Train locally from global_weights for the server-assigned number of epochs."""
        if epochs < 1:
            raise ValueError(f"Client {self.client_id}: epochs must be >= 1, got {epochs}.")

        self.model.set_weights(global_weights)
        self._reset_optimizer_state()

        history = self.model.fit(
            self.X_train,
            self.y_train,
            epochs=epochs,
            batch_size=batch_size,
            shuffle=True,
            verbose=verbose,
        )
        train_loss = float(history.history["loss"][-1]) if "loss" in history.history else 0.0

        return {
            "client_id": self.client_id,
            "weights": self.model.get_weights(),
            "num_train_samples": self.num_train_samples,
            "epochs": int(epochs),
            "train_loss": train_loss,
        }
