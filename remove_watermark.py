import os

import cv2
import numpy as np
import pywt

from run_video_watermark import randomized_svd


def remove_watermark_frame(
    color_frame,
    watermark_gray,
    alpha=0.05,
    wavelet="haar",
    svd_rank=128,
    level=1,
    subband="LL",
):
    """Remove a watermark embedded by run_video_watermark.py."""
    if subband not in ("LL", "LH", "HL", "HH"):
        raise ValueError("subband must be one of: LL, LH, HL, HH")
    if len(color_frame.shape) == 2:
        color_frame = cv2.cvtColor(color_frame, cv2.COLOR_GRAY2BGR)
    if len(watermark_gray.shape) == 3:
        watermark_gray = cv2.cvtColor(watermark_gray, cv2.COLOR_BGR2GRAY)

    ycrcb = cv2.cvtColor(color_frame, cv2.COLOR_BGR2YCrCb)
    y_channel, cr, cb = cv2.split(ycrcb)
    coefficients = pywt.wavedec2(y_channel.astype(np.float64), wavelet, level=level)
    if subband == "LL":
        sub = coefficients[0]
    else:
        sub = coefficients[1][{"LH": 0, "HL": 1, "HH": 2}[subband]]

    watermark_resized = cv2.resize(
        watermark_gray,
        (sub.shape[1], sub.shape[0]),
        interpolation=cv2.INTER_LINEAR,
    )

    rank = min(svd_rank, sub.shape[0], sub.shape[1], watermark_resized.shape[0], watermark_resized.shape[1])
    U_sub, singular_values, Vt_sub = randomized_svd(sub, rank=rank)
    _, watermark_singular_values, _ = randomized_svd(
        watermark_resized.astype(np.float64),
        rank=rank,
    )
    restored_singular_values = singular_values - alpha * watermark_singular_values

    restored_subband = U_sub @ np.diag(restored_singular_values) @ Vt_sub
    if subband == "LL":
        coefficients[0] = restored_subband
    else:
        details = list(coefficients[1])
        details[{"LH": 0, "HL": 1, "HH": 2}[subband]] = restored_subband
        coefficients[1] = tuple(details)

    restored_y = pywt.waverec2(coefficients, wavelet)
    restored_y = restored_y[:y_channel.shape[0], :y_channel.shape[1]]
    restored_y = np.clip(restored_y, 0, 255).astype(np.uint8)
    restored_ycrcb = cv2.merge((restored_y, cr, cb))
    return cv2.cvtColor(restored_ycrcb, cv2.COLOR_YCrCb2BGR)


def main():
    project_root = os.path.dirname(__file__)
    media_dir = os.path.join(project_root, "media")
    input_dir = os.path.join(media_dir, "input")
    watermarked_dir = os.path.join(media_dir, "output")
    removed_dir = os.path.join(media_dir, "removed_watermark")
    os.makedirs(removed_dir, exist_ok=True)

    video_path = os.path.join(watermarked_dir, "watermarked_video.mp4")
    watermark_path = os.path.join(input_dir, "watermark.png")
    output_video_path = os.path.join(removed_dir, "watermark_removed_video.mp4")

    watermark = cv2.imread(watermark_path, cv2.IMREAD_GRAYSCALE)
    if watermark is None:
        raise SystemExit(f"Could not read watermark: {watermark_path}")

    cap = cv2.VideoCapture(video_path)
    if not cap.isOpened():
        raise SystemExit(f"Could not open watermarked video: {video_path}")

    fps = cap.get(cv2.CAP_PROP_FPS) or 25
    frame_width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH) or 640)
    frame_height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT) or 480)
    writer = cv2.VideoWriter(
        output_video_path,
        cv2.VideoWriter_fourcc(*"mp4v"),
        fps,
        (frame_width, frame_height),
    )
    if not writer.isOpened():
        cap.release()
        raise SystemExit(f"Could not create output video: {output_video_path}")

    frame_count = 0
    while True:
        ret, frame = cap.read()
        if not ret:
            break
        restored_frame = remove_watermark_frame(frame, watermark)
        writer.write(restored_frame)
        frame_count += 1

    cap.release()
    writer.release()
    print("Done. Processed frames:", frame_count)
    print("Watermark-removed video saved to", output_video_path)


if __name__ == "__main__":
    main()