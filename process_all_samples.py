import csv
import math
import os
import shutil
import subprocess

import cv2
import numpy as np
import pywt

from remove_watermark import remove_watermark_frame
from run_video_watermark import embed_watermark_frame, normalized_correlation, randomized_svd


ALPHA = 0.05
WAVELET = "haar"
TARGET_SIZE = (640, 480)
METRIC_STRIDE = 10
SVD_RANK = 128


def mux_original_audio(video_only_path, source_path, output_path):
    ffmpeg = shutil.which("ffmpeg")
    if ffmpeg is None:
        shutil.copy2(video_only_path, output_path)
        return False
    subprocess.run(
        [
            ffmpeg,
            "-hide_banner",
            "-loglevel",
            "error",
            "-y",
            "-i",
            video_only_path,
            "-i",
            source_path,
            "-map",
            "0:v:0",
            "-map",
            "1:a:0?",
            "-c:v",
            "copy",
            "-c:a",
            "copy",
            "-shortest",
            output_path,
        ],
        check=True,
    )
    return True


def mean_squared_error(first_image, second_image):
    difference = first_image.astype(np.float64) - second_image.astype(np.float64)
    return float(np.mean(difference * difference))


def calculate_psnr(first_image, second_image):
    mse_value = mean_squared_error(first_image, second_image)
    if mse_value == 0:
        return float("inf")
    return float(10 * math.log10((255.0 * 255.0) / mse_value))


def calculate_ssim(first_image, second_image):
    first_float = first_image.astype(np.float64)
    second_float = second_image.astype(np.float64)
    mean_first = cv2.GaussianBlur(first_float, (11, 11), 1.5)
    mean_second = cv2.GaussianBlur(second_float, (11, 11), 1.5)
    variance_first = cv2.GaussianBlur(first_float * first_float, (11, 11), 1.5) - mean_first * mean_first
    variance_second = cv2.GaussianBlur(second_float * second_float, (11, 11), 1.5) - mean_second * mean_second
    covariance = cv2.GaussianBlur(first_float * second_float, (11, 11), 1.5) - mean_first * mean_second
    constant_one = 6.5025
    constant_two = 58.5225
    numerator = (2 * mean_first * mean_second + constant_one) * (2 * covariance + constant_two)
    denominator = (mean_first * mean_first + mean_second * mean_second + constant_one) * (
        variance_first + variance_second + constant_two
    )
    return float(np.mean(numerator / (denominator + 1e-12)))


def extract_watermark(original_frame, watermarked_frame, watermark, alpha):
    original_y = cv2.cvtColor(original_frame, cv2.COLOR_BGR2YCrCb)[:, :, 0]
    watermarked_y = cv2.cvtColor(watermarked_frame, cv2.COLOR_BGR2YCrCb)[:, :, 0]
    original_coefficients = pywt.dwt2(original_y, WAVELET)
    watermarked_coefficients = pywt.dwt2(watermarked_y, WAVELET)
    original_subband = original_coefficients[0]
    watermarked_subband = watermarked_coefficients[0]
    rank = min(SVD_RANK, original_subband.shape[0], original_subband.shape[1])
    _, original_singular_values, _ = randomized_svd(original_subband, rank=rank)
    _, watermarked_singular_values, _ = randomized_svd(watermarked_subband, rank=rank)
    _, watermark_singular_values, _ = randomized_svd(
        cv2.resize(watermark, (original_subband.shape[1], original_subband.shape[0])).astype(np.float64),
        rank=rank,
    )
    watermark_svd = np.linalg.svd(watermark.astype(np.float64), full_matrices=False)
    rank = min(len(watermarked_singular_values), len(watermark_svd[1]))
    recovered_values = (watermarked_singular_values[:rank] - original_singular_values[:rank]) / alpha
    recovered = watermark_svd[0][:, :rank] @ np.diag(recovered_values) @ watermark_svd[2][:rank, :]
    recovered_range = recovered.max() - recovered.min()
    if recovered_range == 0:
        return np.zeros_like(watermark)
    recovered = 255 * (recovered - recovered.min()) / recovered_range
    return np.clip(recovered, 0, 255).astype(np.uint8)


