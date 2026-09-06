import cv2
import numpy as np
import pytest
from metrics import calculate_nc, calculate_psnr, calculate_ssim
from optimization_sweep import extract_watermark
from run_video_watermark import embed_watermark_frame


@pytest.fixture(scope="module")
def sample_host_and_watermark():
    # Deterministic test host and watermark
    rng = np.random.default_rng(42)
    host_640x480 = rng.integers(30, 220, (480, 640, 3), dtype=np.uint8)
    watermark_64x64 = rng.integers(0, 256, (64, 64), dtype=np.uint8)
    return host_640x480, watermark_64x64


class TestEmbeddingAndExtraction:
    @pytest.mark.parametrize("wavelet", ["haar", "db2", "db4", "sym2", "sym4"])
    def test_wavelet_families(self, sample_host_and_watermark, wavelet):
        host, wm = sample_host_and_watermark
        watermarked, *_ = embed_watermark_frame(
            host, wm, alpha=0.05, wavelet=wavelet, level=1, subband="LL"
        )
        assert watermarked.shape == host.shape
        extracted = extract_watermark(
            host, watermarked, wm, alpha=0.05, wavelet=wavelet, level=1, subband="LL"
        )
        wm_comp = cv2.resize(wm, (extracted.shape[1], extracted.shape[0]))
        nc = calculate_nc(wm_comp, extracted)
        assert nc > 0.98

    @pytest.mark.parametrize("level", [1, 2, 3])
    def test_dwt_levels(self, sample_host_and_watermark, level):
        host, wm = sample_host_and_watermark
        watermarked, *_ = embed_watermark_frame(
            host, wm, alpha=0.05, wavelet="db2", level=level, subband="LL"
        )
        assert watermarked.shape == host.shape
        extracted = extract_watermark(
            host, watermarked, wm, alpha=0.05, wavelet="db2", level=level, subband="LL"
        )
        wm_comp = cv2.resize(wm, (extracted.shape[1], extracted.shape[0]))
        nc = calculate_nc(wm_comp, extracted)
        assert nc > 0.95

    @pytest.mark.parametrize("subband", ["LL", "LH", "HL", "HH"])
    def test_subbands(self, sample_host_and_watermark, subband):
        host, wm = sample_host_and_watermark
        watermarked, *_ = embed_watermark_frame(
            host, wm, alpha=0.05, wavelet="db2", level=2, subband=subband
        )
        assert watermarked.shape == host.shape
        extracted = extract_watermark(
            host, watermarked, wm, alpha=0.05, wavelet="db2", level=2, subband=subband
        )
        wm_comp = cv2.resize(wm, (extracted.shape[1], extracted.shape[0]))
        nc = calculate_nc(wm_comp, extracted)
        assert nc > 0.95

    @pytest.mark.parametrize("alpha", [0.01, 0.05, 0.10, 0.20])
    def test_embedding_strengths(self, sample_host_and_watermark, alpha):
        host, wm = sample_host_and_watermark
        watermarked, *_ = embed_watermark_frame(
            host, wm, alpha=alpha, wavelet="db2", level=2, subband="LL"
        )
        psnr = calculate_psnr(host, watermarked)
        ssim = calculate_ssim(host, watermarked)
        # Higher alpha lowers PSNR slightly but maintains fidelity
        assert psnr > 30.0
        assert ssim > 0.95

    @pytest.mark.parametrize("dimensions", [(640, 480), (1280, 720), (481, 641), (99, 99), (357, 501)])
    def test_various_and_odd_dimensions(self, sample_host_and_watermark, dimensions):
        width, height = dimensions
        rng = np.random.default_rng(123)
        host = rng.integers(20, 230, (height, width, 3), dtype=np.uint8)
        _, wm = sample_host_and_watermark
        watermarked, *_ = embed_watermark_frame(
            host, wm, alpha=0.05, wavelet="db2", level=2, subband="LL"
        )
        assert watermarked.shape == (height, width, 3)
        extracted = extract_watermark(
            host, watermarked, wm, alpha=0.05, wavelet="db2", level=2, subband="LL"
        )
        wm_comp = cv2.resize(wm, (extracted.shape[1], extracted.shape[0]))
        nc = calculate_nc(wm_comp, extracted)
        assert nc > 0.95

    def test_invalid_subband_raises(self, sample_host_and_watermark):
        host, wm = sample_host_and_watermark
        with pytest.raises(ValueError, match="subband must be one of"):
            embed_watermark_frame(host, wm, subband="INVALID")

    def test_identical_host_and_watermarked_zero_range(self, sample_host_and_watermark):
        host, wm = sample_host_and_watermark
        # If watermarked is identical to original host, difference is zero
        extracted = extract_watermark(
            host, host, wm, alpha=0.05, wavelet="haar", level=1, subband="LL"
        )
        assert np.all(extracted == 0)

    def test_grayscale_host_and_color_watermark_handling(self):
        gray_host = np.random.randint(30, 220, (120, 160), dtype=np.uint8)
        color_wm = np.random.randint(0, 256, (32, 32, 3), dtype=np.uint8)
        watermarked, *_ = embed_watermark_frame(
            gray_host, color_wm, alpha=0.05, wavelet="db2", level=1, subband="LL"
        )
        assert watermarked.shape == (120, 160, 3)
        extracted = extract_watermark(
            gray_host, watermarked, color_wm, alpha=0.05, wavelet="db2", level=1, subband="LL"
        )
        assert extracted.shape[0] > 0 and extracted.shape[1] > 0
