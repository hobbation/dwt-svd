import argparse
import csv
import os

import cv2

from metrics import calculate_nc, calculate_psnr, calculate_ssim
from optimization_sweep import extract_watermark
from video_attacks import get_video_attacks


def source_index_for_attack(attack_name, output_index, drop_interval=10):
    if attack_name != "frame_dropping":
        return output_index
    dropped_before = output_index // (drop_interval - 1)
    return output_index + dropped_before


def evaluate_attack(source_path, watermarked_path, watermark, output_path, attack_name, attack_function, parameters, configuration, metric_stride):
    attack_properties = attack_function(watermarked_path, output_path, **parameters)
    source_capture = cv2.VideoCapture(source_path)
    watermarked_capture = cv2.VideoCapture(watermarked_path)
    attacked_capture = cv2.VideoCapture(output_path)
    if not source_capture.isOpened() or not watermarked_capture.isOpened() or not attacked_capture.isOpened():
        raise RuntimeError(f"Could not open evaluation streams for {attack_name}")
    rows = []
    attacked_index = 0
    source_index = -1
    source_frame = None
    watermarked_frame = None
    while True:
        attacked_success, attacked_frame = attacked_capture.read()
        if not attacked_success:
            break
        target_source_index = source_index_for_attack(
            attack_name, attacked_index, parameters.get("drop_interval", 10)
        )
        while source_index < target_source_index:
            source_success, source_frame = source_capture.read()
            watermarked_success, watermarked_frame = watermarked_capture.read()
            if not source_success or not watermarked_success:
                break
            source_index += 1
        original_frame = source_frame
        baseline_frame = watermarked_frame
        source_success = original_frame is not None and source_index == target_source_index
        watermarked_success = baseline_frame is not None and source_index == target_source_index
        if not source_success or not watermarked_success:
            break
        original_frame = cv2.resize(
            original_frame,
            (attacked_frame.shape[1], attacked_frame.shape[0]),
            interpolation=cv2.INTER_AREA,
        )
        if baseline_frame.shape[:2] != attacked_frame.shape[:2]:
            baseline_frame = cv2.resize(
                baseline_frame,
                (attacked_frame.shape[1], attacked_frame.shape[0]),
                interpolation=cv2.INTER_AREA,
            )
        if attacked_index % metric_stride == 0:
            extracted = extract_watermark(
                original_frame,
                attacked_frame,
                watermark,
                configuration["alpha"],
                configuration["wavelet"],
                configuration["level"],
                configuration["subband"],
            )
            watermark_for_comparison = cv2.resize(watermark, (extracted.shape[1], extracted.shape[0]))
            attacked_y = cv2.cvtColor(attacked_frame, cv2.COLOR_BGR2YCrCb)[:, :, 0]
            baseline_y = cv2.cvtColor(baseline_frame, cv2.COLOR_BGR2YCrCb)[:, :, 0]
            rows.append(
                {
                    "attack": attack_name,
                    "parameters": "; ".join(f"{key}={value}" for key, value in parameters.items()),
                    "attacked_frames": attack_properties["output_frames"],
                    "source_frame_index": source_index,
                    "attacked_psnr_db": calculate_psnr(baseline_y, attacked_y),
                    "attacked_ssim": calculate_ssim(baseline_y, attacked_y),
                    "watermark_nc": calculate_nc(watermark_for_comparison, extracted),
                    "extracted_psnr_db": calculate_psnr(watermark_for_comparison, extracted),
                    "extracted_ssim": calculate_ssim(watermark_for_comparison, extracted),
                }
            )
            if attacked_index == 0:
                preview_path = os.path.join(os.path.dirname(output_path), f"{attack_name}_extracted_preview.png")
                cv2.imwrite(preview_path, extracted)
        attacked_index += 1
    source_capture.release()
    watermarked_capture.release()
    attacked_capture.release()
    return rows, attack_properties


def main():
    parser = argparse.ArgumentParser(description="Evaluate video attacks against one watermarked video.")
    parser.add_argument("--source", required=True)
    parser.add_argument("--watermarked", required=True)
    parser.add_argument("--watermark", required=True)
    parser.add_argument("--output", required=True)
    parser.add_argument("--wavelet", default="db2")
    parser.add_argument("--level", type=int, default=2)
    parser.add_argument("--subband", choices=("LL", "LH", "HL", "HH"), default="LL")
    parser.add_argument("--alpha", type=float, default=0.10)
    parser.add_argument("--metric-stride", type=int, default=10)
    parser.add_argument("--attack-profile", choices=("low", "medium", "high"), default="medium")
    args = parser.parse_args()
    watermark = cv2.imread(args.watermark, cv2.IMREAD_GRAYSCALE)
    if watermark is None:
        raise SystemExit(f"Could not read watermark: {args.watermark}")
    os.makedirs(args.output, exist_ok=True)
    configuration = {"wavelet": args.wavelet, "level": args.level, "subband": args.subband, "alpha": args.alpha}
    rows = []
    for attack_name, attack_function, parameters in get_video_attacks(args.attack_profile):
        attack_path = os.path.join(args.output, f"{attack_name}.mp4")
        current_rows, properties = evaluate_attack(
            args.source,
            args.watermarked,
            watermark,
            attack_path,
            attack_name,
            attack_function,
            parameters,
            configuration,
            args.metric_stride,
        )
        rows.extend(current_rows)
        print(f"{attack_name}: {properties['output_frames']} frames")
    report_path = os.path.join(args.output, "video_robustness_results.csv")
    with open(report_path, "w", newline="", encoding="utf-8") as report_file:
        writer = csv.DictWriter(report_file, fieldnames=rows[0].keys())
        writer.writeheader()
        writer.writerows(rows)
    print(f"Wrote {len(rows)} sampled attack metrics to {report_path}")


if __name__ == "__main__":
    main()
