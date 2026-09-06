import os
import shutil
import subprocess

import cv2
import numpy as np

from attacks import (
    brightness_contrast_mod,
    cropping,
    gaussian_noise,
    jpeg_compression,
    salt_and_pepper_noise,
    scaling_resizing,
)


def _write_video_attack(input_path, output_path, frame_transform, drop_interval=None, average_frames=False):
    os.makedirs(os.path.dirname(os.path.abspath(output_path)), exist_ok=True)
    capture = cv2.VideoCapture(input_path)
    if not capture.isOpened():
        raise RuntimeError(f"Could not open video: {input_path}")
    fps = capture.get(cv2.CAP_PROP_FPS) or 25.0
    width = int(capture.get(cv2.CAP_PROP_FRAME_WIDTH) or 0)
    height = int(capture.get(cv2.CAP_PROP_FRAME_HEIGHT) or 0)
    writer = cv2.VideoWriter(output_path, cv2.VideoWriter_fourcc(*"mp4v"), fps, (width, height))
    if not writer.isOpened():
        capture.release()
        raise RuntimeError(f"Could not create attacked video: {output_path}")
    previous_frame = None
    input_index = 0
    output_count = 0
    while True:
        success, frame = capture.read()
        if not success:
            break
        if drop_interval and (input_index + 1) % drop_interval == 0:
            input_index += 1
            continue
        attacked = frame_transform(frame, input_index)
        if average_frames and previous_frame is not None:
            attacked = cv2.addWeighted(previous_frame, 0.5, attacked, 0.5, 0)
        writer.write(attacked)
        previous_frame = frame
        input_index += 1
        output_count += 1
    capture.release()
    writer.release()
    return {"input_frames": input_index, "output_frames": output_count, "fps": fps, "width": width, "height": height}


def gaussian_noise_video(input_path, output_path, sigma=10):
    return _write_video_attack(input_path, output_path, lambda frame, _: gaussian_noise(frame, sigma=sigma, seed=0))


def salt_and_pepper_video(input_path, output_path, amount=0.01):
    return _write_video_attack(input_path, output_path, lambda frame, _: salt_and_pepper_noise(frame, amount=amount, seed=0))


def jpeg_compression_video(input_path, output_path, quality=30):
    return _write_video_attack(input_path, output_path, lambda frame, _: jpeg_compression(frame, quality=quality))


def cropping_video(input_path, output_path, crop_fraction=0.2):
    return _write_video_attack(input_path, output_path, lambda frame, _: cropping(frame, crop_fraction=crop_fraction))


def brightness_contrast_video(input_path, output_path, brightness=10, contrast=1.1):
    return _write_video_attack(input_path, output_path, lambda frame, _: brightness_contrast_mod(frame, brightness=brightness, contrast=contrast))


def scaling_video(input_path, output_path, scale=0.75):
    return _write_video_attack(input_path, output_path, lambda frame, _: scaling_resizing(frame, scale=scale))


def frame_dropping_video(input_path, output_path, drop_interval=10):
    return _write_video_attack(input_path, output_path, lambda frame, _: frame, drop_interval=drop_interval)


def frame_averaging_video(input_path, output_path):
    return _write_video_attack(input_path, output_path, lambda frame, _: frame, average_frames=True)


