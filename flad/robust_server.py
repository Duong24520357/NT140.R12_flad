"""Robust-FLAD: FLAD adaptive scheduling with minimum quorum, update filtering, and median aggregation."""

from __future__ import annotations

import argparse
import json
import time
from pathlib import Path
from typing import Any

import numpy as np
from sklearn.metrics import accuracy_score, confusion_matrix, f1_score, precision_score, recall_score

from flad.client import FLADClient, load_h5_dataset
from flad.malicious_client import MaliciousFLADClient
from flad.server import FLADServer, compute_assigned_epochs, discover_client_ids, set_global_seed


def flatten_delta(local_weights: list[np.ndarray], global_weights: list[np.ndarray]) -> np.ndarray:
    """Flatten weight deltas (local - global) into a 1D float64 vector."""
    if len(local_weights) != len(global_weights):
        raise ValueError("Client and global models have different numbers of weight tensors.")
    pieces: list[np.ndarray] = []
    for local, global_ in zip(local_weights, global_weights):
        local_arr = np.asarray(local, dtype=np.float64)
        global_arr = np.asarray(global_, dtype=np.float64)
        if local_arr.shape != global_arr.shape:
            raise ValueError("Client and global weight tensor shapes do not match.")
        pieces.append((local_arr - global_arr).reshape(-1))
    return np.concatenate(pieces) if pieces else np.array([], dtype=np.float64)


def cosine_similarity(a: np.ndarray, b: np.ndarray, eps: float = 1e-12) -> float:
    """Compute cosine similarity between two vectors with near-zero guard."""
    denom = float(np.linalg.norm(a) * np.linalg.norm(b))
    if denom < eps:
        return 1.0 if np.linalg.norm(a - b) < eps else 0.0
    return float(np.dot(a, b) / denom)


def coordinate_median_aggregate(
    updates: list[dict[str, Any]],
    base_weights: list[np.ndarray],
) -> list[np.ndarray]:
    """Apply coordinate-wise median to deltas, then add them to base weights."""
    if not updates:
        raise ValueError("Cannot aggregate an empty update list.")
    result: list[np.ndarray] = []
    for layer_idx, base in enumerate(base_weights):
        base_arr = np.asarray(base, dtype=np.float64)
        stacked = np.stack(
            [np.asarray(u["weights"][layer_idx], dtype=np.float64) - base_arr for u in updates],
            axis=0,
        )
        median_delta = np.median(stacked, axis=0)
        result.append((base_arr + median_delta).astype(np.asarray(base).dtype))
    return result


def compute_leave_one_out_similarities(unit_deltas: np.ndarray) -> list[float]:
    """Compute leave-one-out cosine similarity of each client against the median of peers."""
    n = unit_deltas.shape[0]
    if n < 2:
        return [1.0] * n
    sims: list[float] = []
    for i in range(n):
        peer_median = np.median(np.delete(unit_deltas, i, axis=0), axis=0)
        sims.append(cosine_similarity(unit_deltas[i], peer_median))
    return sims


