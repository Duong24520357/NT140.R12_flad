import json
from pathlib import Path

def compare_tau_full(log_dir: str, prefix: str = "seed42_m1-2_scaled_flip_s0p5_robust"):
    p0 = Path(log_dir) / f"{prefix}_tau_0p0.json"
    p2 = Path(log_dir) / f"{prefix}_tau_0p02.json"
    r0 = json.loads(p0.read_text(encoding="utf-8"))["rounds"]
    r2 = json.loads(p2.read_text(encoding="utf-8"))["rounds"]

    n = min(len(r0), len(r2))
    first_diverge = None
    diffs = []
    for i in range(n):
        a, b = r0[i], r2[i]
        same = (
            a.get("selected_clients") == b.get("selected_clients")
            and a.get("accepted_clients") == b.get("accepted_clients")
            and a.get("rejected_clients") == b.get("rejected_clients")
            and a.get("cosine_similarity") == b.get("cosine_similarity")
            and a.get("global_test_f1") == b.get("global_test_f1")
        )
        if not same:
            if first_diverge is None:
                first_diverge = a.get("round", i + 1)
            diffs.append((
                a.get("round", i + 1),
                a.get("effective_cosine_threshold"), b.get("effective_cosine_threshold"),
                a.get("cosine_fallback_used"), b.get("cosine_fallback_used"),
                a.get("global_test_f1"), b.get("global_test_f1"),
            ))

    print(f"Compared rounds: {n} | first_diverge_round: {first_diverge} | diff_rounds: {len(diffs)}")
    for item in diffs[:10]:
        print("  round=%s eff_tau=(%s, %s) fb=(%s, %s) f1=(%s, %s)" % item)

# Ví dụ: compare_tau_full("results/threshold_sweep")