import argparse
import csv
import os

import cv2

from optimization_sweep import run_sweep


HOSTS = (
    ("fronalpstock_big", os.path.join("images", "hosts", "fronalpstock_big.jpg")),
    ("transparency_demo", os.path.join("images", "hosts", "transparency_demo.png")),
)
WATERMARKS = (
    ("javascript_logo", os.path.join("images", "watermarks", "javascript_logo.png")),
    ("project_watermark", os.path.join("images", "watermarks", "project_watermark.png")),
)


def main():
    parser = argparse.ArgumentParser(description="Run the complete 300-case sweep for internet image samples.")
    parser.add_argument("--root", default=os.path.join("media", "internet_samples"))
    parser.add_argument("--output", default=os.path.join("media", "internet_image_results"))
    parser.add_argument("--width", type=int, default=640)
    parser.add_argument("--height", type=int, default=480)
    parser.add_argument("--quick_test", action="store_true")
    args = parser.parse_args()
    rows = []
    for host_name, host_relative_path in HOSTS:
        host_path = os.path.join(args.root, host_relative_path)
        host = cv2.imread(host_path, cv2.IMREAD_COLOR)
        if host is None:
            raise SystemExit(f"Could not read host image: {host_path}")
        host = cv2.resize(host, (args.width, args.height))
        for watermark_name, watermark_relative_path in WATERMARKS:
            watermark_path = os.path.join(args.root, watermark_relative_path)
            watermark = cv2.imread(watermark_path, cv2.IMREAD_GRAYSCALE)
            if watermark is None:
                raise SystemExit(f"Could not read watermark: {watermark_path}")
            report_dir = os.path.join(args.output, host_name, watermark_name)
            report_path = os.path.join(report_dir, "parameter_sweep_results.csv")
            print(f"Processing host={host_name}, watermark={watermark_name}")
            count = run_sweep(host, watermark, report_path, quick_test=args.quick_test)
            rows.append({
                "host": host_name,
                "watermark": watermark_name,
                "width": args.width,
                "height": args.height,
                "rows": count,
                "report": report_path,
            })
    summary_path = os.path.join(args.output, "internet_image_experiment_summary.csv")
    os.makedirs(args.output, exist_ok=True)
    with open(summary_path, "w", newline="", encoding="utf-8") as summary_file:
        writer = csv.DictWriter(summary_file, fieldnames=rows[0].keys())
        writer.writeheader()
        writer.writerows(rows)
    print(f"Completed {len(rows)} image datasets")
    print(f"Total combinations: {sum(int(row['rows']) for row in rows)}")
    print(f"Summary: {summary_path}")


if __name__ == "__main__":
    main()
