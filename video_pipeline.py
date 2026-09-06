import argparse
import csv
import os
import shutil
import subprocess
import tempfile

import cv2
import numpy as np
import pywt

from metrics import calculate_nc, calculate_psnr, calculate_ssim
from optimization_sweep import extract_watermark
from run_video_watermark import embed_watermark_frame, randomized_svd


DEFAULT_CONFIG = {
    "wavelet": "db2",
    "level": 2,
    "subband": "LL",
    "alpha": 0.10,
    "svd_rank": 128,
}
DEFAULT_SIZE = (640, 480)


def resize_video_frame(frame, target_size, mode="stretch"):
    if mode == "stretch":
        return cv2.resize(frame, target_size, interpolation=cv2.INTER_AREA)
    if mode != "fit":
        raise ValueError("resize mode must be 'stretch' or 'fit'")
    target_width, target_height = target_size
    source_height, source_width = frame.shape[:2]
    scale = min(target_width / source_width, target_height / source_height)
    resized_width = max(1, round(source_width * scale))
    resized_height = max(1, round(source_height * scale))
    resized = cv2.resize(frame, (resized_width, resized_height), interpolation=cv2.INTER_AREA)
    fitted = np.zeros((target_height, target_width, 3), dtype=np.uint8)
    left = (target_width - resized_width) // 2
    top = (target_height - resized_height) // 2
    fitted[top:top + resized_height, left:left + resized_width] = resized
    return fitted


def metric_summary(values):
    if not values:
        return {"mean": 0.0, "min": 0.0, "max": 0.0, "std": 0.0}
    array = np.asarray(values, dtype=np.float64)
    finite_mask = np.isfinite(array)
    if not np.any(finite_mask):
        val = float(array[0])
        return {"mean": val, "min": val, "max": val, "std": 0.0}
    mean_val = float(np.mean(array[finite_mask])) if not np.all(finite_mask) else float(np.mean(array))
    min_val = float(np.min(array))
    max_val = float(np.max(array))
    std_val = float(np.std(array[finite_mask]))
    return {
        "mean": round(mean_val, 6) if np.isfinite(mean_val) else mean_val,
        "min": round(min_val, 6) if np.isfinite(min_val) else min_val,
        "max": round(max_val, 6) if np.isfinite(max_val) else max_val,
        "std": round(std_val, 6),
    }


def video_properties(video_path):
    capture = cv2.VideoCapture(video_path)
    if not capture.isOpened():
        raise RuntimeError(f"Could not open video: {video_path}")
    fps = capture.get(cv2.CAP_PROP_FPS) or 25.0
    frame_count = int(capture.get(cv2.CAP_PROP_FRAME_COUNT) or 0)
    width = int(capture.get(cv2.CAP_PROP_FRAME_WIDTH) or 0)
    height = int(capture.get(cv2.CAP_PROP_FRAME_HEIGHT) or 0)
    capture.release()
    return {
        "fps": float(fps),
        "frame_count": frame_count,
        "width": width,
        "height": height,
        "duration_seconds": frame_count / fps if fps else 0.0,
    }


def remove_watermark_frame(color_frame, watermark_gray, configuration):
    ycrcb = cv2.cvtColor(color_frame, cv2.COLOR_BGR2YCrCb)
    y_channel, cr, cb = cv2.split(ycrcb)
    coefficients = pywt.wavedec2(y_channel.astype(np.float64), configuration["wavelet"], level=configuration["level"])
    if configuration["subband"] == "LL":
        subband = coefficients[0]
    else:
        subband = coefficients[1][{"LH": 0, "HL": 1, "HH": 2}[configuration["subband"]]]
    watermark_resized = cv2.resize(watermark_gray, (subband.shape[1], subband.shape[0]), interpolation=cv2.INTER_LINEAR)
    rank = min(configuration["svd_rank"], subband.shape[0], subband.shape[1], watermark_resized.shape[0], watermark_resized.shape[1])
    _, singular_values, _ = randomized_svd(subband, rank=rank)
    _, watermark_singular_values, _ = randomized_svd(watermark_resized.astype(np.float64), rank=rank)
    subband_left, _, subband_right = np.linalg.svd(subband, full_matrices=False)
    restored_values = singular_values[:rank] - configuration["alpha"] * watermark_singular_values[:rank]
    restored_subband = subband_left[:, :rank] @ np.diag(restored_values) @ subband_right[:rank, :]
    if configuration["subband"] == "LL":
        coefficients[0] = restored_subband
    else:
        details = list(coefficients[1])
        details[{"LH": 0, "HL": 1, "HH": 2}[configuration["subband"]]] = restored_subband
        coefficients[1] = tuple(details)
    restored_y = pywt.waverec2(coefficients, configuration["wavelet"])
    restored_y = restored_y[:y_channel.shape[0], :y_channel.shape[1]]
    restored_y = np.clip(restored_y, 0, 255).astype(np.uint8)
    return cv2.cvtColor(cv2.merge((restored_y, cr, cb)), cv2.COLOR_YCrCb2BGR)