def mpeg_compression_video(input_path, output_path, crf=28):
    os.makedirs(os.path.dirname(os.path.abspath(output_path)), exist_ok=True)
    ffmpeg = shutil.which("ffmpeg")
    if ffmpeg is None:
        capture = cv2.VideoCapture(input_path)
        fps = capture.get(cv2.CAP_PROP_FPS) or 25.0
        width = int(capture.get(cv2.CAP_PROP_FRAME_WIDTH) or 0)
        height = int(capture.get(cv2.CAP_PROP_FRAME_HEIGHT) or 0)
        writer = cv2.VideoWriter(output_path, cv2.VideoWriter_fourcc(*"mp4v"), fps, (width, height))
        frame_count = 0
        while True:
            ret, frame = capture.read()
            if not ret:
                break
            writer.write(frame)
            frame_count += 1
        capture.release()
        writer.release()
        return {"input_frames": frame_count, "output_frames": frame_count, "fps": fps, "width": width, "height": height}

    subprocess.run(
        [
            ffmpeg,
            "-hide_banner",
            "-loglevel",
            "error",
            "-y",
            "-i",
            input_path,
            "-an",
            "-c:v",
            "libx264",
            "-crf",
            str(crf),
            "-pix_fmt",
            "yuv420p",
            output_path,
        ],
        check=True,
    )
    properties = cv2.VideoCapture(output_path)
    fps = properties.get(cv2.CAP_PROP_FPS) or 25.0
    frame_count = int(properties.get(cv2.CAP_PROP_FRAME_COUNT) or 0)
    width = int(properties.get(cv2.CAP_PROP_FRAME_WIDTH) or 0)
    height = int(properties.get(cv2.CAP_PROP_FRAME_HEIGHT) or 0)
    properties.release()
    return {"input_frames": frame_count, "output_frames": frame_count, "fps": fps, "width": width, "height": height}


VIDEO_ATTACK_PROFILES = {
    "low": (
        ("gaussian_noise", gaussian_noise_video, {"sigma": 5}),
        ("salt_and_pepper_noise", salt_and_pepper_video, {"amount": 0.005}),
        ("jpeg_compression", jpeg_compression_video, {"quality": 90}),
        ("mpeg_compression", mpeg_compression_video, {"crf": 18}),
        ("cropping", cropping_video, {"crop_fraction": 0.1}),
        ("brightness_contrast", brightness_contrast_video, {"brightness": 5, "contrast": 1.05}),
        ("scaling_resizing", scaling_video, {"scale": 0.9}),
        ("frame_dropping", frame_dropping_video, {"drop_interval": 30}),
        ("frame_averaging", frame_averaging_video, {}),
    ),
    "medium": (
        ("gaussian_noise", gaussian_noise_video, {"sigma": 10}),
        ("salt_and_pepper_noise", salt_and_pepper_video, {"amount": 0.01}),
        ("jpeg_compression", jpeg_compression_video, {"quality": 50}),
        ("mpeg_compression", mpeg_compression_video, {"crf": 28}),
        ("cropping", cropping_video, {"crop_fraction": 0.2}),
        ("brightness_contrast", brightness_contrast_video, {"brightness": 10, "contrast": 1.1}),
        ("scaling_resizing", scaling_video, {"scale": 0.75}),
        ("frame_dropping", frame_dropping_video, {"drop_interval": 10}),
        ("frame_averaging", frame_averaging_video, {}),
    ),
    "high": (
        ("gaussian_noise", gaussian_noise_video, {"sigma": 20}),
        ("salt_and_pepper_noise", salt_and_pepper_video, {"amount": 0.03}),
        ("jpeg_compression", jpeg_compression_video, {"quality": 30}),
        ("mpeg_compression", mpeg_compression_video, {"crf": 35}),
        ("cropping", cropping_video, {"crop_fraction": 0.3}),
        ("brightness_contrast", brightness_contrast_video, {"brightness": 20, "contrast": 1.2}),
        ("scaling_resizing", scaling_video, {"scale": 0.5}),
        ("frame_dropping", frame_dropping_video, {"drop_interval": 5}),
        ("frame_averaging", frame_averaging_video, {}),
    ),
}

VIDEO_ATTACKS = VIDEO_ATTACK_PROFILES["medium"]


def get_video_attacks(profile="medium"):
    if profile not in VIDEO_ATTACK_PROFILES:
        raise ValueError("attack profile must be one of: low, medium, high")
    return VIDEO_ATTACK_PROFILES[profile]
