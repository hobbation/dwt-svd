"""Compare classic transform-domain watermarking baselines on the primary image study."""

import csv
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import cv2
import numpy as np
import pywt

from attacks import (
    brightness_contrast_mod,
    cropping,
    gaussian_noise,
    jpeg_compression,
    salt_and_pepper_noise,
    scaling_resizing,
)
from metrics import calculate_nc, calculate_psnr, calculate_ssim
from run_video_watermark import randomized_svd


ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
IMAGE_PATH = os.path.join(ROOT, "eabc51c8a7c1ac63c554d2e37d60edc7.jpg")
WATERMARK_PATH = os.path.join(ROOT, "sample", "watermark.png")
OUTPUT_ROOT = os.path.join(ROOT, "media", "classic_baselines")
TARGET_SIZE = (640, 480)
ALPHA = 0.05
WAVELET = "db2"
LEVEL = 2
SUBBAND = "LL"
SVD_RANK = 128
DCT_GAIN = 12.0
DWT_GAIN = 12.0
SVD_WATERMARK_SCALE = 255.0

ATTACKS = (
    ("gaussian_noise", gaussian_noise, {"sigma": 10, "seed": 0}),
    ("salt_and_pepper_noise", salt_and_pepper_noise, {"amount": 0.01, "seed": 0}),
    ("jpeg_compression", jpeg_compression, {"quality": 30}),
    ("cropping", cropping, {"crop_fraction": 0.2}),
    ("brightness_contrast", brightness_contrast_mod, {"brightness": 10, "contrast": 1.1}),
    ("scaling_resizing", scaling_resizing, {"scale": 0.75}),
)


BASELINES = (
    "dct_additive",
    "dwt_additive",
    "dwt_svd_singular_value_modification",
    "dwt_svd_project_method",
)


def subband_parts(image, wavelet=WAVELET, level=LEVEL):
    coefficients = pywt.wavedec2(image.astype(np.float64), wavelet, level=level)
    return coefficients, coefficients[0]


def put_ll(coefficients, subband):
    updated = list(coefficients)
    updated[0] = subband
    return updated


def reconstruct_y(coefficients, wavelet):
    return np.clip(pywt.waverec2(coefficients, wavelet), 0, 255).astype(np.uint8)


def y_channel(frame):
    return cv2.cvtColor(frame, cv2.COLOR_BGR2YCrCb)[:, :, 0]


def merge_y(frame, y):
    ycrcb = cv2.cvtColor(frame, cv2.COLOR_BGR2YCrCb)
    _, cr, cb = cv2.split(ycrcb)
    return cv2.cvtColor(cv2.merge((y, cr, cb)), cv2.COLOR_YCrCb2BGR)


def normalize_watermark(watermark, shape):
    resized = cv2.resize(watermark, (shape[1], shape[0]), interpolation=cv2.INTER_LINEAR)
    return resized.astype(np.float64) / 255.0, resized


def embed_dct(original, watermark):
    y = y_channel(original).astype(np.float64)
    wm, _ = normalize_watermark(watermark, y.shape)
    transformed = cv2.dct(y)
    transformed += ALPHA * DCT_GAIN * (wm - 0.5)
    return merge_y(original, np.clip(cv2.idct(transformed), 0, 255).astype(np.uint8))


def extract_dct(original, watermarked, watermark):
    original_y = y_channel(original).astype(np.float64)
    watermarked_y = y_channel(watermarked).astype(np.float64)
    difference = (cv2.dct(watermarked_y) - cv2.dct(original_y)) / (ALPHA * DCT_GAIN)
    recovered = np.clip((difference + 0.5) * 255.0, 0, 255).astype(np.uint8)
    return cv2.resize(recovered, (watermark.shape[1], watermark.shape[0]), interpolation=cv2.INTER_LINEAR)