def mux_audio(video_only_path, source_path, output_path):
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
            output_path,
        ],
        check=True,
    )
    return True


def process_video(source_path, watermark, output_watermarked_path, output_restored_path, configuration=None, target_size=DEFAULT_SIZE, metric_stride=10, preview_dir=None, resize_mode="stretch"):
    configuration = {**DEFAULT_CONFIG, **(configuration or {})}
    os.makedirs(os.path.dirname(os.path.abspath(output_watermarked_path)), exist_ok=True)
    os.makedirs(os.path.dirname(os.path.abspath(output_restored_path)), exist_ok=True)
    source_capture = cv2.VideoCapture(source_path)
    if not source_capture.isOpened():
        raise RuntimeError(f"Could not open video: {source_path}")
    fps = source_capture.get(cv2.CAP_PROP_FPS) or 25.0
    source_frame_count = int(source_capture.get(cv2.CAP_PROP_FRAME_COUNT) or 0)
    source_width = int(source_capture.get(cv2.CAP_PROP_FRAME_WIDTH) or 0)
    source_height = int(source_capture.get(cv2.CAP_PROP_FRAME_HEIGHT) or 0)
    width, height = target_size
    fourcc = cv2.VideoWriter_fourcc(*"mp4v")
    watermarked_video_only = f"{output_watermarked_path}.video_only.mp4"
    restored_video_only = f"{output_restored_path}.video_only.mp4"
    watermarked_writer = cv2.VideoWriter(watermarked_video_only, fourcc, fps, target_size)
    restored_writer = cv2.VideoWriter(restored_video_only, fourcc, fps, target_size)
    if not watermarked_writer.isOpened() or not restored_writer.isOpened():
        source_capture.release()
        watermarked_writer.release()
        restored_writer.release()
        raise RuntimeError("Could not create video writers")
    if preview_dir:
        os.makedirs(preview_dir, exist_ok=True)
    psnr_values = []
    ssim_values = []
    nc_values = []
    restored_psnr_values = []
    restored_ssim_values = []
    frame_count = 0
    while True:
        read_success, source_frame = source_capture.read()
        if not read_success:
            break
        original_frame = resize_video_frame(source_frame, target_size, resize_mode)
        watermarked_frame, *_ = embed_watermark_frame(
            original_frame,
            watermark,
            alpha=configuration["alpha"],
            wavelet=configuration["wavelet"],
            svd_rank=configuration["svd_rank"],
            level=configuration["level"],
            subband=configuration["subband"],
        )
        restored_frame = remove_watermark_frame(watermarked_frame, watermark, configuration)
        watermarked_writer.write(watermarked_frame)
        restored_writer.write(restored_frame)
        if frame_count % metric_stride == 0:
            original_y = cv2.cvtColor(original_frame, cv2.COLOR_BGR2YCrCb)[:, :, 0]
            watermarked_y = cv2.cvtColor(watermarked_frame, cv2.COLOR_BGR2YCrCb)[:, :, 0]
            restored_y = cv2.cvtColor(restored_frame, cv2.COLOR_BGR2YCrCb)[:, :, 0]
            extracted = extract_watermark(original_frame, watermarked_frame, watermark, configuration["alpha"], configuration["wavelet"], configuration["level"], configuration["subband"])
            watermark_for_comparison = cv2.resize(watermark, (extracted.shape[1], extracted.shape[0]))
            psnr_values.append(calculate_psnr(original_y, watermarked_y))
            ssim_values.append(calculate_ssim(original_y, watermarked_y))
            nc_values.append(calculate_nc(watermark_for_comparison, extracted))
            restored_psnr_values.append(calculate_psnr(original_y, restored_y))
            restored_ssim_values.append(calculate_ssim(original_y, restored_y))
            if preview_dir and frame_count in (0, 1, 5):
                cv2.imwrite(os.path.join(preview_dir, f"original_frame_{frame_count + 1}.png"), original_frame)
                cv2.imwrite(os.path.join(preview_dir, f"watermarked_frame_{frame_count + 1}.png"), watermarked_frame)
                cv2.imwrite(os.path.join(preview_dir, f"extracted_watermark_{frame_count + 1}.png"), extracted)
        frame_count += 1
    source_capture.release()
    watermarked_writer.release()
    restored_writer.release()
    audio_preserved = mux_audio(watermarked_video_only, source_path, output_watermarked_path)
    mux_audio(restored_video_only, source_path, output_restored_path)
    os.remove(watermarked_video_only)
    os.remove(restored_video_only)
    return {
        **configuration,
        "frames_processed": frame_count,
        "source_frames": source_frame_count,
        "source_resolution": f"{source_width}x{source_height}",
        "source_duration_seconds": round(source_frame_count / fps, 6) if fps else 0.0,
        "frame_count_match": frame_count == source_frame_count,
        "target_resolution": f"{width}x{height}",
        "output_duration_seconds": round(frame_count / fps, 6) if fps else 0.0,
        "fps": round(float(fps), 4),
        "metric_stride": metric_stride,
        "resize_mode": resize_mode,
        "metric_frames": len(psnr_values),
        "watermarked_psnr_db": metric_summary(psnr_values)["mean"],
        "watermarked_psnr_min_db": metric_summary(psnr_values)["min"],
        "watermarked_psnr_max_db": metric_summary(psnr_values)["max"],
        "watermarked_psnr_std_db": metric_summary(psnr_values)["std"],
        "watermarked_ssim": metric_summary(ssim_values)["mean"],
        "watermarked_ssim_min": metric_summary(ssim_values)["min"],
        "watermarked_ssim_max": metric_summary(ssim_values)["max"],
        "watermarked_ssim_std": metric_summary(ssim_values)["std"],
        "watermark_nc": metric_summary(nc_values)["mean"],
        "watermark_nc_min": metric_summary(nc_values)["min"],
        "watermark_nc_max": metric_summary(nc_values)["max"],
        "watermark_nc_std": metric_summary(nc_values)["std"],
        "restored_psnr_db": metric_summary(restored_psnr_values)["mean"],
        "restored_psnr_min_db": metric_summary(restored_psnr_values)["min"],
        "restored_psnr_max_db": metric_summary(restored_psnr_values)["max"],
        "restored_psnr_std_db": metric_summary(restored_psnr_values)["std"],
        "restored_ssim": metric_summary(restored_ssim_values)["mean"],
        "restored_ssim_min": metric_summary(restored_ssim_values)["min"],
        "restored_ssim_max": metric_summary(restored_ssim_values)["max"],
        "restored_ssim_std": metric_summary(restored_ssim_values)["std"],
        "audio_preserved": audio_preserved,
    }


