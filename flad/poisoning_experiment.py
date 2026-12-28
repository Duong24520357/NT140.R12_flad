"""Run original FLAD or Robust-FLAD with an identical malicious-client setup."""
from __future__ import annotations

import argparse
from pathlib import Path

from flad.client import FLADClient, load_h5_dataset
from flad.malicious_client import MaliciousFLADClient
from flad.robust_server import RobustFLADServer
from flad.server import FLADServer, discover_client_ids, set_global_seed


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--defense", choices=["none", "robust"], required=True)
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
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--malicious-client-id", type=int, required=True)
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
    parser.add_argument("--output", default=None)
    args = parser.parse_args()

    set_global_seed(args.seed)
    ids = discover_client_ids(args.data_dir)
    if args.num_clients is not None:
        ids = ids[: args.num_clients]
    if args.malicious_client_id not in ids:
        raise ValueError(f"Malicious client {args.malicious_client_id} not found among {ids}.")

    test_path = Path(args.test_file) if args.test_file else Path(args.data_dir) / "global_test.h5"
    X_test, y_test = load_h5_dataset(test_path)
    clients = []
    for cid in ids:
        cls = MaliciousFLADClient if cid == args.malicious_client_id else FLADClient
        extra = (
            {"spoofed_val_f1": args.spoofed_val_f1, "label_flip": not args.disable_label_flip}
            if cls is MaliciousFLADClient
            else {}
        )
        clients.append(
            cls(
                client_id=cid,
                data_dir=args.data_dir,
                model_type=args.model,
                lr=args.lr,
                threshold=args.threshold,
                seed=args.seed,
                **extra,
            )
        )

    common = dict(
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
    )
    if args.defense == "robust":
        server = RobustFLADServer(
            **common,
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
        default_output = "results/gap_robust_flad_poisoning_v3_1.json"
        scenario = "validation_spoofing_label_flipping"
    else:
        server = FLADServer(**common)
        default_output = "results/gap_flad_poisoning_v3_1.json"
        scenario = "validation_spoofing_label_flipping"

    server.run(
        num_rounds=args.rounds,
        scenario=scenario,
        output_path=args.output or default_output,
    )


if __name__ == "__main__":
    main()