def filter_updates_robust(
    updates: list[dict[str, Any]],
    cosine_threshold: float,
    mad_k: float = 2.0,
    min_fallback_sim: float = -0.25,
    is_warmup: bool = False,
    consecutive_skips: int = 0,
    consecutive_skip_limit: int = 3,
    fallback_keep_best_on_stall: bool = True,
    quarantined_ids: set[int] | None = None,
) -> dict[str, Any]:
    """Filter client updates using L2-normalized leave-one-out cosine + MAD check."""
    quarantined = quarantined_ids or set()

    if is_warmup or len(updates) < 2:
        accepted: list[dict[str, Any]] = []
        rejected: list[dict[str, Any]] = []
        reasons: dict[str, str] = {}
        for u in updates:
            cid = int(u["client_id"])
            cid_str = str(cid)
            if is_warmup and cid in quarantined:
                rejected.append(u)
                reasons[cid_str] = "warmup_quarantined_spoof_client"
            else:
                accepted.append(u)
                reasons[cid_str] = "warmup_no_filter" if is_warmup else "single_update_no_filter"

        skipped_update = len(accepted) == 0 and len(updates) > 0
        return {
            "accepted": accepted,
            "rejected": rejected,
            "reasons": reasons,
            "similarities": [1.0] * len(updates),
            "effective_threshold": float(cosine_threshold),
            "mad_floor": None,
            "fallback_used": bool(len(rejected) > 0 or len(updates) < 2),
            "skipped_update": skipped_update,
            "stall_recovery_used": False,
        }

    matrix = np.stack([u["delta_vector"] for u in updates], axis=0)
    norms = np.linalg.norm(matrix, axis=1, keepdims=True) + 1e-12
    unit_matrix = matrix / norms
    sims = compute_leave_one_out_similarities(unit_matrix)

    sim_arr = np.asarray(sims, dtype=np.float64)
    med = float(np.median(sim_arr))
    mad = float(np.median(np.abs(sim_arr - med)))
    mad_floor = med - mad_k * max(mad, 0.05)
    effective_threshold = max(float(cosine_threshold), mad_floor)

    accepted = []
    rejected = []
    reasons = {}

    for u, sim in zip(updates, sims):
        cid = int(u["client_id"])
        cid_str = str(cid)
        if cid in quarantined:
            rejected.append(u)
            reasons[cid_str] = "quarantined_spoof_client"
        elif sim < cosine_threshold:
            rejected.append(u)
            reasons[cid_str] = f"below_cosine_threshold({sim:.4f}<{cosine_threshold:.4f})"
        elif len(updates) >= 3 and sim < mad_floor:
            rejected.append(u)
            reasons[cid_str] = f"mad_outlier({sim:.4f}<{mad_floor:.4f})"
        else:
            accepted.append(u)

    fallback_used = False
    skipped_update = False
    stall_recovery_used = False

    if not accepted:
        fallback_used = True
        eligible_indices = [i for i, u in enumerate(updates) if int(u["client_id"]) not in quarantined]
        if eligible_indices:
            best_idx = max(eligible_indices, key=lambda i: float(sim_arr[i]))
            stalled = fallback_keep_best_on_stall and (consecutive_skips >= consecutive_skip_limit)

            if sim_arr[best_idx] >= min_fallback_sim or stalled:
                accepted = [updates[best_idx]]
                rejected = [u for i, u in enumerate(updates) if i != best_idx]
                stall_recovery_used = bool(stalled and sim_arr[best_idx] < min_fallback_sim)
                tag = "stall_recovery_keep_best" if stall_recovery_used else "fallback_keep_best"
                for u in rejected:
                    cid_str = str(u["client_id"])
                    reasons[cid_str] = f"{reasons.get(cid_str, 'rejected')}|{tag}"
            else:
                accepted = []
                rejected = list(updates)
                skipped_update = True
                for u in rejected:
                    cid_str = str(u["client_id"])
                    reasons[cid_str] = reasons.get(cid_str, "all_below_min_fallback_sim_skip_update")
        else:
            accepted = []
            rejected = list(updates)
            skipped_update = True
            for u in rejected:
                cid_str = str(u["client_id"])
                reasons[cid_str] = reasons.get(cid_str, "all_clients_quarantined_skip_update")

    return {
        "accepted": accepted,
        "rejected": rejected,
        "reasons": reasons,
        "similarities": sims,
        "effective_threshold": float(effective_threshold),
        "mad_floor": float(mad_floor),
        "fallback_used": fallback_used,
        "skipped_update": skipped_update,
        "stall_recovery_used": stall_recovery_used,
    }


