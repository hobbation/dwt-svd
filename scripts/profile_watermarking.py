"""Profile frame embedding and extraction with reproducible raw measurements."""

import argparse
import csv
import sys
import os
import statistics
import time
import tracemalloc

import cv2

sys.path.insert(0, str(__file__).rsplit("\\", 2)[0])

from optimization_sweep import extract_watermark
from run_video_watermark import embed_watermark_frame


def profile_case(image, watermark, width, height, repetitions, configuration):
    frame = cv2.resize(image, (width, height), interpolation=cv2.INTER_AREA)
    embed_times = []
    extract_times = []
    peak_bytes = 0
    for _ in range(repetitions):
        tracemalloc.start()
        start = time.perf_counter()
        watermarked, *_ = embed_watermark_frame(frame, watermark, **configuration)
        embed_times.append((time.perf_counter() - start) * 1000)
        _, current_peak = tracemalloc.get_traced_memory()
        peak_bytes = max(peak_bytes, current_peak)
        tracemalloc.stop()

        tracemalloc.start()
        start = time.perf_counter()
        extract_watermark(
            frame,
            watermarked,
            watermark,
            configuration["alpha"],
            configuration["wavelet"],
            configuration["level"],
            configuration["subband"],
        )
        extract_times.append((time.perf_counter() - start) * 1000)
        _, current_peak = tracemalloc.get_traced_memory()
        peak_bytes = max(peak_bytes, current_peak)
        tracemalloc.stop()

    embed_mean = statistics.mean(embed_times)
    extract_mean = statistics.mean(extract_times)
    return {
        "width": width,
        "height": height,
        "repetitions": repetitions,
        "wavelet": configuration["wavelet"],
        "level": configuration["level"],
        "subband": configuration["subband"],
        "alpha": configuration["alpha"],
        "embed_ms_mean": f"{embed_mean:.6f}",
        "embed_ms_std": f"{statistics.stdev(embed_times):.6f}",
        "embed_fps": f"{1000 / embed_mean:.6f}",
        "extract_ms_mean": f"{extract_mean:.6f}",
        "extract_ms_std": f"{statistics.stdev(extract_times):.6f}",
        "extract_fps": f"{1000 / extract_mean:.6f}",
        "peak_tracemalloc_mb": f"{peak_bytes / (1024 * 1024):.6f}",
    }


def main():
    parser = argparse.ArgumentParser(description="Profile DWT-SVD frame operations.")
    parser.add_argument("--image", default="sample/sample.jpg")
    parser.add_argument("--watermark", default="sample/watermark.png")
    parser.add_argument("--output", default="report_check/profiling/frame_profile.csv")
    parser.add_argument("--repetitions", type=int, default=20)
    args = parser.parse_args()

    image = cv2.imread(args.image)
    watermark = cv2.imread(args.watermark, cv2.IMREAD_GRAYSCALE)
    if image is None or watermark is None:
        raise SystemExit("Could not read profiling image or watermark.")

    configuration = {
        "alpha": 0.10,
        "wavelet": "db2",
        "level": 2,
        "subband": "LL",
        "svd_rank": 128,
    }
    rows = [
        profile_case(image, watermark, 640, 480, args.repetitions, configuration),
        profile_case(image, watermark, 1280, 720, args.repetitions, configuration),
    ]
    os.makedirs(os.path.dirname(args.output), exist_ok=True)
    with open(args.output, "w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=rows[0].keys())
        writer.writeheader()
        writer.writerows(rows)
    print(f"Wrote {len(rows)} profiling rows to {args.output}")


if __name__ == "__main__":
    main()