def embed_dwt_additive(original, watermark):
    y = y_channel(original)
    coefficients, subband = subband_parts(y)
    wm, _ = normalize_watermark(watermark, subband.shape)
    modified = subband + ALPHA * DWT_GAIN * (wm - 0.5)
    return merge_y(original, reconstruct_y(put_ll(coefficients, modified), WAVELET))


def extract_dwt_additive(original, watermarked, watermark):
    original_coefficients, original_subband = subband_parts(y_channel(original))
    watermarked_coefficients, watermarked_subband = subband_parts(y_channel(watermarked))
    difference = (watermarked_subband - original_subband) / (ALPHA * DWT_GAIN)
    recovered = np.clip((difference + 0.5) * 255.0, 0, 255).astype(np.uint8)
    return cv2.resize(recovered, (watermark.shape[1], watermark.shape[0]), interpolation=cv2.INTER_LINEAR)


def embed_dwt_svd_standard(original, watermark):
    y = y_channel(original)
    coefficients, subband = subband_parts(y)
    wm_float, _ = normalize_watermark(watermark, subband.shape)
    wm_float *= SVD_WATERMARK_SCALE
    _, singular_values, _ = np.linalg.svd(subband, full_matrices=False)
    watermark_left, watermark_values, watermark_right = np.linalg.svd(wm_float, full_matrices=False)
    rank = min(SVD_RANK, len(singular_values), len(watermark_values))
    host_left, _, host_right = np.linalg.svd(subband, full_matrices=False)
    modified = host_left[:, :rank] @ np.diag(singular_values[:rank] + ALPHA * watermark_values[:rank]) @ host_right[:rank, :]
    return merge_y(original, reconstruct_y(put_ll(coefficients, modified), WAVELET))


def extract_dwt_svd_standard(original, watermarked, watermark):
    _, original_subband = subband_parts(y_channel(original))
    _, watermarked_subband = subband_parts(y_channel(watermarked))
    _, original_values, _ = np.linalg.svd(original_subband, full_matrices=False)
    _, watermarked_values, _ = np.linalg.svd(watermarked_subband, full_matrices=False)
    wm_float, _ = normalize_watermark(watermark, original_subband.shape)
    watermark_left, watermark_values, watermark_right = np.linalg.svd(wm_float, full_matrices=False)
    rank = min(SVD_RANK, len(original_values), len(watermarked_values), len(watermark_values))
    recovered_values = (watermarked_values[:rank] - original_values[:rank]) / ALPHA
    recovered = watermark_left[:, :rank] @ np.diag(recovered_values) @ watermark_right[:rank, :]
    recovered_range = recovered.max() - recovered.min()
    if recovered_range == 0:
        return np.zeros_like(watermark)
    recovered = 255 * (recovered - recovered.min()) / recovered_range
    return cv2.resize(np.clip(recovered, 0, 255).astype(np.uint8), (watermark.shape[1], watermark.shape[0]), interpolation=cv2.INTER_LINEAR)


def embed_project_method(original, watermark):
    y = y_channel(original)
    coefficients, subband = subband_parts(y)
    wm_float, _ = normalize_watermark(watermark, subband.shape)
    wm_float *= SVD_WATERMARK_SCALE
    host_left, _, host_right = randomized_svd(subband, rank=SVD_RANK)
    _, watermark_values, _ = randomized_svd(wm_float, rank=SVD_RANK)
    modified = subband + host_left @ np.diag(ALPHA * watermark_values) @ host_right
    return merge_y(original, reconstruct_y(put_ll(coefficients, modified), WAVELET))


