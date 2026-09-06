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


CONFIGURATIONS = ("golden_balance", "robustness_focus", "deep_level_alternative")
SEVERITIES = (
    ("low", gaussian_noise, {"sigma": 5, "seed": 0}),
    ("medium", gaussian_noise, {"sigma": 10, "seed": 0}),
    ("high", gaussian_noise, {"sigma": 20, "seed": 0}),
    ("low", salt_and_pepper_noise, {"amount": 0.005, "seed": 0}),
    ("medium", salt_and_pepper_noise, {"amount": 0.01, "seed": 0}),
    ("high", salt_and_pepper_noise, {"amount": 0.03, "seed": 0}),
    ("low", jpeg_compression, {"quality": 90}),
    ("medium", jpeg_compression, {"quality": 50}),
    ("high", jpeg_compression, {"quality": 30}),
    ("low", cropping, {"crop_fraction": 0.10}),
    ("medium", cropping, {"crop_fraction": 0.20}),
    ("high", cropping, {"crop_fraction": 0.30}),
    ("low", brightness_contrast_mod, {"brightness": 5, "contrast": 1.05}),
    ("medium", brightness_contrast_mod, {"brightness": 10, "contrast": 1.1}),
    ("high", brightness_contrast_mod, {"brightness": 20, "contrast": 1.2}),
    ("low", scaling_resizing, {"scale": 0.90}),
    ("medium", scaling_resizing, {"scale": 0.75}),
    ("high", scaling_resizing, {"scale": 0.50}),
)

COMBINED_ATTACKS = (
    (
        "compression_resize",
        (("jpeg", jpeg_compression, {"quality": 50}), ("resize", scaling_resizing, {"scale": 0.75})),
    ),
    (
        "noise_compression",
        (("noise", gaussian_noise, {"sigma": 10, "seed": 0}), ("jpeg", jpeg_compression, {"quality": 50})),
    ),
    (
        "crop_brightness",
        (("crop", cropping, {"crop_fraction": 0.20}), ("brightness", brightness_contrast_mod, {"brightness": 10, "contrast": 1.1})),
    ),
    (
        "noise_resize_compression",
        (
            ("noise", gaussian_noise, {"sigma": 10, "seed": 0}),
            ("resize", scaling_resizing, {"scale": 0.75}),
            ("jpeg", jpeg_compression, {"quality": 50}),
        ),
    ),
)


def read_configuration(configuration_dir):
    with open(os.path.join(configuration_dir, "results.csv"), newline="", encoding="utf-8") as result_file:
        return next(csv.DictReader(result_file))


def measure_result(original, watermarked, attacked, watermark, configuration, output_dir, name, attack_type, parameters):
    attacked_path = os.path.join(output_dir, f"{name}.png")
    extracted_path = os.path.join(output_dir, f"{name}_extracted.png")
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
    return {
        "configuration": configuration["name"],
        "attack_type": attack_type,
        "attack": name,
        "parameters": parameters,
        "attacked_psnr_db": calculate_psnr(watermarked, attacked),
        "attacked_ssim": calculate_ssim(watermarked, attacked),
        "watermark_nc": calculate_nc(watermark_for_comparison, extracted),
        "extracted_psnr_db": calculate_psnr(watermark_for_comparison, extracted),
        "extracted_ssim": calculate_ssim(watermark_for_comparison, extracted),
        "attacked_image": attacked_path,
        "extracted_watermark": extracted_path,
    }


def evaluate_configuration(configuration_dir, watermark, output_root):
    configuration = read_configuration(configuration_dir)
    configuration_name = configuration["name"]
    original = cv2.imread(os.path.join(configuration_dir, "original.png"), cv2.IMREAD_COLOR)
    watermarked = cv2.imread(os.path.join(configuration_dir, "watermarked.png"), cv2.IMREAD_COLOR)
    if original is None or watermarked is None:
        raise SystemExit(f"Missing Stage 2 images in {configuration_dir}")

    severity_dir = os.path.join(output_root, "severity_levels", configuration_name)
    combined_dir = os.path.join(output_root, "combined_attacks", configuration_name)
    os.makedirs(severity_dir, exist_ok=True)
    os.makedirs(combined_dir, exist_ok=True)
    severity_rows = []
    for severity, attack_function, parameters in SEVERITIES:
        attack_name = attack_function.__name__.replace("_mod", "")
        name = f"{attack_name}_{severity}"
        attacked = attack_function(watermarked, **parameters)
        severity_rows.append(
            measure_result(
                original,
                watermarked,
                attacked,
                watermark,
                configuration,
                severity_dir,
                name,
                "severity",
                f"severity={severity}; " + "; ".join(f"{key}={value}" for key, value in parameters.items()),
            )
        )

    combined_rows = []
    for sequence_name, sequence in COMBINED_ATTACKS:
        attacked = watermarked.copy()
        steps = []
        for step_name, attack_function, parameters in sequence:
            attacked = attack_function(attacked, **parameters)
            steps.append(step_name)
        combined_rows.append(
            measure_result(
                original,
                watermarked,
                attacked,
                watermark,
                configuration,
                combined_dir,
                sequence_name,
                "combined",
                " -> ".join(steps),
            )
        )
    return severity_rows, combined_rows


def write_rows(path, rows):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    if not rows:
        return
    with open(path, "w", newline="", encoding="utf-8") as report_file:
        writer = csv.DictWriter(report_file, fieldnames=rows[0].keys())
        writer.writeheader()
        writer.writerows(rows)


def main():
    parser = argparse.ArgumentParser(description="Run image severity and combined-attack robustness tests.")
    parser.add_argument("--stage2-root", default=os.path.join("media", "stage2_recommended_configs"))
    parser.add_argument("--watermark", default=os.path.join("sample", "watermark.png"))
    parser.add_argument("--output", default=os.path.join("media", "stage2_extended_robustness"))
    args = parser.parse_args()
    watermark = cv2.imread(args.watermark, cv2.IMREAD_GRAYSCALE)
    if watermark is None:
        raise SystemExit(f"Could not read watermark: {args.watermark}")

    severity_rows = []
    combined_rows = []
    for configuration_name in CONFIGURATIONS:
        current_severity, current_combined = evaluate_configuration(
            os.path.join(args.stage2_root, configuration_name), watermark, args.output
        )
        severity_rows.extend(current_severity)
        combined_rows.extend(current_combined)

    write_rows(os.path.join(args.output, "severity_results.csv"), severity_rows)
    write_rows(os.path.join(args.output, "combined_attack_results.csv"), combined_rows)
    print(f"Severity evaluations: {len(severity_rows)}")
    print(f"Combined evaluations: {len(combined_rows)}")


if __name__ == "__main__":
    main()
