import argparse
import csv
import os

import cv2
import numpy as np
import pywt

from metrics import calculate_nc, calculate_psnr, calculate_ssim
from run_video_watermark import embed_watermark_frame


DEFAULT_SIZE = (640, 480)
ALPHAS = (0.01, 0.05, 0.1, 0.15, 0.2)
LEVELS = (1, 2, 3)
WAVELETS = ("haar", "db2", "db4", "sym2", "sym4")
SUBBANDS = ("LL", "LH", "HL", "HH")


def extract_watermark(original_image, watermarked_image, watermark, alpha, wavelet, level, subband):
    if subband not in ("LL", "LH", "HL", "HH"):
        raise ValueError(f"subband must be one of: LL, LH, HL, HH; got {subband}")
    if len(original_image.shape) == 2:
        original_image = cv2.cvtColor(original_image, cv2.COLOR_GRAY2BGR)
    if len(watermarked_image.shape) == 2:
        watermarked_image = cv2.cvtColor(watermarked_image, cv2.COLOR_GRAY2BGR)
    if original_image.shape != watermarked_image.shape:
        watermarked_image = cv2.resize(
            watermarked_image, (original_image.shape[1], original_image.shape[0])
        )
    if len(watermark.shape) == 3:
        watermark = cv2.cvtColor(watermark, cv2.COLOR_BGR2GRAY)

    original_y = cv2.cvtColor(original_image, cv2.COLOR_BGR2YCrCb)[:, :, 0]
    watermarked_y = cv2.cvtColor(watermarked_image, cv2.COLOR_BGR2YCrCb)[:, :, 0]
    original_coefficients = pywt.wavedec2(original_y.astype(np.float64), wavelet, level=level)
    watermarked_coefficients = pywt.wavedec2(watermarked_y.astype(np.float64), wavelet, level=level)

    def selected_subband(coefficients):
        if subband == "LL":
            return coefficients[0]
        return coefficients[1][{"LH": 0, "HL": 1, "HH": 2}[subband]]

    original_subband = selected_subband(original_coefficients)
    watermarked_subband = selected_subband(watermarked_coefficients)
    watermark_resized = cv2.resize(
        watermark, (original_subband.shape[1], original_subband.shape[0]), interpolation=cv2.INTER_LINEAR
    ).astype(np.float64)
    original_singular_values = np.linalg.svd(original_subband, compute_uv=False)
    watermarked_singular_values = np.linalg.svd(watermarked_subband, compute_uv=False)
    watermark_left, _, watermark_right = np.linalg.svd(watermark_resized, full_matrices=False)
    rank = min(len(original_singular_values), len(watermarked_singular_values), watermark_left.shape[1])
    recovered_values = (watermarked_singular_values[:rank] - original_singular_values[:rank]) / alpha
    recovered = watermark_left[:, :rank] @ np.diag(recovered_values) @ watermark_right[:rank, :]
    recovered_range = recovered.max() - recovered.min()
    if recovered_range == 0:
        return np.zeros((original_subband.shape[0], original_subband.shape[1]), dtype=np.uint8)
    recovered = 255 * (recovered - recovered.min()) / recovered_range
    return np.clip(recovered, 0, 255).astype(np.uint8)


def run_sweep(image, watermark, output_csv, quick_test):
    wavelets = (WAVELETS[0],) if quick_test else WAVELETS
    levels = (1,) if quick_test else LEVELS
    subbands = (SUBBANDS[0],) if quick_test else SUBBANDS
    alphas = (ALPHAS[0],) if quick_test else ALPHAS
    rows = []
    for wavelet in wavelets:
        for level in levels:
            for subband in subbands:
                for alpha in alphas:
                    watermarked, *_ = embed_watermark_frame(
                        image, watermark, alpha=alpha, wavelet=wavelet, level=level, subband=subband
                    )
                    extracted = extract_watermark(image, watermarked, watermark, alpha, wavelet, level, subband)
                    watermark_for_comparison = cv2.resize(watermark, (extracted.shape[1], extracted.shape[0]))
                    rows.append(
                        {
                            "wavelet": wavelet,
                            "level": level,
                            "subband": subband,
                            "alpha": alpha,
                            "watermarked_psnr_db": calculate_psnr(image, watermarked),
                            "watermarked_ssim": calculate_ssim(image, watermarked),
                            "watermark_nc": calculate_nc(watermark_for_comparison, extracted),
                            "extracted_psnr_db": calculate_psnr(watermark_for_comparison, extracted),
                            "extracted_ssim": calculate_ssim(watermark_for_comparison, extracted),
                        }
                    )

    os.makedirs(os.path.dirname(os.path.abspath(output_csv)), exist_ok=True)
    with open(output_csv, "w", newline="", encoding="utf-8") as results_file:
        writer = csv.DictWriter(results_file, fieldnames=rows[0].keys())
        writer.writeheader()
        writer.writerows(rows)
    return len(rows)


def main():
    parser = argparse.ArgumentParser(description="Stage 1 image-only DWT-SVD parameter sweep.")
    parser.add_argument("--image", default=os.path.join("sample", "sample.jpg"))
    parser.add_argument("--watermark", default=os.path.join("sample", "watermark.png"))
    parser.add_argument("--output", default=os.path.join("media", "image_watermark_tests", "parameter_sweep_results.csv"))
    parser.add_argument("--width", type=int, default=DEFAULT_SIZE[0])
    parser.add_argument("--height", type=int, default=DEFAULT_SIZE[1])
    parser.add_argument("--quick_test", action="store_true")
    args = parser.parse_args()

    image = cv2.imread(args.image, cv2.IMREAD_COLOR)
    watermark = cv2.imread(args.watermark, cv2.IMREAD_GRAYSCALE)
    if image is None:
        raise SystemExit(f"Could not read image: {args.image}")
    if watermark is None:
        raise SystemExit(f"Could not read watermark: {args.watermark}")
    image = cv2.resize(image, (args.width, args.height))
    count = run_sweep(image, watermark, args.output, args.quick_test)
    print(f"Wrote {count} image experiments to {args.output}")


if __name__ == "__main__":
    main()