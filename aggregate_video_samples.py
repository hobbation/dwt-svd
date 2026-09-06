import argparse
import csv
import glob
import os


def read_rows(pattern):
    rows = []
    for path in sorted(glob.glob(pattern, recursive=True)):
        sample_unit = os.path.basename(os.path.dirname(path))
        with open(path, newline="", encoding="utf-8") as report_file:
            for row in csv.DictReader(report_file):
                row["sample_unit"] = sample_unit
                rows.append(row)
    return rows


def main():
    parser = argparse.ArgumentParser(description="Aggregate multi-sample video baseline and attack reports.")
    parser.add_argument("--root", default=os.path.join("media", "video_all_samples"))
    args = parser.parse_args()
    baseline_rows = read_rows(os.path.join(args.root, "results", "*", "video_stage2_summary.csv"))
    attack_rows = read_rows(os.path.join(args.root, "results", "*", "video_robustness_summary.csv"))
    if not baseline_rows or not attack_rows:
        raise SystemExit("No complete sample reports found")
    output_root = os.path.join(args.root, "reports")
    os.makedirs(output_root, exist_ok=True)
    baseline_path = os.path.join(output_root, "all_video_stage2_baselines.csv")
    attack_path = os.path.join(output_root, "all_video_attack_results.csv")
    baseline_fields = list({k: None for r in baseline_rows for k in r.keys()}.keys())
    attack_fields = list({k: None for r in attack_rows for k in r.keys()}.keys())
    with open(baseline_path, "w", newline="", encoding="utf-8") as baseline_file:
        writer = csv.DictWriter(baseline_file, fieldnames=baseline_fields)
        writer.writeheader()
        writer.writerows(baseline_rows)
    with open(attack_path, "w", newline="", encoding="utf-8") as attack_file:
        writer = csv.DictWriter(attack_file, fieldnames=attack_fields)
        writer.writeheader()
        writer.writerows(attack_rows)
    print(f"Baseline rows: {len(baseline_rows)}")
    print(f"Attack rows: {len(attack_rows)}")
    print(f"Baseline report: {baseline_path}")
    print(f"Attack report: {attack_path}")


if __name__ == "__main__":
    main()
