from __future__ import annotations

import argparse
import csv
import json
from pathlib import Path
from typing import Any

import matplotlib.pyplot as plt
import numpy as np


def load_rows(path: Path) -> list[dict[str, Any]]:
    if not path.exists():
        return []
    if path.suffix == ".json":
        return json.loads(path.read_text(encoding="utf-8"))
    with path.open("r", encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def to_float(val: Any, default: float = np.nan) -> float:
    if val is None or val == "":
        return default
    try:
        return float(val)
    except (TypeError, ValueError):
        return default


def plot_tau_tradeoff(agg_2_rows: list[dict[str, Any]], out_path: Path) -> None:
    robust = [r for r in agg_2_rows if str(r.get("variant")) == "malicious_robust"]
    if not robust:
        return

    by_tau: dict[float, list[dict[str, Any]]] = {}
    for r in robust:
        tau = to_float(r.get("tau", r.get("cosine_threshold")))
        if np.isnan(tau):
            continue
        by_tau.setdefault(tau, []).append(r)

    taus = sorted(by_tau.keys())
    f1_mean = [float(np.mean([to_float(r.get("final_f1_mean")) for r in by_tau[t]])) for t in taus]
    f1_std = [float(np.std([to_float(r.get("final_f1_mean")) for r in by_tau[t]], ddof=1)) if len(by_tau[t]) > 1 else 0.0 for t in taus]
    fpr_mean = [float(np.mean([to_float(r.get("final_fpr_mean")) for r in by_tau[t]])) for t in taus]
    fpr_std = [float(np.std([to_float(r.get("final_fpr_mean")) for r in by_tau[t]], ddof=1)) if len(by_tau[t]) > 1 else 0.0 for t in taus]
    hon_rej_mean = [float(np.mean([to_float(r.get("honest_rejected_events"), 0.0) for r in by_tau[t]])) for t in taus]
    quar_mean = [float(np.mean([to_float(r.get("mal_quarantined_or_deferred_events"), 0.0) for r in by_tau[t]])) for t in taus]

    fig, axes = plt.subplots(1, 2, figsize=(12.5, 4.6))

    axes[0].errorbar(taus, f1_mean, yerr=f1_std, marker="o", capsize=4, label="Robust Final F1 (mean ± std)")
    axes[0].errorbar(taus, fpr_mean, yerr=fpr_std, marker="s", capsize=4, label="Robust Final FPR (mean ± std)")
    axes[0].set_title("Robust-FLAD: Final F1 & FPR theo cosine_threshold (τ)")
    axes[0].set_xlabel("cosine_threshold (τ)")
    axes[0].set_ylabel("Giá trị")
    axes[0].set_ylim(-0.05, 1.05)
    axes[0].grid(True, alpha=0.3)
    axes[0].legend()

    axes[1].plot(taus, hon_rej_mean, marker="o", label="Honest rejected events (mean)")
    axes[1].plot(taus, quar_mean, marker="^", linestyle="--", label="Mal quarantined/deferred (mean)")
    axes[1].set_title("Defense Filtering vs. Non-i.i.d. Side Effects")
    axes[1].set_xlabel("cosine_threshold (τ)")
    axes[1].set_ylabel("Số sự kiện trung bình")
    axes[1].grid(True, alpha=0.3)
    axes[1].legend()

    plt.tight_layout()
    plt.savefig(out_path, dpi=180)
    plt.close(fig)


def plot_no_robust_vs_clean(summary_rows: list[dict[str, Any]], out_path: Path) -> None:
    if not summary_rows:
        return

    grouped: dict[str, list[dict[str, Any]]] = {}
    for r in summary_rows:
        variant = str(r.get("variant", ""))
        if variant == "clean":
            label = "clean"
        elif variant == "malicious_no_robust":
            mode = str(r.get("attack_mode", ""))
            param = r.get("stealth_alpha") if mode == "stealth_blend" else r.get("scale_factor")
            label = f"no_robust:{mode}({param})"
        else:
            continue
        grouped.setdefault(label, []).append(r)

    if not grouped:
        return

    labels = sorted(grouped.keys())
    f1_vals = [float(np.nanmean([to_float(r.get("final_f1")) for r in grouped[k]])) for k in labels]
    fpr_vals = [float(np.nanmean([to_float(r.get("final_fpr")) for r in grouped[k]])) for k in labels]

    x = np.arange(len(labels))
    w = 0.38
    fig, ax = plt.subplots(figsize=(10.5, 4.6))
    ax.bar(x - w / 2, f1_vals, width=w, label="Final F1 (mean)")
    ax.bar(x + w / 2, fpr_vals, width=w, label="Final FPR (mean)")
    ax.set_xticks(x)
    ax.set_xticklabels(labels, rotation=22, ha="right")
    ax.set_ylim(0, 1.12)
    ax.set_ylabel("Giá trị")
    ax.set_title("Clean vs. No-Robust Attack Configurations")
    ax.grid(True, axis="y", alpha=0.3)
    ax.legend()
    plt.tight_layout()
    plt.savefig(out_path, dpi=180)
    plt.close(fig)


def plot_tau_0_vs_002_by_seed(summary_rows: list[dict[str, Any]], out_path: Path) -> None:
    targets = {0.0, 0.02}
    by_seed_tau: dict[tuple[int, float], list[dict[str, Any]]] = {}
    for r in summary_rows:
        if str(r.get("variant")) != "malicious_robust":
            continue
        tau = to_float(r.get("cosine_threshold"))
        if tau not in targets:
            continue
        seed = int(to_float(r.get("seed"), -1))
        by_seed_tau.setdefault((seed, tau), []).append(r)

    if not by_seed_tau:
        return

    seeds = sorted({s for s, _ in by_seed_tau.keys()})
    f1_0 = [float(np.nanmean([to_float(r.get("final_f1")) for r in by_seed_tau.get((s, 0.0), [])])) for s in seeds]
    f1_002 = [float(np.nanmean([to_float(r.get("final_f1")) for r in by_seed_tau.get((s, 0.02), [])])) for s in seeds]
    fpr_0 = [float(np.nanmean([to_float(r.get("final_fpr")) for r in by_seed_tau.get((s, 0.0), [])])) for s in seeds]
    fpr_002 = [float(np.nanmean([to_float(r.get("final_fpr")) for r in by_seed_tau.get((s, 0.02), [])])) for s in seeds]

    x = np.arange(len(seeds))
    w = 0.19
    fig, ax = plt.subplots(figsize=(9.5, 4.5))
    ax.bar(x - 1.5 * w, f1_0, width=w, label="F1 τ=0.0")
    ax.bar(x - 0.5 * w, f1_002, width=w, label="F1 τ=0.02")
    ax.bar(x + 0.5 * w, fpr_0, width=w, label="FPR τ=0.0")
    ax.bar(x + 1.5 * w, fpr_002, width=w, label="FPR τ=0.02")
    ax.set_xticks(x)
    ax.set_xticklabels([f"seed {s}" for s in seeds])
    ax.set_ylim(0, 1.05)
    ax.set_ylabel("Giá trị")
    ax.set_title("Per-Seed Sensitivity: τ = 0.0 vs. τ = 0.02 (Do Not Merge)")
    ax.grid(True, axis="y", alpha=0.3)
    ax.legend()
    plt.tight_layout()
    plt.savefig(out_path, dpi=180)
    plt.close(fig)


def plot_round_trajectories(log_dir: Path, out_path: Path) -> None:
    candidates = [
        ("Clean (seed42)", log_dir / "seed42_clean.json"),
        ("No-Robust s0.5 (seed42)", log_dir / "seed42_m1-2_scaled_flip_s0p5_no_robust.json"),
        ("Robust τ=0.0 (seed42)", log_dir / "seed42_m1-2_scaled_flip_s0p5_robust_tau_0p0.json"),
        ("Robust τ=0.02 (seed42)", log_dir / "seed42_m1-2_scaled_flip_s0p5_robust_tau_0p02.json"),
        ("Robust τ=0.1 (seed42)", log_dir / "seed42_m1-2_scaled_flip_s0p5_robust_tau_0p1.json"),
    ]
    loaded = [(lbl, p) for lbl, p in candidates if p.exists()]
    if not loaded:
        return

    fig, axes = plt.subplots(1, 2, figsize=(12.5, 4.5))
    for lbl, p in loaded:
        data = json.loads(p.read_text(encoding="utf-8"))
        rounds = data.get("rounds", [])
        xs = [int(r.get("round", i + 1)) for i, r in enumerate(rounds)]
        f1s = [to_float(r.get("global_test_f1")) for r in rounds]
        fprs = [to_float(r.get("global_test_fpr")) for r in rounds]
        axes[0].plot(xs, f1s, marker="o", markersize=4, label=lbl)
        axes[1].plot(xs, fprs, marker="s", markersize=4, label=lbl)

    axes[0].set_title("Round-by-Round Global Test F1 (fig5-style)")
    axes[0].set_xlabel("Round")
    axes[0].set_ylabel("F1")
    axes[0].set_ylim(0, 1.05)
    axes[0].grid(True, alpha=0.3)
    axes[0].legend(fontsize=8)

    axes[1].set_title("Round-by-Round Global Test FPR (fig5-style)")
    axes[1].set_xlabel("Round")
    axes[1].set_ylabel("FPR")
    axes[1].set_ylim(0, 1.05)
    axes[1].grid(True, alpha=0.3)
    axes[1].legend(fontsize=8)

    plt.tight_layout()
    plt.savefig(out_path, dpi=180)
    plt.close(fig)


def main() -> None:
    parser = argparse.ArgumentParser(description="Auto-generate FLAD & Robust-FLAD charts from sweep logs.")
    parser.add_argument("--log-dir", default="results/sweep_check", help="Thư mục chứa summary.json, summary_agg_2.json, *.json")
    parser.add_argument("--out-dir", default=None, help="Thư mục lưu ảnh (mặc định: <log-dir>/charts)")
    args = parser.parse_args()

    log_dir = Path(args.log_dir)
    out_dir = Path(args.out_dir) if args.out_dir else log_dir / "charts"
    out_dir.mkdir(parents=True, exist_ok=True)

    summary_rows = load_rows(log_dir / "summary.json") or load_rows(log_dir / "summary.csv")
    agg_2_rows = load_rows(log_dir / "summary_agg_2.json") or load_rows(log_dir / "summary_agg_2.csv")

    plot_tau_tradeoff(agg_2_rows, out_dir / "robust_tau_tradeoff.png")
    plot_no_robust_vs_clean(summary_rows, out_dir / "clean_vs_no_robust.png")
    plot_tau_0_vs_002_by_seed(summary_rows, out_dir / "tau_0_vs_0p02_by_seed.png")
    plot_round_trajectories(log_dir, out_dir / "fig5_robust_flad_poisoning.png")

    print(f"[OK] Charts generated in {out_dir}")


if __name__ == "__main__":
    main()