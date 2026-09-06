import argparse
import csv
import os

import cv2

from attacks import (
    brightness_contrast_mod,
    cropping,
    gaussian_noise,
    jpeg_compression,
    salt_and_pepper_noise,
    scaling_resizing,
)
from metrics import calculate_nc, calculate_psnr, calculate_ssim
from optimization_sweep import extract_watermark


ATTACKS = (
    ("gaussian_noise", gaussian_noise, {"sigma": 10, "seed": 0}),
    ("salt_and_pepper_noise", salt_and_pepper_noise, {"amount": 0.01, "seed": 0}),
    ("jpeg_compression", jpeg_compression, {"quality": 30}),
    ("cropping", cropping, {"crop_fraction": 0.2}),
    ("brightness_contrast", brightness_contrast_mod, {"brightness": 10, "contrast": 1.1}),
    ("scaling_resizing", scaling_resizing, {"scale": 0.75}),
)


def evaluate_configuration(configuration_dir, watermark, output_root):
    configuration_name = os.path.basename(os.path.normpath(configuration_dir))
    original = cv2.imread(os.path.join(configuration_dir, "original.png"), cv2.IMREAD_COLOR)
    watermarked = cv2.imread(os.path.join(configuration_dir, "watermarked.png"), cv2.IMREAD_COLOR)
    if original is None or watermarked is None:
        raise SystemExit(f"Missing Stage 2 images in {configuration_dir}")
    with open(os.path.join(configuration_dir, "results.csv"), newline="", encoding="utf-8") as result_file:
        configuration = next(csv.DictReader(result_file))

    attack_dir = os.path.join(output_root, configuration_name)
    os.makedirs(attack_dir, exist_ok=True)
    rows = []
    for attack_name, attack_function, parameters in ATTACKS:
        attacked = attack_function(watermarked, **parameters)
        attacked_path = os.path.join(attack_dir, f"{attack_name}.png")
        extracted_path = os.path.join(attack_dir, f"{attack_name}_extracted.png")
        cv2.imwrite(attacked_path, attacked)
        extracted = extract_watermark(
            original,
            attacked,
            watermark,
            float(configuration["alpha"]),
            configuration["wavelet"],
            int(configuration["level"]),
            configuration["subband"],
        )
        cv2.imwrite(extracted_path, extracted)
        watermark_for_comparison = cv2.resize(watermark, (extracted.shape[1], extracted.shape[0]))
        rows.append(
            {
                "configuration": configuration_name,
                "attack": attack_name,
                "parameters": "; ".join(f"{key}={value}" for key, value in parameters.items()),
                "attacked_psnr_db": calculate_psnr(watermarked, attacked),
                "attacked_ssim": calculate_ssim(watermarked, attacked),
                "watermark_nc": calculate_nc(watermark_for_comparison, extracted),
                "extracted_psnr_db": calculate_psnr(watermark_for_comparison, extracted),
                "extracted_ssim": calculate_ssim(watermark_for_comparison, extracted),
                "attacked_image": attacked_path,
                "extracted_watermark": extracted_path,
            }
        )

    report_path = os.path.join(attack_dir, "robustness_results.csv")
    with open(report_path, "w", newline="", encoding="utf-8") as report_file:
        writer = csv.DictWriter(report_file, fieldnames=rows[0].keys())
        writer.writeheader()
        writer.writerows(rows)
    return rows


def main():
    parser = argparse.ArgumentParser(description="Evaluate image attacks against all Stage 2 configurations.")
    parser.add_argument("--stage2-root", default=os.path.join("media", "stage2_recommended_configs"))
    parser.add_argument("--watermark", default=os.path.join("sample", "watermark.png"))
    parser.add_argument("--output", default=os.path.join("media", "stage2_robustness"))
    args = parser.parse_args()
    watermark = cv2.imread(args.watermark, cv2.IMREAD_GRAYSCALE)
    if watermark is None:
        raise SystemExit(f"Could not read watermark: {args.watermark}")

    rows = []
    for configuration_name in ("golden_balance", "robustness_focus", "deep_level_alternative"):
        config_path = os.path.join(args.stage2_root, configuration_name)
        if not os.path.exists(config_path):
            continue
        rows.extend(evaluate_configuration(config_path, watermark, args.output))

    if not rows:
        raise SystemExit(f"No valid Stage 2 configurations found in {args.stage2_root}")

    summary_path = os.path.join(args.output, "robustness_results.csv")
    os.makedirs(args.output, exist_ok=True)
    with open(summary_path, "w", newline="", encoding="utf-8") as summary_file:
        writer = csv.DictWriter(summary_file, fieldnames=rows[0].keys())
        writer.writeheader()
        writer.writerows(rows)
    print(f"Evaluated {len(rows)} attack/configuration combinations")
    print(f"Summary: {summary_path}")


if __name__ == "__main__":
    main()