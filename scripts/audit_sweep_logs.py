from __future__ import annotations

import argparse
import csv
import json
from pathlib import Path
from typing import Any


def parse_mal_ids(raw: str) -> set[int]:
    ids: set[int] = set()
    for part in raw.replace(",", " ").split():
        part = part.strip()
        if part:
            ids.add(int(part))
    return ids


def audit_round_file(path: Path, mal_ids: set[int]) -> dict[str, Any]:
    data = json.loads(path.read_text(encoding="utf-8"))
    rounds: list[dict[str, Any]] = data.get("rounds", [])

    mal_sel = 0
    mal_rej = 0
    hon_rej = 0
    mal_quar = 0
    mal_def = 0
    mal_quar_or_def = 0
    fb_rounds = 0
    skipped_rounds = 0

    round_sigs: list[tuple[Any, ...]] = []
    for idx, r in enumerate(rounds, start=1):
        rnd = int(r.get("round", idx))
        sel = [int(c) for c in r.get("selected_clients", [])]
        acc = [int(c) for c in r.get("accepted_clients", [])]
        rej = [int(c) for c in r.get("rejected_clients", [])]
        quar = [int(c) for c in r.get("quarantined_clients", [])]
        defer = [int(c) for c in r.get("spoof_deferred_clients", [])]
        cos = r.get("cosine_similarity", {})

        mal_sel += sum(1 for c in sel if c in mal_ids)
        for c in rej:
            if c in mal_ids:
                mal_rej += 1
            else:
                hon_rej += 1

        quar_set = set(quar) & mal_ids
        def_set = set(defer) & mal_ids
        mal_quar += len(quar_set)
        mal_def += len(def_set)
        mal_quar_or_def += len(quar_set | def_set)

        if r.get("cosine_fallback_used"):
            fb_rounds += 1
        if r.get("skipped_update"):
            skipped_rounds += 1

        round_sigs.append((
            rnd,
            sel,
            acc,
            rej,
            quar,
            defer,
            {str(k): round(float(v), 6) for k, v in cos.items()},
            round(float(r.get("effective_cosine_threshold", 0.0)), 6)
            if r.get("effective_cosine_threshold") is not None
            else None,
            bool(r.get("cosine_fallback_used", False)),
            bool(r.get("skipped_update", False)),
            round(float(r.get("global_test_f1", float("nan"))), 6),
            round(float(r.get("global_test_fpr", float("nan"))), 6),
        ))

    last = rounds[-1] if rounds else {}
    return {
        "file": path.name,
        "rounds": len(rounds),
        "mal_sel": mal_sel,
        "mal_rej": mal_rej,
        "hon_rej": hon_rej,
        "mal_quar": mal_quar,
        "mal_def": mal_def,
        "mal_quar_or_def": mal_quar_or_def,
        "fb_rounds": fb_rounds,
        "skipped_rounds": skipped_rounds,
        "final_f1": last.get("global_test_f1"),
        "final_fpr": last.get("global_test_fpr"),
        "_sigs": round_sigs,
    }


def compare_pair_full(a: dict[str, Any], b: dict[str, Any]) -> dict[str, Any]:
    sa, sb = a["_sigs"], b["_sigs"]
    n = min(len(sa), len(sb))
    first_diverge_round: int | None = None
    diverged_fields: set[str] = set()
    diffs: list[dict[str, Any]] = []

    field_names = [
        "selected_clients",
        "accepted_clients",
        "rejected_clients",
        "quarantined_clients",
        "spoof_deferred_clients",
        "cosine_similarity",
        "effective_cosine_threshold",
        "cosine_fallback_used",
        "skipped_update",
        "global_test_f1",
        "global_test_fpr",
    ]

    for i in range(n):
        ra, rb = sa[i], sb[i]
        round_diffs = []
        for f_idx, fname in enumerate(field_names, start=1):
            if ra[f_idx] != rb[f_idx]:
                diverged_fields.add(fname)
                round_diffs.append((fname, ra[f_idx], rb[f_idx]))
        if round_diffs:
            if first_diverge_round is None:
                first_diverge_round = ra[0]
            diffs.append({
                "round": ra[0],
                "changes": [
                    {"field": fn, "a": va, "b": vb} for fn, va, vb in round_diffs
                ],
            })

    return {
        "file_a": a["file"],
        "file_b": b["file"],
        "rounds_a": len(sa),
        "rounds_b": len(sb),
        "identical_all_rounds": (len(sa) == len(sb) and len(diffs) == 0),
        "first_diverge_round": first_diverge_round,
        "diff_rounds_count": len(diffs),
        "diverged_fields": sorted(diverged_fields),
        "sample_diffs": diffs[:15],
    }