def extract_project_method(original, watermarked, watermark):
    original_y = y_channel(original)
    watermarked_y = y_channel(watermarked)
    _, original_subband = subband_parts(original_y)
    _, watermarked_subband = subband_parts(watermarked_y)
    host_left, original_values, host_right = randomized_svd(original_subband, rank=SVD_RANK)
    _, watermarked_values, _ = randomized_svd(watermarked_subband, rank=SVD_RANK)
    wm_float, _ = normalize_watermark(watermark, original_subband.shape)
    _, watermark_values, _ = randomized_svd(wm_float, rank=SVD_RANK)
    recovered_values = (watermarked_values - original_values) / ALPHA
    recovered = host_left @ np.diag(recovered_values) @ host_right
    recovered_range = recovered.max() - recovered.min()
    if recovered_range == 0:
        return np.zeros_like(watermark)
    recovered = 255 * (recovered - recovered.min()) / recovered_range
    return cv2.resize(np.clip(recovered, 0, 255).astype(np.uint8), (watermark.shape[1], watermark.shape[0]), interpolation=cv2.INTER_LINEAR)


METHODS = {
    "dct_additive": (embed_dct, extract_dct),
    "dwt_additive": (embed_dwt_additive, extract_dwt_additive),
    "dwt_svd_singular_value_modification": (embed_dwt_svd_standard, extract_dwt_svd_standard),
    "dwt_svd_project_method": (embed_project_method, extract_project_method),
}


def metric_row(method, attack, original, watermarked, attacked, extracted, baseline_extracted, watermark):
    watermark_for_comparison = cv2.resize(watermark, (extracted.shape[1], extracted.shape[0]))
    return {
        "method": method,
        "svd_watermark_scale": SVD_WATERMARK_SCALE,
        "attack": attack,
        "baseline_psnr_db": calculate_psnr(y_channel(original), y_channel(watermarked)),
        "baseline_ssim": calculate_ssim(y_channel(original), y_channel(watermarked)),
        "baseline_nc": calculate_nc(watermark_for_comparison, baseline_extracted),
        "attacked_psnr_db": calculate_psnr(y_channel(watermarked), y_channel(attacked)),
        "attacked_ssim": calculate_ssim(y_channel(watermarked), y_channel(attacked)),
        "attacked_nc": calculate_nc(watermark_for_comparison, extracted),
        "attacked_extracted_psnr_db": calculate_psnr(watermark_for_comparison, extracted),
        "attacked_extracted_ssim": calculate_ssim(watermark_for_comparison, extracted),
    }


def main():
    original = cv2.imread(IMAGE_PATH, cv2.IMREAD_COLOR)
    watermark = cv2.imread(WATERMARK_PATH, cv2.IMREAD_GRAYSCALE)
    if original is None or watermark is None:
        raise SystemExit("Could not read the primary host or watermark")
    original = cv2.resize(original, TARGET_SIZE, interpolation=cv2.INTER_AREA)
    os.makedirs(OUTPUT_ROOT, exist_ok=True)
    rows = []
    for method, (embed_method, extract_method) in METHODS.items():
        watermarked = embed_method(original, watermark)
        method_dir = os.path.join(OUTPUT_ROOT, method)
        os.makedirs(method_dir, exist_ok=True)
        cv2.imwrite(os.path.join(method_dir, "watermarked.png"), watermarked)
        baseline_extracted = extract_method(original, watermarked, watermark)
        cv2.imwrite(os.path.join(method_dir, "extracted.png"), baseline_extracted)
        for attack_name, attack_function, parameters in ATTACKS:
            attacked = attack_function(watermarked, **parameters)
            extracted = extract_method(original, attacked, watermark)
            cv2.imwrite(os.path.join(method_dir, f"{attack_name}.png"), attacked)
            cv2.imwrite(os.path.join(method_dir, f"{attack_name}_extracted.png"), extracted)
            rows.append(metric_row(method, attack_name, original, watermarked, attacked, extracted, baseline_extracted, watermark))
    report_path = os.path.join(OUTPUT_ROOT, "classic_baseline_comparison.csv")
    with open(report_path, "w", newline="", encoding="utf-8") as report_file:
        writer = csv.DictWriter(report_file, fieldnames=rows[0].keys())
        writer.writeheader()
        writer.writerows(rows)
    print(f"Wrote {len(rows)} baseline attack rows to {report_path}")


if __name__ == "__main__":
    main()
