import math

import cv2
import numpy as np


def _validate_pair(first_image, second_image):
    if first_image.shape != second_image.shape:
        raise ValueError(
            f"Images must have the same shape, got {first_image.shape} and {second_image.shape}"
        )
    if first_image.size == 0:
        raise ValueError("Images must not be empty")


def calculate_psnr(first_image, second_image):
    _validate_pair(first_image, second_image)
    difference = first_image.astype(np.float64) - second_image.astype(np.float64)
    mse_value = float(np.mean(difference * difference))
    if mse_value == 0:
        return float("inf")
    return float(10 * math.log10((255.0 * 255.0) / mse_value))


def calculate_ssim(first_image, second_image):
    _validate_pair(first_image, second_image)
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


def calculate_nc(first_image, second_image):
    _validate_pair(first_image, second_image)
    first_values = first_image.flatten().astype(np.float64)
    second_values = second_image.flatten().astype(np.float64)
    denominator = np.linalg.norm(first_values) * np.linalg.norm(second_values)
    if denominator == 0:
        return 0.0
    return float(np.dot(first_values, second_values) / denominator)