def load_rows(path: Path) -> list[dict[str, Any]]:
    if not path.exists():
        return []
    if path.suffix == ".json":
        return json.loads(path.read_text(encoding="utf-8"))
    with path.open("r", encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def audit_agg_2(log_dir: Path) -> dict[str, Any]:
    rows = load_rows(log_dir / "summary_agg_2.json")
    if not rows:
        rows = load_rows(log_dir / "summary_agg_2.csv")
    if not rows:
        return {"present": False, "row_count": 0, "duplicate_keys": [], "missing_flag_rows": 0}

    seen_keys: dict[tuple[str, ...], int] = {}
    dup_keys: list[dict[str, Any]] = []
    missing_flag = 0

    for r in rows:
        key = (
            str(r.get("variant", "")),
            str(r.get("seed", "")),
            str(r.get("tau", r.get("cosine_threshold", ""))),
            str(r.get("attack_mode", "")),
            str(r.get("param", "")),
        )
        seen_keys[key] = seen_keys.get(key, 0) + 1
        if "is_deduped_from_quarantine" not in r:
            missing_flag += 1

    for k, cnt in seen_keys.items():
        if cnt > 1:
            dup_keys.append({"key": k, "count": cnt})

    return {
        "present": True,
        "row_count": len(rows),
        "unique_key_count": len(seen_keys),
        "duplicate_keys": dup_keys,
        "missing_flag_rows": missing_flag,
    }


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Audit FLAD/Robust-FLAD sweep logs across all rounds, counts, and summary_agg_2 dedup."
    )
    parser.add_argument("--log-dir", default="results/threshold_sweep", help="Thư mục chứa *.json và summary_agg_2.*")
    parser.add_argument("--malicious-ids", default="1,2", help="Danh sách client độc hại, VD: '1,2'")
    parser.add_argument("--out-json", default=None, help="Đường dẫn lưu báo cáo JSON (mặc định: <log-dir>/audit_report.json)")
    parser.add_argument("--out-md", default=None, help="Đường dẫn lưu báo cáo Markdown (mặc định: <log-dir>/audit_report.md)")
    args = parser.parse_args()

    log_dir = Path(args.log_dir)
    mal_ids = parse_mal_ids(args.malicious_ids)

    json_files = sorted(
        p for p in log_dir.glob("*.json")
        if not p.name.startswith("summary") and p.name != "audit_report.json"
    )

    per_file: list[dict[str, Any]] = []
    by_name: dict[str, dict[str, Any]] = {}
    for p in json_files:
        info = audit_round_file(p, mal_ids)
        per_file.append({k: v for k, v in info.items() if k != "_sigs"})
        by_name[p.name] = info

    # Tìm mọi cặp *_tau_0p0.json và *_tau_0p02.json để so sánh toàn bộ số round
    tau_pairs: list[dict[str, Any]] = []
    for name, info in sorted(by_name.items()):
        if name.endswith("_tau_0p0.json"):
            partner = name[: -len("_tau_0p0.json")] + "_tau_0p02.json"
            if partner in by_name:
                tau_pairs.append(compare_pair_full(info, by_name[partner]))

    agg_2_report = audit_agg_2(log_dir)

    report = {
        "log_dir": str(log_dir),
        "malicious_ids": sorted(mal_ids),
        "files_audited": len(per_file),
        "per_file": per_file,
        "tau_0p0_vs_0p02_full_round_comparisons": tau_pairs,
        "summary_agg_2_audit": agg_2_report,
    }

    out_json = Path(args.out_json) if args.out_json else log_dir / "audit_report.json"
    out_md = Path(args.out_md) if args.out_md else log_dir / "audit_report.md"
    out_json.write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")

    # Xuất bản tóm tắt Markdown dễ đọc
    lines: list[str] = [
        f"# Sweep Audit Report (`{log_dir}`)",
        f"- Malicious IDs: `{sorted(mal_ids)}` | Files audited: `{len(per_file)}`",
        "",
        "## 1. Per-file counts (all rounds)",
        "| File | Rounds | mal_sel | mal_rej | mal_quar | mal_def | mal_quar_or_def | hon_rej | fb | skip | final_f1 | final_fpr |",
        "| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |",
    ]
    for r in per_file:
        f1_s = "nan" if r["final_f1"] is None else f"{float(r['final_f1']):.4f}"
        fpr_s = "nan" if r["final_fpr"] is None else f"{float(r['final_fpr']):.4f}"
        lines.append(
            f"| {r['file']} | {r['rounds']} | {r['mal_sel']} | {r['mal_rej']} | "
            f"{r['mal_quar']} | {r['mal_def']} | {r['mal_quar_or_def']} | {r['hon_rej']} | "
            f"{r['fb_rounds']} | {r['skipped_rounds']} | {f1_s} | {fpr_s} |"
        )

    lines += [
        "",
        "## 2. Full-round check: `tau = 0.0` vs `tau = 0.02`",
    ]
    if not tau_pairs:
        lines.append("- Không tìm thấy cặp `*_tau_0p0.json` và `*_tau_0p02.json`.")
    for pair in tau_pairs:
        lines.append(
            f"- `{pair['file_a']}` vs `{pair['file_b']}`: "
            f"identical_all_rounds=`{pair['identical_all_rounds']}`, "
            f"first_diverge_round=`{pair['first_diverge_round']}`, "
            f"diff_rounds=`{pair['diff_rounds_count']}`, "
            f"fields=`{pair['diverged_fields']}`"
        )

    lines += [
        "",
        "## 3. `summary_agg_2` dedup check",
        f"- present=`{agg_2_report['present']}`, rows=`{agg_2_report['row_count']}`, "
        f"duplicates=`{len(agg_2_report['duplicate_keys'])}`, "
        f"missing_flag_rows=`{agg_2_report['missing_flag_rows']}`",
    ]
    out_md.write_text("\n".join(lines) + "\n", encoding="utf-8")

    print(f"[OK] Audited {len(per_file)} files -> {out_json} & {out_md}")
    for pair in tau_pairs:
        print(
            f"[TAU CHECK] {pair['file_a']} vs {pair['file_b']} | "
            f"identical={pair['identical_all_rounds']} | first_diverge={pair['first_diverge_round']}"
        )
    if agg_2_report["duplicate_keys"]:
        print(f"[WARN] Found {len(agg_2_report['duplicate_keys'])} duplicate keys in summary_agg_2")


if __name__ == "__main__":
    main()