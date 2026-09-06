import os
import csv
import cv2
import numpy as np
import pytest
from evaluate_robustness import evaluate_configuration
from optimization_sweep import run_sweep
from stage2_recommended_configs import CONFIGURATIONS, process_configuration


class TestExperimentsIntegration:
    def test_optimization_sweep_quick_test(self, tmp_path):
        image = np.random.randint(30, 220, (120, 160, 3), dtype=np.uint8)
        watermark = np.random.randint(0, 256, (32, 32), dtype=np.uint8)
        csv_path = str(tmp_path / "sweep_results.csv")
        count = run_sweep(image, watermark, csv_path, quick_test=True)
        assert count == 1
        assert os.path.exists(csv_path)
        with open(csv_path, newline="", encoding="utf-8") as f:
            reader = list(csv.DictReader(f))
            assert len(reader) == 1
            row = reader[0]
            assert "watermarked_psnr_db" in row
            assert "watermarked_ssim" in row
            assert "watermark_nc" in row
            assert float(row["watermark_nc"]) > 0.95

    def test_stage2_and_robustness_integration(self, tmp_path):
        image = np.random.randint(30, 220, (120, 160, 3), dtype=np.uint8)
        watermark = np.random.randint(0, 256, (32, 32), dtype=np.uint8)
        stage2_out = str(tmp_path / "stage2")
        config = CONFIGURATIONS[0]  # golden_balance
        row = process_configuration(image, watermark, config, stage2_out)
        assert os.path.exists(row["original_image"])
        assert os.path.exists(row["watermarked_image"])
        assert os.path.exists(row["extracted_watermark"])

        # Now test robustness evaluation on this output
        robustness_out = str(tmp_path / "robustness")
        config_dir = os.path.join(stage2_out, config["name"])
        attack_rows = evaluate_configuration(config_dir, watermark, robustness_out)
        assert len(attack_rows) == 6
        attack_names = [r["attack"] for r in attack_rows]
        assert "gaussian_noise" in attack_names
        assert "jpeg_compression" in attack_names
        for r in attack_rows:
            assert float(r["watermark_nc"]) > 0.50
