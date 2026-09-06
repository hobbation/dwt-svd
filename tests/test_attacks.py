import cv2
import numpy as np
import pytest
from attacks import (
    brightness_contrast_mod,
    cropping,
    gaussian_noise,
    jpeg_compression,
    salt_and_pepper_noise,
    scaling_resizing,
)
from metrics import calculate_nc, calculate_psnr
from optimization_sweep import extract_watermark
from run_video_watermark import embed_watermark_frame


@pytest.fixture(scope="module")
def base_watermarked_setup():
    rng = np.random.default_rng(100)
    host = rng.integers(30, 220, (240, 320, 3), dtype=np.uint8)
    watermark = rng.integers(0, 256, (48, 48), dtype=np.uint8)
    watermarked, *_ = embed_watermark_frame(
        host, watermark, alpha=0.10, wavelet="db2", level=2, subband="LL"
    )
    return host, watermark, watermarked


class TestAttacks:
    def test_gaussian_noise_determinism_and_severity(self):
        img = np.full((100, 100, 3), 128, dtype=np.uint8)
        noisy1 = gaussian_noise(img, sigma=10, seed=42)
        noisy2 = gaussian_noise(img, sigma=10, seed=42)
        noisy3 = gaussian_noise(img, sigma=30, seed=42)
        assert np.array_equal(noisy1, noisy2)
        assert noisy1.shape == img.shape
        assert noisy1.dtype == np.uint8
        # Higher sigma causes more distortion (lower PSNR)
        assert calculate_psnr(img, noisy3) < calculate_psnr(img, noisy1)

    def test_salt_and_pepper_determinism_and_amount(self):
        img = np.full((100, 100, 3), 128, dtype=np.uint8)
        sp1 = salt_and_pepper_noise(img, amount=0.01, seed=42)
        sp2 = salt_and_pepper_noise(img, amount=0.01, seed=42)
        sp3 = salt_and_pepper_noise(img, amount=0.05, seed=42)
        assert np.array_equal(sp1, sp2)
        assert sp1.shape == img.shape
        assert calculate_psnr(img, sp3) < calculate_psnr(img, sp1)

    def test_jpeg_compression_qualities(self):
        rng = np.random.default_rng(7)
        img = rng.integers(20, 230, (120, 160, 3), dtype=np.uint8)
        q30 = jpeg_compression(img, quality=30)
        q90 = jpeg_compression(img, quality=90)
        assert q30.shape == img.shape
        assert q90.shape == img.shape
        assert calculate_psnr(img, q30) < calculate_psnr(img, q90)

    @pytest.mark.parametrize("fraction", [0.1, 0.2, 0.3])
    def test_cropping_shape_preservation(self, fraction):
        img = np.random.randint(0, 256, (120, 160, 3), dtype=np.uint8)
        cropped = cropping(img, crop_fraction=fraction)
        assert cropped.shape == img.shape
        assert cropped.dtype == np.uint8

    def test_brightness_contrast_range(self):
        img = np.full((50, 50, 3), 100, dtype=np.uint8)
        bright = brightness_contrast_mod(img, brightness=20, contrast=1.2)
        assert bright.shape == img.shape
        assert np.all(bright >= 100)
        assert bright.dtype == np.uint8

    @pytest.mark.parametrize("scale", [0.5, 0.75, 0.9])
    def test_scaling_resizing_shape_preservation(self, scale):
        img = np.random.randint(0, 256, (120, 160, 3), dtype=np.uint8)
        scaled = scaling_resizing(img, scale=scale)
        assert scaled.shape == img.shape

    def test_combined_attack_chain(self):
        img = np.random.randint(20, 230, (120, 160, 3), dtype=np.uint8)
        # Noise -> Resize -> JPEG
        attacked = gaussian_noise(img, sigma=10, seed=0)
        attacked = scaling_resizing(attacked, scale=0.75)
        attacked = jpeg_compression(attacked, quality=50)
        assert attacked.shape == img.shape

    @pytest.mark.parametrize(
        "attack_fn, kwargs",
        [
            (gaussian_noise, {"sigma": 10, "seed": 0}),
            (salt_and_pepper_noise, {"amount": 0.01, "seed": 0}),
            (jpeg_compression, {"quality": 50}),
            (cropping, {"crop_fraction": 0.15}),
            (brightness_contrast_mod, {"brightness": 10, "contrast": 1.1}),
            (scaling_resizing, {"scale": 0.75}),
        ],
    )
    def test_watermark_recovery_under_attack(self, base_watermarked_setup, attack_fn, kwargs):
        host, wm, watermarked = base_watermarked_setup
        attacked = attack_fn(watermarked, **kwargs)
        extracted = extract_watermark(
            host, attacked, wm, alpha=0.10, wavelet="db2", level=2, subband="LL"
        )
        wm_comp = cv2.resize(wm, (extracted.shape[1], extracted.shape[0]))
        nc = calculate_nc(wm_comp, extracted)
        # Watermark should survive with positive correlation under attack
        assert nc > 0.70

    def test_invalid_crop_fraction_raises(self):
        img = np.zeros((100, 100, 3), dtype=np.uint8)
        with pytest.raises(ValueError, match="crop_fraction must be in"):
            cropping(img, crop_fraction=1.5)
        with pytest.raises(ValueError, match="crop_fraction must be in"):
            cropping(img, crop_fraction=-0.1)

    def test_invalid_scale_raises(self):
        img = np.zeros((100, 100, 3), dtype=np.uint8)
        with pytest.raises(ValueError, match="scale must be positive"):
            scaling_resizing(img, scale=0)

    def test_jpeg_compression_grayscale_preserves_channels(self):
        gray = np.random.randint(0, 256, (100, 100), dtype=np.uint8)
        compressed = jpeg_compression(gray, quality=50)
        assert compressed.shape == (100, 100)
