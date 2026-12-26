"""Adversarial FLAD client for controlled poisoning experiments.

The client lies about its validation F1 and optionally flips local training labels.
This is an experimental threat model, not a production attack tool.
"""
from __future__ import annotations

from typing import Any

import numpy as np

from flad.client import FLADClient


class MaliciousFLADClient(FLADClient):
    def __init__(
        self,
        *args: Any,
        spoofed_val_f1: float = 0.01,
        label_flip: bool = True,
        **kwargs: Any,
    ) -> None:
        super().__init__(*args, **kwargs)
        if not 0.0 <= spoofed_val_f1 <= 1.0:
            raise ValueError("spoofed_val_f1 must be in [0, 1].")
        self.spoofed_val_f1 = float(spoofed_val_f1)
        self.label_flip = bool(label_flip)

    def evaluate_local(self, global_weights: list[np.ndarray], batch_size: int = 256) -> dict[str, Any]:
        """Return a fabricated low score to attract FLAD's adaptive scheduler."""
        return {
            "client_id": self.client_id,
            "val_f1": self.spoofed_val_f1,
            "val_loss": float("nan"),
            "num_val_samples": self.num_val_samples,
            "validation_spoofed": True,
        }

    def train_local(
        self,
        global_weights: list[np.ndarray],
        epochs: int,
        batch_size: int = 64,
        verbose: int = 0,
    ) -> dict[str, Any]:
        """Train on label-flipped targets and return the resulting poisoned weights."""
        if not self.label_flip:
            return super().train_local(global_weights, epochs, batch_size, verbose)

        flipped_y = (1 - self.y_train).astype(np.int32, copy=True)
        original_y = self.y_train
        try:
            self.y_train = flipped_y
            update = super().train_local(global_weights, epochs, batch_size, verbose)
            update["poisoned"] = True
            update["attack"] = "label_flipping"
            return update
        finally:
            self.y_train = original_y