def video_properties(video_path):
    capture = cv2.VideoCapture(video_path)
    fps = capture.get(cv2.CAP_PROP_FPS) or 0
    frame_count = int(capture.get(cv2.CAP_PROP_FRAME_COUNT) or 0)
    width = int(capture.get(cv2.CAP_PROP_FRAME_WIDTH) or 0)
    height = int(capture.get(cv2.CAP_PROP_FRAME_HEIGHT) or 0)
    capture.release()
    aspect_ratio = round(width / height, 6) if height else 0
    return {
        "file_size_mb": round(os.path.getsize(video_path) / (1024 * 1024), 3),
        "fps": round(fps, 3),
        "frame_count": frame_count,
        "duration_seconds": round(frame_count / fps, 3) if fps else 0,
        "resolution": f"{width}x{height}",
        "aspect_ratio": aspect_ratio,
    }


def process_video(source_path, watermark, output_watermarked_path, output_removed_path):
    watermarked_video_only_path = f"{output_watermarked_path}.video_only.mp4"
    removed_video_only_path = f"{output_removed_path}.video_only.mp4"
    source_capture = cv2.VideoCapture(source_path)
    if not source_capture.isOpened():
        raise RuntimeError(f"Could not open source video: {source_path}")
    fps = source_capture.get(cv2.CAP_PROP_FPS) or 25
    watermarked_writer = cv2.VideoWriter(
        watermarked_video_only_path,
        cv2.VideoWriter_fourcc(*"mp4v"),
        fps,
        TARGET_SIZE,
    )
    if not watermarked_writer.isOpened():
        source_capture.release()
        raise RuntimeError(f"Could not create: {output_watermarked_path}")
    removed_writer = cv2.VideoWriter(
        removed_video_only_path,
        cv2.VideoWriter_fourcc(*"mp4v"),
        fps,
        TARGET_SIZE,
    )
    if not removed_writer.isOpened():
        source_capture.release()
        watermarked_writer.release()
        raise RuntimeError(f"Could not create: {output_removed_path}")

    original_frames = {}
    frame_count = 0
    psnr_values = []
    ssim_values = []
    nc_values = []
    while True:
        read_success, source_frame = source_capture.read()
        if not read_success:
            break
        original_frame = cv2.resize(source_frame, TARGET_SIZE)
        watermarked_frame, _, _, _, _ = embed_watermark_frame(
            original_frame,
            watermark,
            alpha=ALPHA,
            wavelet=WAVELET,
            svd_rank=SVD_RANK,
        )
        watermarked_writer.write(watermarked_frame)
        restored_frame = remove_watermark_frame(
            watermarked_frame,
            watermark,
            alpha=ALPHA,
            wavelet=WAVELET,
            svd_rank=SVD_RANK,
        )
        removed_writer.write(restored_frame)
        original_y = cv2.cvtColor(original_frame, cv2.COLOR_BGR2YCrCb)[:, :, 0]
        watermarked_y = cv2.cvtColor(watermarked_frame, cv2.COLOR_BGR2YCrCb)[:, :, 0]
        if frame_count % METRIC_STRIDE == 0:
            psnr_values.append(calculate_psnr(original_y, watermarked_y))
            ssim_values.append(calculate_ssim(original_y, watermarked_y))
            recovered_watermark = extract_watermark(original_frame, watermarked_frame, watermark, ALPHA)
            watermark_for_comparison = cv2.resize(watermark, (recovered_watermark.shape[1], recovered_watermark.shape[0]))
            nc_values.append(normalized_correlation(watermark_for_comparison, recovered_watermark))
            original_frames[frame_count] = original_frame
        frame_count += 1

    source_capture.release()
    watermarked_writer.release()
    removed_writer.release()
    mux_original_audio(watermarked_video_only_path, source_path, output_watermarked_path)
    os.remove(watermarked_video_only_path)
    mux_original_audio(removed_video_only_path, source_path, output_removed_path)
    os.remove(removed_video_only_path)
    restored_psnr_values = []
    restored_ssim_values = []
    restored_capture = cv2.VideoCapture(output_removed_path)
    decoded_frame_index = 0
    while True:
        read_success, restored_frame = restored_capture.read()
        if not read_success:
            break
        if decoded_frame_index in original_frames:
            original_y = cv2.cvtColor(original_frames[decoded_frame_index], cv2.COLOR_BGR2YCrCb)[:, :, 0]
            restored_y = cv2.cvtColor(restored_frame, cv2.COLOR_BGR2YCrCb)[:, :, 0]
            restored_psnr_values.append(calculate_psnr(original_y, restored_y))
            restored_ssim_values.append(calculate_ssim(original_y, restored_y))
        decoded_frame_index += 1
    restored_capture.release()
    return {
        "frames_processed": frame_count,
        "watermarked_psnr_db": round(float(np.mean(psnr_values)), 4) if psnr_values else 0.0,
        "watermarked_ssim": round(float(np.mean(ssim_values)), 6) if ssim_values else 0.0,
        "watermark_nc": round(float(np.mean(nc_values)), 6) if nc_values else 0.0,
        "restored_psnr_db": round(float(np.mean(restored_psnr_values)), 4) if restored_psnr_values else 0.0,
        "restored_ssim": round(float(np.mean(restored_ssim_values)), 6) if restored_ssim_values else 0.0,
    }


