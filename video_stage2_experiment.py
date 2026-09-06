import argparse
import csv
import os

import cv2

from evaluate_video_attacks import evaluate_attack
from video_attacks import VIDEO_ATTACKS
from video_pipeline import process_video


CONFIGURATIONS = (
    ("golden_balance", {"wavelet": "db2", "level": 2, "subband": "LL", "alpha": 0.05, "svd_rank": 128}),
    ("robustness_focus", {"wavelet": "db2", "level": 2, "subband": "LL", "alpha": 0.10, "svd_rank": 128}),
    ("deep_level_alternative", {"wavelet": "db4", "level": 3, "subband": "LL", "alpha": 0.10, "svd_rank": 128}),
)


def write_rows(path, rows):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    if not rows:
        return
    with open(path, "w", newline="", encoding="utf-8") as report_file:
        writer = csv.DictWriter(report_file, fieldnames=rows[0].keys())
        writer.writeheader()
        writer.writerows(rows)


def run_configuration(video_path, watermark, output_root, name, configuration, width, height, metric_stride, resize_mode):
    configuration_dir = os.path.join(output_root, name)
    attacks_dir = os.path.join(configuration_dir, "attacks")
    watermarked_path = os.path.join(configuration_dir, "watermarked.mp4")
    restored_path = os.path.join(configuration_dir, "restored.mp4")
    metrics_path = os.path.join(configuration_dir, "video_metrics.csv")
    preview_dir = os.path.join(configuration_dir, "previews")
    baseline = process_video(
        video_path,
        watermark,
        watermarked_path,
        restored_path,
        configuration=configuration,
        target_size=(width, height),
        metric_stride=metric_stride,
        preview_dir=preview_dir,
        resize_mode=resize_mode,
    )
    baseline["configuration"] = name
    write_rows(metrics_path, [baseline])

    attack_rows = []
    for attack_name, attack_function, parameters in VIDEO_ATTACKS:
        attack_path = os.path.join(attacks_dir, f"{attack_name}.mp4")
        current_rows, properties = evaluate_attack(
            video_path,
            watermarked_path,
            watermark,
            attack_path,
            attack_name,
            attack_function,
            parameters,
            configuration,
            metric_stride,
        )
        for row in current_rows:
            row["configuration"] = name
            row["video_width"] = properties["width"]
            row["video_height"] = properties["height"]
            row["video_fps"] = properties["fps"]
        attack_rows.extend(current_rows)
    write_rows(os.path.join(attacks_dir, "video_robustness_results.csv"), attack_rows)
    return baseline, attack_rows


def main():
    parser = argparse.ArgumentParser(description="Run all Stage 2 configurations through the complete video workflow.")
    parser.add_argument("--video", required=True)
    parser.add_argument("--watermark", required=True)
    parser.add_argument("--output", required=True)
    parser.add_argument("--width", type=int, default=640)
    parser.add_argument("--height", type=int, default=480)
    parser.add_argument("--metric-stride", type=int, default=10)
    parser.add_argument("--resize-mode", choices=("stretch", "fit"), default="stretch")
    args = parser.parse_args()
    watermark = cv2.imread(args.watermark, cv2.IMREAD_GRAYSCALE)
    if watermark is None:
        raise SystemExit(f"Could not read watermark: {args.watermark}")

    baseline_rows = []
    attack_rows = []
    for name, configuration in CONFIGURATIONS:
        print(f"Processing video configuration: {name}")
        baseline, current_attacks = run_configuration(
            args.video,
            watermark,
            args.output,
            name,
            configuration,
            args.width,
            args.height,
            args.metric_stride,
            args.resize_mode,
        )
        baseline_rows.append(baseline)
        attack_rows.extend(current_attacks)
    write_rows(os.path.join(args.output, "video_stage2_summary.csv"), baseline_rows)
    write_rows(os.path.join(args.output, "video_robustness_summary.csv"), attack_rows)
    print(f"Completed {len(baseline_rows)} video configurations")
    print(f"Wrote {len(attack_rows)} sampled attack rows")


if __name__ == "__main__":
    main()
