import argparse
import csv
import json
import math
import random
import sys
from bisect import bisect_left
from pathlib import Path
from statistics import fmean, pvariance
from datetime import datetime, timezone

REF = Path(__file__).resolve().parents[1] / "references"


def read_csv(path):
    with path.open(encoding="utf-8-sig", newline="") as stream:
        return list(csv.DictReader(stream))


def write_csv(path, header, rows):
    with path.open("w", encoding="utf-8-sig", newline="") as stream:
        writer = csv.writer(stream)
        writer.writerow(header)
        writer.writerows(rows)


def statistics(rows, index, groups):
    buckets = [[] for _ in range(groups)]
    for row in rows:
        buckets[row[index] - 1].append(row[1])
    total = len(rows) * pvariance(row[1] for row in rows) if rows else 0
    within = sum(len(b) * pvariance(b) for b in buckets if b)
    reason = "不足两个有效组" if sum(bool(b) for b in buckets) < 2 else "温度无变异" if not total else ""
    return buckets, None if reason else 1 - within / total, reason


def run(args):
    cuts = json.loads((REF / "breaks.json").read_text())
    fields = [f"{k}{args.year}" for k in ["LST", *cuts]]
    valid, excluded, seen = [], [], set()
    with args.input.open(encoding="utf-8-sig", newline="") as stream:
        reader = csv.DictReader(stream)
        missing = set(["grid_id", *fields]) - set(reader.fieldnames or [])
        if missing:
            raise ValueError(f"缺少字段 {sorted(missing)}")
        for line, row in enumerate(reader, 2):
            gid = (row["grid_id"] or "").strip()
            if not gid or gid in seen:
                raise ValueError(f"第{line}行格网编号空白或重复")
            seen.add(gid)
            values, bad = [], []
            for i, field in enumerate(fields):
                try:
                    value = float(row[field])
                    if not math.isfinite(value) or value == -9999 or (i == 1 and value < 0) or (i >= 2 and not 0 <= value <= 100):
                        raise ValueError
                    values.append(value)
                except (TypeError, ValueError):
                    bad.append(field)
            if bad:
                excluded.append((gid, "缺失或数值无效：" + ",".join(bad)))
            else:
                valid.append((gid, values[0], *(1 + bisect_left(cuts[k], v) for k, v in zip(cuts, values[1:]))))
    out = args.output
    out.mkdir(parents=True, exist_ok=False)
    write_csv(out / "valid_grids.csv", ["grid_id", fields[0], *(k+"_GRP" for k in cuts)], valid)
    write_csv(out / "excluded.csv", ["grid_id", "reason"], excluded)
    results, details, checks = [], [], []
    if args.year == 2024:
        sample = random.Random(2024).sample(valid, 600) if len(valid) >= 600 else []
        expected = {r["factor"]: r for r in read_csv(REF / "GeoDetector_q_2024.csv")}
        group_ref = {(r["factor"], int(r["group"])): r for r in read_csv(REF / "group_statistics.csv")}
    for i, k in enumerate(cuts, 2):
        count = len(cuts[k]) + 1
        buckets, q, reason = statistics(valid, i, count)
        results.append((k, len(valid), q, reason))
        for j, b in enumerate(buckets, 1):
            details.append((k, j, len(b), fmean(b) if b else None, math.sqrt(pvariance(b)) if b else None))
        if args.year == 2024:
            ref = expected[k+"_GRP"]
            _, sample_q, _ = statistics(sample, i, count)
            group_ok = all(b and len(b) == int(group_ref[k,j]["n"]) and round(fmean(b),2) == round(float(group_ref[k,j]["mean_LST"]),2) for j,b in enumerate(buckets,1))
            passed = len(valid)==int(ref["n_full"]) and q is not None and sample_q is not None and abs(q-float(ref["q_full"]))<0.5e-6 and abs(sample_q-float(ref["q_test"]))<0.5e-6 and group_ok
            checks.append((k,q,ref["q_full"],sample_q,ref["q_test"],group_ok,passed))
    write_csv(out/"q_results.csv", ["factor","n","q","reason"], results)
    write_csv(out/"group_statistics.csv", ["factor","group","n","mean_LST","sd_LST"], details)
    if checks:
        write_csv(out/"acceptance.csv", ["factor","q_full","reference_full","q_600","reference_600","groups_match","pass"], checks)
    status = ("PASS" if all(r[-1] for r in checks) else "FAIL") if checks else "非基准年"
    log = dict(time=datetime.now(timezone.utc).isoformat(),year=args.year,input=str(args.input.resolve()), command=sys.argv, total=len(seen),valid=len(valid),excluded=len(excluded),cuts=cuts,acceptance=status)
    (out/"run_log.json").write_text(json.dumps(log,ensure_ascii=False,indent=2),encoding="utf-8")
    print(status, len(valid), out.resolve())
    return int(status == "FAIL" or not valid)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--year", required=True, type=int)
    parser.add_argument("--input", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    sys.exit(run(parser.parse_args()))