def main():
    project_root = os.path.dirname(__file__)
    sample_dir = os.path.join(project_root, "sample")
    input_dir = os.path.join(project_root, "media", "input")
    watermarked_dir = os.path.join(project_root, "media", "output_with_audio", "watermarked")
    removed_dir = os.path.join(project_root, "media", "removed_watermark_with_audio")
    report_dir = os.path.join(project_root, "media", "reports")
    for directory in (input_dir, watermarked_dir, removed_dir, report_dir):
        os.makedirs(directory, exist_ok=True)

    watermark_path = os.path.join(input_dir, "watermark.png")
    sample_watermark_path = os.path.join(sample_dir, "watermark.png")
    if not os.path.exists(watermark_path):
        shutil.copy2(sample_watermark_path, watermark_path)
    watermark = cv2.imread(watermark_path, cv2.IMREAD_GRAYSCALE)
    if watermark is None:
        raise SystemExit(f"Could not read watermark: {watermark_path}")

    report_rows = []
    for sample_path in sorted(os.listdir(sample_dir)):
        if not sample_path.lower().endswith((".mp4", ".avi", ".mov", ".mkv")):
            continue
        source_path = os.path.join(sample_dir, sample_path)
        input_path = os.path.join(input_dir, sample_path)
        shutil.copy2(source_path, input_path)
        sample_name = os.path.splitext(sample_path)[0]
        watermarked_path = os.path.join(watermarked_dir, f"{sample_name}_watermarked.mp4")
        removed_path = os.path.join(removed_dir, f"{sample_name}_watermark_removed.mp4")
        print(f"Processing {sample_path}...")
        metrics = process_video(source_path, watermark, watermarked_path, removed_path)
        row = {"sample": sample_path, **video_properties(source_path), **metrics}
        row["watermarked_file_size_mb"] = video_properties(watermarked_path)["file_size_mb"]
        row["restored_file_size_mb"] = video_properties(removed_path)["file_size_mb"]
        row["final_aspect_ratio"] = video_properties(watermarked_path)["aspect_ratio"]
        report_rows.append(row)

    report_path = os.path.join(report_dir, "sample_comparison_report_with_audio.csv")
    with open(report_path, "w", newline="", encoding="utf-8") as report_file:
        writer = csv.DictWriter(report_file, fieldnames=report_rows[0].keys())
        writer.writeheader()
        writer.writerows(report_rows)
    print(f"Processed {len(report_rows)} samples")
    print("Comparison report saved to", report_path)


if __name__ == "__main__":
    main()