import argparse
import csv
import os

import cv2

from evaluate_video_attacks import evaluate_attack
from video_attacks import VIDEO_ATTACKS
from video_pipeline import process_video, video_properties


CONFIGURATION = {
    "wavelet": "db2",
    "level": 2,
    "subband": "LL",
    "alpha": 0.10,
    "svd_rank": 128,
}


def write_rows(path, rows):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    if not rows:
        return
    with open(path, "w", newline="", encoding="utf-8") as report_file:
        writer = csv.DictWriter(report_file, fieldnames=rows[0].keys())
        writer.writeheader()
        writer.writerows(rows)


def main():
    parser = argparse.ArgumentParser(description="Evaluate all internet video codec variants.")
    parser.add_argument("--root", default=os.path.join("media", "internet_samples"))
    parser.add_argument("--watermark", default=os.path.join("media", "internet_samples", "images", "watermarks", "project_watermark.png"))
    parser.add_argument("--output", default=os.path.join("media", "internet_video_results"))
    parser.add_argument("--width", type=int, default=640)
    parser.add_argument("--height", type=int, default=480)
    parser.add_argument("--metric-stride", type=int, default=10)
    args = parser.parse_args()
    watermark = cv2.imread(args.watermark, cv2.IMREAD_GRAYSCALE)
    if watermark is None:
        raise SystemExit(f"Could not read watermark: {args.watermark}")

    variants_dir = os.path.join(args.root, "videos", "variants")
    if not os.path.exists(variants_dir):
        raise SystemExit(f"Variants directory not found: {variants_dir}. Run prepare_internet_dataset.py first.")

    variant_paths = sorted(
        os.path.join(variants_dir, name)
        for name in os.listdir(variants_dir)
        if name.lower().endswith(".mp4")
    )
    if len(variant_paths) != 36:
        raise SystemExit(f"Expected 36 variants, found {len(variant_paths)}")

    baseline_rows = []
    attack_rows = []
    for index, video_path in enumerate(variant_paths, start=1):
        variant_name = os.path.splitext(os.path.basename(video_path))[0]
        variant_dir = os.path.join(args.output, variant_name)
        attacks_dir = os.path.join(variant_dir, "attacks")
        watermarked_path = os.path.join(variant_dir, "watermarked.mp4")
        restored_path = os.path.join(variant_dir, "restored.mp4")
        print(f"[{index}/36] {variant_name}")
        baseline = process_video(
            video_path,
            watermark,
            watermarked_path,
            restored_path,
            configuration=CONFIGURATION,
            target_size=(args.width, args.height),
            metric_stride=args.metric_stride,
            resize_mode="fit",
        )
        source_properties = video_properties(video_path)
        baseline.update({
            "variant": variant_name,
            "source_codec_conditions": variant_name,
            "source_fps": source_properties["fps"],
            "source_frames": source_properties["frame_count"],
            "source_resolution": f"{source_properties['width']}x{source_properties['height']}",
        })
        baseline_rows.append(baseline)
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
                CONFIGURATION,
                args.metric_stride,
            )
            for row in current_rows:
                row.update({
                    "variant": variant_name,
                    "source_codec_conditions": variant_name,
                    "video_width": properties["width"],
                    "video_height": properties["height"],
                    "video_fps": properties["fps"],
                })
            attack_rows.extend(current_rows)

    reports_dir = os.path.join(args.output, "reports")
    write_rows(os.path.join(reports_dir, "internet_video_variant_baselines.csv"), baseline_rows)
    write_rows(os.path.join(reports_dir, "internet_video_variant_attacks.csv"), attack_rows)
    print(f"Baseline rows: {len(baseline_rows)}")
    print(f"Attack rows: {len(attack_rows)}")


if __name__ == "__main__":
    main()
