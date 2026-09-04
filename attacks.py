import cv2
import numpy as np


def gaussian_noise(image, sigma=10, seed=0):
    generator = np.random.default_rng(seed)
    noise = generator.normal(0, sigma, image.shape)
    return np.clip(image.astype(np.float32) + noise, 0, 255).astype(np.uint8)


def salt_and_pepper_noise(image, amount=0.01, seed=0):
    generator = np.random.default_rng(seed)
    attacked = image.copy()
    count = int(amount * image.shape[0] * image.shape[1])
    rows = generator.integers(0, image.shape[0], count)
    columns = generator.integers(0, image.shape[1], count)
    half = count // 2
    attacked[rows[:half], columns[:half]] = 0
    attacked[rows[half:], columns[half:]] = 255
    return attacked


def jpeg_compression(image, quality=30):
    success, encoded = cv2.imencode(".jpg", image, [cv2.IMWRITE_JPEG_QUALITY, quality])
    if not success:
        raise RuntimeError("Could not encode image as JPEG")
    decoded = cv2.imdecode(encoded, cv2.IMREAD_COLOR)
    if decoded is None:
        raise RuntimeError("Could not decode JPEG attack output")
    return decoded


def cropping(image, crop_fraction=0.2):
    height, width = image.shape[:2]
    margin_y = int(height * crop_fraction / 2)
    margin_x = int(width * crop_fraction / 2)
    cropped = image[margin_y:height - margin_y, margin_x:width - margin_x]
    return cv2.resize(cropped, (width, height), interpolation=cv2.INTER_LINEAR)


def brightness_contrast_mod(image, brightness=10, contrast=1.1):
    return cv2.convertScaleAbs(image, alpha=contrast, beta=brightness)


def scaling_resizing(image, scale=0.75):
    height, width = image.shape[:2]
    resized = cv2.resize(image, (int(width * scale), int(height * scale)), interpolation=cv2.INTER_AREA)
    return cv2.resize(resized, (width, height), interpolation=cv2.INTER_LINEAR)