def main():
    parser = argparse.ArgumentParser(description="Configurable DWT-SVD video watermarking pipeline.")
    parser.add_argument("--video", required=True)
    parser.add_argument("--watermark", required=True)
    parser.add_argument("--output-watermarked", required=True)
    parser.add_argument("--output-restored", required=True)
    parser.add_argument("--width", type=int, default=DEFAULT_SIZE[0])
    parser.add_argument("--height", type=int, default=DEFAULT_SIZE[1])
    parser.add_argument("--wavelet", default=DEFAULT_CONFIG["wavelet"])
    parser.add_argument("--level", type=int, default=DEFAULT_CONFIG["level"])
    parser.add_argument("--subband", choices=("LL", "LH", "HL", "HH"), default=DEFAULT_CONFIG["subband"])
    parser.add_argument("--alpha", type=float, default=DEFAULT_CONFIG["alpha"])
    parser.add_argument("--svd-rank", type=int, default=DEFAULT_CONFIG["svd_rank"])
    parser.add_argument("--metric-stride", type=int, default=10)
    parser.add_argument("--resize-mode", choices=("stretch", "fit"), default="stretch")
    parser.add_argument("--preview-dir")
    parser.add_argument("--report", required=True)
    args = parser.parse_args()
    watermark = cv2.imread(args.watermark, cv2.IMREAD_GRAYSCALE)
    if watermark is None:
        raise SystemExit(f"Could not read watermark: {args.watermark}")
    metrics = process_video(
        args.video,
        watermark,
        args.output_watermarked,
        args.output_restored,
        configuration={"wavelet": args.wavelet, "level": args.level, "subband": args.subband, "alpha": args.alpha, "svd_rank": args.svd_rank},
        target_size=(args.width, args.height),
        metric_stride=args.metric_stride,
        preview_dir=args.preview_dir,
        resize_mode=args.resize_mode,
    )
    os.makedirs(os.path.dirname(os.path.abspath(args.report)), exist_ok=True)
    with open(args.report, "w", newline="", encoding="utf-8") as report_file:
        writer = csv.DictWriter(report_file, fieldnames=metrics.keys())
        writer.writeheader()
        writer.writerow(metrics)
    print(f"Processed {metrics['frames_processed']} frames")
    print(f"Report: {args.report}")


if __name__ == "__main__":
    main()
