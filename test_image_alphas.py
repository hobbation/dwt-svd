import os
import argparse
import csv

import cv2

from metrics import calculate_psnr, calculate_ssim
from run_video_watermark import embed_watermark_frame


PROJECT_ROOT = os.path.dirname(__file__)
SAMPLE_IMAGE_PATH = os.path.join(PROJECT_ROOT, "sample", "sample.jpg")
WATERMARK_PATHS = {
    "watermark1": os.path.join(PROJECT_ROOT, "sample", "watermark.png"),
    "watermark2": os.path.join(PROJECT_ROOT, "sample", "watermark2.png"),
    "watermark3": os.path.join(PROJECT_ROOT, "sample", "watermark3.jpg"),
}
OUTPUT_DIR = os.path.join(PROJECT_ROOT, "media", "image_watermark_tests")
DEFAULT_TARGET_SIZE = (640, 480)
ALPHA_VALUES = (0.01, 0.05, 0.1, 0.15, 0.2)


def main():
    parser = argparse.ArgumentParser(description="Run the agreed alpha sweep on one image.")
    parser.add_argument("--width", type=int, default=DEFAULT_TARGET_SIZE[0])
    parser.add_argument("--height", type=int, default=DEFAULT_TARGET_SIZE[1])
    args = parser.parse_args()
    target_size = (args.width, args.height)
    os.makedirs(OUTPUT_DIR, exist_ok=True)
    image_sample = cv2.imread(SAMPLE_IMAGE_PATH, cv2.IMREAD_COLOR)
    if image_sample is None:
        raise SystemExit(f"Could not read sample image: {SAMPLE_IMAGE_PATH}")
    image_sample = cv2.resize(image_sample, target_size)
    rows = []

    for watermark_name, watermark_path in WATERMARK_PATHS.items():
        watermark = cv2.imread(watermark_path, cv2.IMREAD_GRAYSCALE)
        if watermark is None:
            raise SystemExit(f"Could not read watermark: {watermark_path}")
        watermark_output_dir = os.path.join(OUTPUT_DIR, watermark_name)
        os.makedirs(watermark_output_dir, exist_ok=True)
        cv2.imwrite(
            os.path.join(watermark_output_dir, f"original_sample_{target_size[0]}x{target_size[1]}.png"),
            image_sample,
        )

        for alpha in ALPHA_VALUES:
            watermarked_image, *_ = embed_watermark_frame(
                image_sample,
                watermark,
                alpha=alpha,
                wavelet="haar",
            )
            output_path = os.path.join(watermark_output_dir, f"watermarked_alpha_{alpha:.2f}.png")
            cv2.imwrite(output_path, watermarked_image)
            rows.append({
                "watermark": watermark_name,
                "alpha": alpha,
                "psnr_db": calculate_psnr(image_sample, watermarked_image),
                "ssim": calculate_ssim(image_sample, watermarked_image),
                "output": output_path,
            })
            print(f"Saved {watermark_name}, alpha={alpha}: {output_path}")

    results_path = os.path.join(OUTPUT_DIR, "alpha_sweep_results.csv")
    if rows:
        with open(results_path, "w", newline="", encoding="utf-8") as results_file:
            writer = csv.DictWriter(results_file, fieldnames=rows[0].keys())
            writer.writeheader()
            writer.writerows(rows)
        print(f"Saved metrics: {results_path}")


if __name__ == "__main__":
    main()