class RobustFLADServer(FLADServer):
    """FLAD server with Minimum Client Quorum, spoof-aware scheduling, L2/MAD Cosine filtering, and Median aggregation."""

    def __init__(
        self,
        *args: Any,
        cosine_threshold: float = 0.05,
        min_quorum: int = 3,
        mad_k: float = 2.0,
        min_fallback_sim: float = -0.25,
        warmup_rounds: int = 2,
        quorum_policy: str = "round_robin",
        consecutive_skip_limit: int = 3,
        fallback_keep_best_on_stall: bool = True,
        allow_spoof_in_quorum: bool = False,
        **kwargs: Any,
    ) -> None:
        super().__init__(*args, **kwargs)
        if not -1.0 <= cosine_threshold <= 1.0:
            raise ValueError("cosine_threshold must be between -1 and 1.")
        if min_quorum < 1:
            raise ValueError("min_quorum must be >= 1.")
        if mad_k <= 0.0:
            raise ValueError("mad_k must be > 0.")
        if not -1.0 <= min_fallback_sim <= 1.0:
            raise ValueError("min_fallback_sim must be between -1 and 1.")
        if warmup_rounds < 0:
            raise ValueError("warmup_rounds must be >= 0.")
        if quorum_policy not in {"round_robin", "lowest_f1"}:
            raise ValueError("quorum_policy must be 'round_robin' or 'lowest_f1'.")
        if consecutive_skip_limit < 1:
            raise ValueError("consecutive_skip_limit must be >= 1.")

        self.cosine_threshold = float(cosine_threshold)
        self.min_quorum = int(min_quorum)
        self.mad_k = float(mad_k)
        self.min_fallback_sim = float(min_fallback_sim)
        self.warmup_rounds = int(warmup_rounds)
        self.quorum_policy = quorum_policy
        self.consecutive_skip_limit = int(consecutive_skip_limit)
        self.fallback_keep_best_on_stall = bool(fallback_keep_best_on_stall)
        self.allow_spoof_in_quorum = bool(allow_spoof_in_quorum)
        self.consecutive_skipped_rounds: int = 0
        self._last_result_meta: dict[str, Any] = {}

    def run_round(self, round_idx: int) -> tuple[dict[str, Any], float]:
        start = time.perf_counter()

        # Step 1: Broadcast global weights for local validation
        client_val_f1: dict[str, float] = {}
        spoof_flags: dict[str, bool] = {}
        for client in self.clients:
            score = client.evaluate_local(self.global_weights, batch_size=self.eval_batch_size)
            cid_str = str(client.client_id)
            client_val_f1[cid_str] = float(score["val_f1"])
            if bool(score.get("validation_spoofed", False)):
                spoof_flags[cid_str] = True

        quarantined_ids = {int(k) for k, flagged in spoof_flags.items() if flagged}

        # Exclude spoof-flagged clients from mean_f1 when computing FLAD selection threshold
        honest_f1s = [v for k, v in client_val_f1.items() if not spoof_flags.get(k, False)]
        mean_f1 = float(np.mean(honest_f1s if honest_f1s else list(client_val_f1.values())))
        client_map = {c.client_id: c for c in self.clients}

        # Step 2: FLAD adaptive selection (do not let spoof-flagged clients lock training slots)
        flad_selected: list[int] = []
        spoof_deferred: list[int] = []
        assigned_epochs: dict[str, int] = {}
        for client in self.clients:
            cid = client.client_id
            cid_str = str(cid)
            score = client_val_f1[cid_str]
            if score <= mean_f1 + 1e-12:
                if spoof_flags.get(cid_str, False):
                    spoof_deferred.append(cid)
                else:
                    flad_selected.append(cid)
                    assigned_epochs[cid_str] = compute_assigned_epochs(score, self.max_epochs)

        # Step 3: Minimum Client Quorum with round-robin rotation over honest clients
        honest_clients = [c for c in self.clients if c.client_id not in quarantined_ids]
        if self.allow_spoof_in_quorum:
            target_quorum = min(self.min_quorum, len(self.clients))
        else:
            target_quorum = min(self.min_quorum, len(honest_clients))
        target_quorum = min(
            self.min_quorum,
            len(self.clients) if self.allow_spoof_in_quorum else len(honest_clients),
        )
        if target_quorum == 0 and self.clients:
            target_quorum = 1

        selected = list(flad_selected)
        supplemented: list[int] = []
        if len(selected) < target_quorum:
            honest_remaining = [c.client_id for c in honest_clients if c.client_id not in selected]
            if self.quorum_policy == "round_robin" and honest_remaining:
                honest_remaining.sort()
                offset = (round_idx - 1) % len(honest_remaining)
                ordered_remaining = honest_remaining[offset:] + honest_remaining[:offset]
            else:
                ordered_remaining = sorted(honest_remaining, key=lambda cid: client_val_f1[str(cid)])

            for cid in ordered_remaining:
                if len(selected) >= target_quorum:
                    break
                selected.append(cid)
                supplemented.append(cid)
                assigned_epochs[str(cid)] = compute_assigned_epochs(
                    client_val_f1[str(cid)], self.max_epochs
                )

            if self.allow_spoof_in_quorum and len(selected) < target_quorum:
                for cid in spoof_deferred:
                    if len(selected) >= target_quorum:
                        break
                    selected.append(cid)
                    supplemented.append(cid)
                    assigned_epochs[str(cid)] = 1

        # Step 4: Local training and delta extraction
        updates: list[dict[str, Any]] = []
        for cid in selected:
            update = client_map[cid].train_local(
                self.global_weights,
                epochs=assigned_epochs[str(cid)],
                batch_size=self.batch_size,
                verbose=0,
            )
            update["delta_vector"] = flatten_delta(update["weights"], self.global_weights)
            updates.append(update)

        if not updates:
            raise RuntimeError("No client updates available for robust aggregation.")

        # Step 5: Robust filtering (with warm-up and consecutive-skip tracking)
        is_warmup = round_idx <= self.warmup_rounds
        filt = filter_updates_robust(
            updates=updates,
            cosine_threshold=self.cosine_threshold,
            mad_k=self.mad_k,
            min_fallback_sim=self.min_fallback_sim,
            is_warmup=is_warmup,
            consecutive_skips=self.consecutive_skipped_rounds,
            consecutive_skip_limit=self.consecutive_skip_limit,
            fallback_keep_best_on_stall=self.fallback_keep_best_on_stall,
            quarantined_ids=quarantined_ids,
        )
        accepted = filt["accepted"]
        rejected = filt["rejected"]
        similarities = filt["similarities"]

        if filt["skipped_update"]:
            self.consecutive_skipped_rounds += 1
        else:
            self.consecutive_skipped_rounds = 0

        # Step 6: Aggregate accepted deltas (or keep global_weights if skipped)
        if accepted:
            self.global_weights = coordinate_median_aggregate(accepted, self.global_weights)
            self.global_model.set_weights(self.global_weights)

        # Step 7: Evaluate on shared global test set
        y_prob = self.global_model.predict(self.X_test, batch_size=self.eval_batch_size, verbose=0).reshape(-1)
        y_pred = (y_prob >= self.threshold).astype(np.int32)
        tn, fp, _, _ = confusion_matrix(self.y_test, y_pred, labels=[0, 1]).ravel()
        metrics = {
            "global_test_accuracy": float(accuracy_score(self.y_test, y_pred)),
            "global_test_precision": float(precision_score(self.y_test, y_pred, zero_division=0)),
            "global_test_recall": float(recall_score(self.y_test, y_pred, zero_division=0)),
            "global_test_f1": float(f1_score(self.y_test, y_pred, zero_division=0)),
            "global_test_fpr": float(fp / (fp + tn)) if (fp + tn) else 0.0,
        }

        similarity_by_client = {
            str(u["client_id"]): round(float(s), 6) for u, s in zip(updates, similarities)
        }
        accepted_ids = [int(u["client_id"]) for u in accepted]
        rejected_ids = [int(u["client_id"]) for u in rejected]

        record: dict[str, Any] = {
            "round": int(round_idx),
            "warmup_round": bool(is_warmup),
            "flad_selected_clients": flad_selected,
            "spoof_deferred_clients": spoof_deferred,
            "quorum_supplemented_clients": supplemented,
            "selected_clients": selected,
            "quorum_target": int(target_quorum),
            "quorum_met": bool(len(selected) >= target_quorum),
            "client_val_f1": {k: round(v, 6) for k, v in client_val_f1.items()},
            "validation_spoof_warnings": spoof_flags,
            "assigned_epochs": assigned_epochs,
            "cosine_similarity": similarity_by_client,
            "effective_cosine_threshold": round(float(filt["effective_threshold"]), 6),
            "mad_floor": None if filt["mad_floor"] is None else round(float(filt["mad_floor"]), 6),
            "cosine_fallback_used": bool(filt["fallback_used"]),
            "skipped_update": bool(filt["skipped_update"]),
            "consecutive_skipped_rounds": int(self.consecutive_skipped_rounds),
            "stall_recovery_used": bool(filt["stall_recovery_used"]),
            "defense_triggered": bool(len(rejected) > 0 or filt["skipped_update"]),
            "accepted_clients": accepted_ids,
            "rejected_clients": rejected_ids,
            "quarantined_clients": sorted(quarantined_ids),
            "rejected_reasons": filt["reasons"],
            **{k: round(v, 6) for k, v in metrics.items()},
            "round_comm_bytes": int((len(self.clients) + len(selected)) * self.model_bytes),
            "round_time_sec": round(time.perf_counter() - start, 4),
        }
        return record, mean_f1

    def run(
        self,
        num_rounds: int = 10,
        scenario: str = "poisoning",
        output_path: str | Path = "results/robust_flad_metrics.json",
        save_weights_path: str | Path | None = None,
    ) -> dict[str, Any]:
        result = super().run(num_rounds, scenario, output_path, save_weights_path)
        result["algorithm"] = "Robust-FLAD"
        result["defense"] = {
            "cosine_threshold": self.cosine_threshold,
            "min_quorum": self.min_quorum,
            "mad_k": self.mad_k,
            "min_fallback_sim": self.min_fallback_sim,
            "warmup_rounds": self.warmup_rounds,
            "quorum_policy": self.quorum_policy,
            "consecutive_skip_limit": self.consecutive_skip_limit,
            "fallback_keep_best_on_stall": self.fallback_keep_best_on_stall,
            "allow_spoof_in_quorum": self.allow_spoof_in_quorum,
            "aggregation": "coordinate_wise_median",
            "filtering_reference": "l2_norm_leave_one_out_median_delta_plus_mad",
        }
        out_file = Path(output_path)
        out_file.parent.mkdir(parents=True, exist_ok=True)
        out_file.write_text(json.dumps(result, indent=2), encoding="utf-8")
        return result


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Run Robust-FLAD under an optional poisoning client.")
    parser.add_argument("--data-dir", default="dummy_data")
    parser.add_argument("--test-file", default=None)
    parser.add_argument("--model", default="1D-CNN", choices=["1D-CNN", "MLP", "cnn", "mlp"])
    parser.add_argument("--rounds", type=int, default=10)
    parser.add_argument("--max-epochs", type=int, default=5)
    parser.add_argument("--batch-size", type=int, default=64)
    parser.add_argument("--eval-batch-size", type=int, default=256)
    parser.add_argument("--lr", type=float, default=0.001)
    parser.add_argument("--threshold", type=float, default=0.5)
    parser.add_argument("--patience", type=int, default=0)
    parser.add_argument("--num-clients", type=int, default=None)
    parser.add_argument("--scenario", default="validation_spoofing_label_flipping")
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--output", default="results/robust_flad_metrics.json")
    parser.add_argument("--save-weights", default=None)
    parser.add_argument("--malicious-client-id", type=int, default=None)
    parser.add_argument("--spoofed-val-f1", type=float, default=0.01)
    parser.add_argument("--disable-label-flip", action="store_true")
    parser.add_argument("--cosine-threshold", type=float, default=0.05)
    parser.add_argument("--min-quorum", type=int, default=3)
    parser.add_argument("--mad-k", type=float, default=2.0)
    parser.add_argument("--min-fallback-sim", type=float, default=-0.25)
    parser.add_argument("--warmup-rounds", type=int, default=2)
    parser.add_argument("--quorum-policy", choices=["round_robin", "lowest_f1"], default="round_robin")
    parser.add_argument("--consecutive-skip-limit", type=int, default=3)
    parser.add_argument("--no-stall-recovery", action="store_true")
    parser.add_argument("--allow-spoof-in-quorum", action="store_true")
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    set_global_seed(args.seed)

    ids = discover_client_ids(args.data_dir)
    if args.num_clients is not None:
        ids = ids[: args.num_clients]
    if args.malicious_client_id is not None and args.malicious_client_id not in ids:
        raise ValueError(f"Malicious client {args.malicious_client_id} not in discovered clients {ids}.")

    test_path = Path(args.test_file) if args.test_file else Path(args.data_dir) / "global_test.h5"
    X_test, y_test = load_h5_dataset(test_path)

    clients: list[FLADClient] = []
    for cid in ids:
        client_cls = MaliciousFLADClient if cid == args.malicious_client_id else FLADClient
        extra = (
            {"spoofed_val_f1": args.spoofed_val_f1, "label_flip": not args.disable_label_flip}
            if client_cls is MaliciousFLADClient
            else {}
        )
        clients.append(
            client_cls(
                client_id=cid,
                data_dir=args.data_dir,
                model_type=args.model,
                lr=args.lr,
                threshold=args.threshold,
                seed=args.seed,
                **extra,
            )
        )

    server = RobustFLADServer(
        clients=clients,
        X_test=X_test,
        y_test=y_test,
        model_type=args.model,
        lr=args.lr,
        max_epochs=args.max_epochs,
        batch_size=args.batch_size,
        eval_batch_size=args.eval_batch_size,
        threshold=args.threshold,
        weighted_avg=False,
        patience=args.patience,
        seed=args.seed,
        cosine_threshold=args.cosine_threshold,
        min_quorum=args.min_quorum,
        mad_k=args.mad_k,
        min_fallback_sim=args.min_fallback_sim,
        warmup_rounds=args.warmup_rounds,
        quorum_policy=args.quorum_policy,
        consecutive_skip_limit=args.consecutive_skip_limit,
        fallback_keep_best_on_stall=not args.no_stall_recovery,
        allow_spoof_in_quorum=args.allow_spoof_in_quorum,
    )
    server.run(args.rounds, args.scenario, args.output, args.save_weights)


if __name__ == "__main__":
    main()