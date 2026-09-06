import math
import numpy as np
import pytest
from metrics import calculate_nc, calculate_psnr, calculate_ssim


class TestMetrics:
    def test_psnr_identical_images(self):
        img = np.random.randint(0, 256, (100, 100), dtype=np.uint8)
        assert calculate_psnr(img, img) == float("inf")

    def test_psnr_known_difference(self):
        img1 = np.zeros((100, 100), dtype=np.uint8)
        img2 = np.ones((100, 100), dtype=np.uint8)
        expected = 10.0 * math.log10(255.0 * 255.0 / 1.0)
        assert math.isclose(calculate_psnr(img1, img2), expected, rel_tol=1e-5)

    def test_psnr_shape_mismatch(self):
        img1 = np.zeros((100, 100), dtype=np.uint8)
        img2 = np.zeros((100, 120), dtype=np.uint8)
        with pytest.raises(ValueError, match="same shape"):
            calculate_psnr(img1, img2)

    def test_ssim_identical_images(self):
        img = np.random.randint(20, 220, (128, 128), dtype=np.uint8)
        assert math.isclose(calculate_ssim(img, img), 1.0, abs_tol=1e-3)

    def test_ssim_distorted_image(self):
        img1 = np.random.randint(0, 256, (128, 128), dtype=np.uint8)
        img2 = np.random.randint(0, 256, (128, 128), dtype=np.uint8)
        ssim_val = calculate_ssim(img1, img2)
        assert -1.0 <= ssim_val < 0.5

    def test_ssim_shape_mismatch(self):
        img1 = np.zeros((64, 64), dtype=np.uint8)
        img2 = np.zeros((64, 65), dtype=np.uint8)
        with pytest.raises(ValueError, match="same shape"):
            calculate_ssim(img1, img2)

    def test_nc_identical(self):
        a = np.random.uniform(1, 10, (50, 50))
        assert math.isclose(calculate_nc(a, a), 1.0, rel_tol=1e-5)

    def test_nc_inverted(self):
        a = np.random.uniform(1, 10, (50, 50))
        assert math.isclose(calculate_nc(a, -a), -1.0, rel_tol=1e-5)

    def test_nc_zero_norm(self):
        a = np.zeros((50, 50))
        b = np.ones((50, 50))
        assert calculate_nc(a, b) == 0.0

    def test_nc_orthogonal(self):
        a = np.array([[1.0, 0.0], [0.0, 0.0]])
        b = np.array([[0.0, 1.0], [0.0, 0.0]])
        assert calculate_nc(a, b) == 0.0

    def test_nc_shape_mismatch(self):
        a = np.ones((10, 10))
        b = np.ones((10, 12))
        with pytest.raises(ValueError, match="same shape"):
            calculate_nc(a, b)

    def test_empty_images_raise(self):
        empty = np.array([], dtype=np.uint8).reshape((0, 0))
        with pytest.raises(ValueError, match="must not be empty"):
            calculate_psnr(empty, empty)
