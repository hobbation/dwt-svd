import os
import cv2
import numpy as np
import pytest
from evaluate_video_attacks import source_index_for_attack
from video_attacks import get_video_attacks
from video_pipeline import (
    DEFAULT_CONFIG,
    metric_summary,
    process_video,
    remove_watermark_frame,
    resize_video_frame,
)


class TestVideoPipeline:
    def test_resize_video_frame_stretch(self):
        frame = np.zeros((480, 640, 3), dtype=np.uint8)
        resized = resize_video_frame(frame, (320, 240), mode="stretch")
        assert resized.shape == (240, 320, 3)

    def test_resize_video_frame_fit_letterbox(self):
        # 16:9 frame into 4:3 target -> letterboxing (bars top/bottom)
        frame = np.full((180, 320, 3), 200, dtype=np.uint8)
        target = (320, 320)
        fitted = resize_video_frame(frame, target, mode="fit")
        assert fitted.shape == (320, 320, 3)
        # Top margin should be black
        assert np.all(fitted[0, :, :] == 0)
        # Center should be 200
        assert np.all(fitted[160, 160, :] == 200)

    def test_resize_video_frame_invalid_mode(self):
        frame = np.zeros((100, 100, 3), dtype=np.uint8)
        with pytest.raises(ValueError, match="resize mode must be"):
            resize_video_frame(frame, (50, 50), mode="invalid")

    def test_metric_summary_empty_and_valid(self):
        empty_res = metric_summary([])
        assert empty_res == {"mean": 0.0, "min": 0.0, "max": 0.0, "std": 0.0}

        single_res = metric_summary([42.5])
        assert single_res["mean"] == 42.5
        assert single_res["min"] == 42.5
        assert single_res["max"] == 42.5
        assert single_res["std"] == 0.0

        multi_res = metric_summary([10.0, 20.0, 30.0])
        assert multi_res["mean"] == 20.0
        assert multi_res["min"] == 10.0
        assert multi_res["max"] == 30.0
        assert round(multi_res["std"], 3) == 8.165

        # Test all inf and mixed inf values
        all_inf = metric_summary([float("inf"), float("inf")])
        assert all_inf["mean"] == float("inf")
        assert all_inf["std"] == 0.0

        mixed_inf = metric_summary([30.0, float("inf")])
        assert mixed_inf["mean"] == 30.0
        assert mixed_inf["std"] == 0.0

    def test_source_index_for_attack_frame_dropping(self):
        # Non-dropping attack
        assert source_index_for_attack("gaussian_noise", 5) == 5

        # Frame dropping with interval 10:
        # source frames: 0, 1, 2, 3, 4, 5, 6, 7, 8, [9 dropped], 10, 11, ...
        # output index 0..8 -> source index 0..8
        # output index 9 -> source index 10
        assert source_index_for_attack("frame_dropping", 0, drop_interval=10) == 0
        assert source_index_for_attack("frame_dropping", 8, drop_interval=10) == 8
        assert source_index_for_attack("frame_dropping", 9, drop_interval=10) == 10
        assert source_index_for_attack("frame_dropping", 18, drop_interval=10) == 20

    @pytest.mark.parametrize("profile", ["low", "medium", "high"])
    def test_get_video_attacks_profiles(self, profile):
        attacks = get_video_attacks(profile)
        assert len(attacks) == 9
        names = [name for name, _, _ in attacks]
        assert "gaussian_noise" in names
        assert "frame_dropping" in names
        assert "frame_averaging" in names

    def test_get_video_attacks_invalid_profile(self):
        with pytest.raises(ValueError, match="attack profile must be one of"):
            get_video_attacks("extreme")

    def test_remove_watermark_frame_restoration(self):
        frame = np.full((120, 160, 3), 128, dtype=np.uint8)
        wm = np.random.randint(0, 256, (32, 32), dtype=np.uint8)
        config = {**DEFAULT_CONFIG, "wavelet": "db2", "level": 1, "subband": "LL", "alpha": 0.05}
        from run_video_watermark import embed_watermark_frame
        watermarked, *_ = embed_watermark_frame(
            frame, wm, alpha=0.05, wavelet="db2", level=1, subband="LL"
        )
        restored = remove_watermark_frame(watermarked, wm, config)
        assert restored.shape == frame.shape
        # Restored frame should be very close to original frame
        from metrics import calculate_psnr
        psnr_val = calculate_psnr(frame, restored)
        assert psnr_val > 40.0

    def test_process_video_end_to_end(self, tmp_path):
        # Create small synthetic test video
        video_path = str(tmp_path / "test_synth.mp4")
        watermarked_path = str(tmp_path / "watermarked.mp4")
        restored_path = str(tmp_path / "restored.mp4")
        report_dir = str(tmp_path / "reports")

        fourcc = cv2.VideoWriter_fourcc(*"mp4v")
        writer = cv2.VideoWriter(video_path, fourcc, 10.0, (160, 120))
        for i in range(15):
            frame = np.full((120, 160, 3), (i * 15) % 255, dtype=np.uint8)
            writer.write(frame)
        writer.release()

        wm = np.random.randint(0, 256, (32, 32), dtype=np.uint8)
        metrics = process_video(
            video_path,
            wm,
            watermarked_path,
            restored_path,
            configuration={"wavelet": "haar", "level": 1, "subband": "LL", "alpha": 0.05, "svd_rank": 64},
            target_size=(160, 120),
            metric_stride=5,
            resize_mode="stretch",
        )
        assert metrics["frames_processed"] == 15
        assert metrics["watermarked_psnr_db"] > 30.0
        assert metrics["watermark_nc"] > 0.95
        assert os.path.exists(watermarked_path)
        assert os.path.exists(restored_path)
