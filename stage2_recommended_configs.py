import argparse
import csv
import os

import cv2

from metrics import calculate_nc, calculate_psnr, calculate_ssim
from optimization_sweep import extract_watermark
from run_video_watermark import embed_watermark_frame


DEFAULT_SIZE = (640, 480)
CONFIGURATIONS = (
    {
        "name": "golden_balance",
        "wavelet": "db2",
        "level": 2,
        "subband": "LL",
        "alpha": 0.05,
    },
    {
        "name": "robustness_focus",
        "wavelet": "db2",
        "level": 2,
        "subband": "LL",
        "alpha": 0.10,
    },
    {
        "name": "deep_level_alternative",
        "wavelet": "db4",
        "level": 3,
        "subband": "LL",
        "alpha": 0.10,
    },
)


def process_configuration(image, watermark, configuration, output_root):
    configuration_dir = os.path.join(output_root, configuration["name"])
    os.makedirs(configuration_dir, exist_ok=True)
    watermarked, *_ = embed_watermark_frame(
        image,
        watermark,
        alpha=configuration["alpha"],
        wavelet=configuration["wavelet"],
        level=configuration["level"],
        subband=configuration["subband"],
    )
    extracted = extract_watermark(
        image,
        watermarked,
        watermark,
        configuration["alpha"],
        configuration["wavelet"],
        configuration["level"],
        configuration["subband"],
    )
    watermark_for_comparison = cv2.resize(watermark, (extracted.shape[1], extracted.shape[0]))
    watermarked_path = os.path.join(configuration_dir, "watermarked.png")
    extracted_path = os.path.join(configuration_dir, "extracted_watermark.png")
    original_path = os.path.join(configuration_dir, "original.png")
    cv2.imwrite(original_path, image)
    cv2.imwrite(watermarked_path, watermarked)
    cv2.imwrite(extracted_path, extracted)

    row = {
        **configuration,
        "watermarked_psnr_db": calculate_psnr(image, watermarked),
        "watermarked_ssim": calculate_ssim(image, watermarked),
        "watermark_nc": calculate_nc(watermark_for_comparison, extracted),
        "extracted_psnr_db": calculate_psnr(watermark_for_comparison, extracted),
        "extracted_ssim": calculate_ssim(watermark_for_comparison, extracted),
        "original_image": original_path,
        "watermarked_image": watermarked_path,
        "extracted_watermark": extracted_path,
    }
    report_path = os.path.join(configuration_dir, "results.csv")
    with open(report_path, "w", newline="", encoding="utf-8") as report_file:
        writer = csv.DictWriter(report_file, fieldnames=row.keys())
        writer.writeheader()
        writer.writerow(row)
    return row


def main():
    default_image = os.path.join(os.path.dirname(__file__), "eabc51c8a7c1ac63c554d2e37d60edc7.jpg")
    if not os.path.exists(default_image):
        default_image = os.path.join(os.path.dirname(__file__), "sample", "sample.jpg")

    parser = argparse.ArgumentParser(description="Run the three recommended Stage 2 image configurations.")
    parser.add_argument("--image", default=default_image)
    parser.add_argument("--watermark", default=os.path.join(os.path.dirname(__file__), "sample", "watermark.png"))
    parser.add_argument("--output", default=os.path.join(os.path.dirname(__file__), "media", "stage2_recommended_configs"))
    parser.add_argument("--width", type=int, default=DEFAULT_SIZE[0])
    parser.add_argument("--height", type=int, default=DEFAULT_SIZE[1])
    args = parser.parse_args()

    image = cv2.imread(args.image, cv2.IMREAD_COLOR)
    watermark = cv2.imread(args.watermark, cv2.IMREAD_GRAYSCALE)
    if image is None:
        raise SystemExit(f"Could not read image: {args.image}")
    if watermark is None:
        raise SystemExit(f"Could not read watermark: {args.watermark}")
    image = cv2.resize(image, (args.width, args.height))

    rows = [process_configuration(image, watermark, configuration, args.output) for configuration in CONFIGURATIONS]
    summary_path = os.path.join(args.output, "stage2_summary.csv")
    with open(summary_path, "w", newline="", encoding="utf-8") as summary_file:
        writer = csv.DictWriter(summary_file, fieldnames=rows[0].keys())
        writer.writeheader()
        writer.writerows(rows)
    print(f"Processed {len(rows)} Stage 2 configurations")
    print(f"Summary: {summary_path}")


if __name__ == "__main__":
    main()