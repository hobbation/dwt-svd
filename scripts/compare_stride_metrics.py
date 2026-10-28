"""Compare stride-1 and stride-10 local attack metrics."""

import argparse
import csv
import statistics
from pathlib import Path


def read_rows(path):
    with open(path, newline="", encoding="utf-8") as handle:
        return list(csv.DictReader(handle))


def summarize(rows):
    temporal = [row for row in rows if row["attack"] in {"frame_dropping", "frame_averaging"}]
    if not temporal:
        raise ValueError("No temporal attack rows found.")
    misses = sum(1 for row in temporal if not row.get("source_frame_index"))
    return {
        "rows": len(rows),
        "temporal_rows": len(temporal),
        "temporal_mean_nc": statistics.mean(float(row["watermark_nc"]) for row in temporal),
        "temporal_mean_extracted_ssim": statistics.mean(float(row["extracted_ssim"]) for row in temporal),
        "temporal_missing_index_rows": misses,
    }


def main():
    parser = argparse.ArgumentParser(description="Compare archived stride-1 and stride-10 attack reports.")
    parser.add_argument("--stride-1", required=True)
    parser.add_argument("--stride-10", required=True)
    parser.add_argument("--output", required=True)
    args = parser.parse_args()

    rows = []
    for label, path in (("stride_1", args.stride_1), ("stride_10", args.stride_10)):
        summary = summarize(read_rows(path))
        summary["metric_stride"] = label
        rows.append(summary)
    baseline = rows[1]
    rows[0]["temporal_nc_delta_percent"] = (
        (rows[0]["temporal_mean_nc"] - baseline["temporal_mean_nc"])
        / baseline["temporal_mean_nc"]
        * 100
    )
    rows[0]["temporal_ssim_delta_percent"] = (
        (rows[0]["temporal_mean_extracted_ssim"] - baseline["temporal_mean_extracted_ssim"])
        / baseline["temporal_mean_extracted_ssim"]
        * 100
    )
    rows[1]["temporal_nc_delta_percent"] = 0.0
    rows[1]["temporal_ssim_delta_percent"] = 0.0
    output = Path(args.output)
    output.parent.mkdir(parents=True, exist_ok=True)
    with output.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=rows[0].keys())
        writer.writeheader()
        writer.writerows(rows)
    print(f"Wrote stride comparison to {output}")


if __name__ == "__main__":
    main()
