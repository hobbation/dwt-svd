# Comprehensive DWT-SVD Watermarking Report

## Executive Summary

This report consolidates the complete image-based evaluation performed on 4 September 2026:

- 300 parameter combinations in Stage 1
- 3 recommended configurations in Stage 2
- 18 robustness evaluations across 6 image attacks

All experiments used a `640x480` host image. Video processing and temporal attacks were not included.

## Experimental Inputs

- Host image: `eabc51c8a7c1ac63c554d2e37d60edc7.jpg`
- Watermark: `sample/watermark.png`
- Host processing size: `640x480`
- Embedding domain: luminance (`Y`) channel in YCrCb
- Extraction: non-blind, using the original host image
- Metrics: watermarked PSNR/SSIM, watermark NC, extracted PSNR/SSIM

## Stage 1: Complete 300-Combination Sweep

The full grid was:

| Parameter | Values | Count |
|---|---|---:|
| Wavelet | `haar`, `db2`, `db4`, `sym2`, `sym4` | 5 |
| DWT level | `1`, `2`, `3` | 3 |
| Subband | `LL`, `LH`, `HL`, `HH` | 4 |
| Alpha | `0.01`, `0.05`, `0.1`, `0.15`, `0.2` | 5 |
| **Total** |  | **300** |

Coverage was verified as 60 rows per wavelet and 75 rows per subband.

### Best candidates meeting PSNR >= 35 dB and SSIM >= 0.98

The strongest extracted-SSIM candidates under those visual-quality thresholds were:

| Wavelet | Level | Band | Alpha | Watermarked PSNR | Watermarked SSIM | NC | Extracted PSNR | Extracted SSIM |
|---|---:|---|---:|---:|---:|---:|---:|---:|
| `sym4` | 1 | LL | 0.05 | 38.5062 | 0.996930 | 0.999937 | 24.4316 | 0.984579 |
| `db4` | 1 | LL | 0.05 | 38.5370 | 0.996939 | 0.999936 | 24.8167 | 0.983749 |
| `sym4` | 3 | LL | 0.20 | 38.1069 | 0.996801 | 0.999964 | 22.0150 | 0.981729 |
| `db2` | 1 | LL | 0.05 | 38.5582 | 0.996951 | 0.999919 | 22.8257 | 0.980208 |

The complete raw data is in [all_300_parameter_sweep_eabc_640x480.csv](media/image_watermark_tests/all_300_parameter_sweep_eabc_640x480.csv).

## Stage 2: Recommended Configurations

The three recommended configurations were processed independently. `db2` was used as the representative wavelet for the two recommendations described as `db2 (or sym2)`.

| Configuration | Wavelet | Level | Band | Alpha | Watermarked PSNR | Watermarked SSIM | NC | Extracted PSNR | Extracted SSIM |
|---|---|---:|---|---:|---:|---:|---:|---:|---:|
| Golden balance | `db2` | 2 | LL | 0.05 | 45.3934 | 0.998513 | 0.999641 | 25.0865 | 0.966405 |
| Robustness focus | `db2` | 2 | LL | 0.10 | 38.5057 | 0.996927 | 0.999938 | 21.5477 | 0.978386 |
| Deep-level alternative | `db4` | 3 | LL | 0.10 | 45.2224 | 0.998496 | 0.999700 | 23.8340 | 0.950332 |

The Stage 2 summary is available in [stage2_summary.csv](media/stage2_recommended_configs/stage2_summary.csv). Each configuration has its own folder containing `original.png`, `watermarked.png`, `extracted_watermark.png`, and `results.csv`.

## Robustness Evaluation

Each Stage 2 configuration was tested against six deterministic image attacks:

| Attack | Parameters | Average NC | Average Extracted SSIM | Average Attacked PSNR |
|---|---|---:|---:|---:|
| Gaussian noise | sigma 10 | 0.988284 | 0.456067 | 28.3982 |
| Salt-and-pepper noise | amount 0.01 | 0.982682 | 0.375164 | 24.5477 |
| JPEG compression | quality 30 | 0.998124 | 0.782249 | 34.1597 |
| Cropping | crop fraction 0.20 | 0.997784 | 0.881522 | 10.8310 |
| Brightness/contrast | brightness 10, contrast 1.1 | 0.999442 | 0.922640 | 23.1153 |
| Scaling/resizing | scale 0.75, then restored to 640x480 | 0.987294 | 0.536845 | 35.6320 |

### Average performance by configuration

| Configuration | Average NC | Average Extracted SSIM | Average Attacked PSNR |
|---|---:|---:|---:|
| Golden balance | 0.991205 | 0.659008 | 26.1191 |
| Robustness focus | 0.994677 | 0.713902 | 26.1032 |
| Deep-level alternative | 0.990923 | 0.604332 | 26.1197 |

The robustness results identify **Robustness focus (`db2`, Level 2, LL, alpha 0.10)** as the best overall configuration after attacks, with the highest average NC and extracted SSIM.

The complete robustness data is in [robustness_results.csv](media/stage2_robustness/robustness_results.csv). Separate attacked images, extracted watermarks, and per-configuration CSV files are stored in [media/stage2_robustness](media/stage2_robustness).

## Conclusions

1. `LL` is the strongest subband for this SVD embedding and extraction implementation.
2. Alpha `0.05` gives better host-image quality, while alpha `0.10` improves extraction after attacks.
3. Level 2 is the most practical balance for the recommended configurations.
4. The robustness-focused `db2` configuration is the best current candidate for later video testing.
5. The deep Level 3 configuration retains strong host-image quality but has weaker extracted watermark structure after attacks.

## Scope and Limitations

- Results are based on one host image and one watermark.
- The experiments are image-only; frame dropping and frame averaging were not tested.
- Only one severity level was used for each attack.
- Extraction is non-blind because the original host image is supplied.
- The reported attacked PSNR/SSIM compares the attacked image with the watermarked image, while extraction metrics compare the extracted watermark with a resized original watermark.
- The attached preliminary analysis contains rounded expected values; this report uses the values measured in the current CSV outputs.

## Reproducibility

Stage 1:

```powershell
.\.venv\Scripts\python.exe optimization_sweep.py --image eabc51c8a7c1ac63c554d2e37d60edc7.jpg --watermark sample/watermark.png --output media/image_watermark_tests/all_300_parameter_sweep_eabc_640x480.csv
```

Stage 2:

```powershell
.\.venv\Scripts\python.exe stage2_recommended_configs.py
```

Robustness:

```powershell
.\.venv\Scripts\python.exe evaluate_robustness.py
```