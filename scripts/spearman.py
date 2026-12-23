"""Compute annual rank correlations on the same grids as run_analysis.py."""
import argparse
from bisect import bisect_left
import csv
import json
from math import isfinite
from pathlib import Path
from statistics import correlation

FACTORS = ("POP", "BU", "CR", "FO", "GR", "WA")


def ranks(values):
    """One-based average ranks, including all tied zeros."""
    order = sorted(range(len(values)), key=values.__getitem__)
    out = [0.0] * len(values)
    i = 0
    while i < len(order):
        j = i + 1
        while j < len(order) and values[order[j]] == values[order[i]]:
            j += 1
        for k in range(i, j):
            out[order[k]] = (i + 1 + j) / 2
        i = j
    return out


def records(path, required):
    with path.open(encoding="utf-8-sig", newline="") as stream:
        reader = csv.DictReader(stream)
        headers = reader.fieldnames or []
        if len(set(headers)) != len(headers) or not set(required).issubset(headers):
            raise ValueError(f"重复字段或缺列 {set(required) - set(headers)}: {path.name}")
        seen = set()
        for row in reader:
            gid = (row["grid_id"] or "").strip()
            if not gid or gid in seen:
                raise ValueError("空白或重复 grid_id")
            seen.add(gid)
            yield gid, row


def run(year, source, results, output):
    log = json.loads((results / "run_log.json").read_text(encoding="utf-8"))
    if year != log["year"]:
        raise ValueError("年份与日志不符")
    lst = f"LST{year}"
    fields = [lst] + [f"{key}{year}" for key in FACTORS]
    groups = [key + "_GRP" for key in FACTORS]
    valid = dict(records(results / "valid_grids.csv", ["grid_id", lst, *groups]))
    if len(valid) != log["valid"]:
        raise ValueError("有效格数与日志不符")
    cols = [[] for _ in fields]
    total = 0
    for gid, row in records(source, ["grid_id", *fields]):
        total += 1
        try:
            values = [float(row[f]) for f in fields]
            ok = (all(isfinite(v) and v != -9999 for v in values)
                  and values[1] >= 0 and all(0 <= v <= 100 for v in values[2:]))
        except (TypeError, ValueError):
            ok = False
        if ok != (gid in valid):
            raise ValueError(f"共同有效样本不一致 {gid}")
        if not ok:
            continue
        match = valid[gid]
        if float(match[lst]) != values[0] or any(
            int(match[k + "_GRP"]) != 1 + bisect_left(log["cuts"][k], v)
            for k, v in zip(FACTORS, values[1:])
        ):
            raise ValueError(f"温度或组号不一致 {gid}")
        for col, value in zip(cols, values):
            col.append(value)
    n = len(cols[0])
    if total != log["total"] or n != len(valid) or total - n != log["excluded"]:
        raise ValueError("样本数量与日志不一致")
    y = ranks(cols[0])
    rows = []
    for key, col in zip(FACTORS, cols[1:]):
        reason = ""
        if n < 2:
            reason = "有效格网不足"
        elif min(y) == max(y) or min(col) == max(col):
            reason = "温度或因素恒定"
        rho = None if reason else correlation(ranks(col), y)
        rows.append([year, key, n, rho, reason])
    output.parent.mkdir(parents=True, exist_ok=True)
    with output.open("x", encoding="utf-8-sig", newline="") as stream:
        writer = csv.writer(stream)
        writer.writerow(["year", "factor", "n", "rho", "reason"])
        writer.writerows(rows)
    print(year, n, output)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--year", type=int, required=True)
    for name in ("input", "results", "output"):
        parser.add_argument("--" + name, type=Path, required=True)
    args = parser.parse_args()
    run(args.year, args.input, args.results, args.output)
