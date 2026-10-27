"""Generate compact uncertainty and factor summaries for the CRC manuscript."""

import csv
import re
import statistics
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
REPORT_ROOT = ROOT / "report_check"


def write_rows(path, fieldnames, rows):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)


def public_factor_rows():
    source_path = REPORT_ROOT / "internet_video" / "internet_video_variant_attacks.csv"
    with source_path.open(newline="", encoding="utf-8") as handle:
        rows = list(csv.DictReader(handle))

    pattern = re.compile(r"(.+?)_(h264|h265|mpeg4)_(500k|1500k|3000k)_(15|30)fps$")
    parsed = []
    for row in rows:
        match = pattern.fullmatch(row["variant"])
        if match is None:
            raise ValueError(f"Unexpected public-video variant: {row['variant']}")
        source, codec, bitrate, fps = match.groups()
        parsed.append(
            {
                "source": source,
                "codec": codec.upper(),
                "bitrate": bitrate,
                "fps": fps,
                "extracted_ssim": float(row["extracted_ssim"]),
            }
        )

    output = []
    dimensions = (
        ("source", "source"),
        ("codec", "codec"),
        ("bitrate", "bitrate"),
        ("fps", "fps"),
    )
    for factor, label in dimensions:
        groups = {}
        for row in parsed:
            groups.setdefault(row[factor], []).append(row["extracted_ssim"])
        for value, values in sorted(groups.items()):
            output.append(
                {
                    "factor": label,
                    "level": value,
                    "observations": len(values),
                    "mean_extracted_ssim": f"{statistics.mean(values):.6f}",
                    "std_extracted_ssim": f"{statistics.stdev(values):.6f}",
                }
            )
    return output


def baseline_rows():
    source_path = ROOT / "media" / "classic_baselines" / "classic_baseline_comparison.csv"
    with source_path.open(newline="", encoding="utf-8") as handle:
        rows = list(csv.DictReader(handle))

    output = []
    methods = sorted({row["method"] for row in rows})
    for method in methods:
        group = [row for row in rows if row["method"] == method]
        output.append(
            {
                "method": method,
                "baseline_psnr_db": f"{float(group[0]['baseline_psnr_db']):.6f}",
                "baseline_ssim": f"{float(group[0]['baseline_ssim']):.6f}",
                "baseline_nc": f"{float(group[0]['baseline_nc']):.6f}",
                "attacked_nc_mean": f"{statistics.mean(float(row['attacked_nc']) for row in group):.6f}",
                "attacked_nc_std": f"{statistics.stdev(float(row['attacked_nc']) for row in group):.6f}",
                "attacked_extracted_ssim_mean": f"{statistics.mean(float(row['attacked_extracted_ssim']) for row in group):.6f}",
                "attacked_extracted_ssim_std": f"{statistics.stdev(float(row['attacked_extracted_ssim']) for row in group):.6f}",
            }
        )
    return output


if __name__ == "__main__":
    write_rows(
        REPORT_ROOT / "internet_video" / "factor_summary.csv",
        ["factor", "level", "observations", "mean_extracted_ssim", "std_extracted_ssim"],
        public_factor_rows(),
    )
    write_rows(
        REPORT_ROOT / "classic_baseline_summary.csv",
        [
            "method",
            "baseline_psnr_db",
            "baseline_ssim",
            "baseline_nc",
            "attacked_nc_mean",
            "attacked_nc_std",
            "attacked_extracted_ssim_mean",
            "attacked_extracted_ssim_std",
        ],
        baseline_rows(),
    )
    print("Wrote CRC statistical summaries.")
