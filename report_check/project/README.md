# DWT-SVD Watermarking

Image and video watermarking experiments using a discrete wavelet transform (DWT) and singular value decomposition (SVD). The project embeds a grayscale watermark into the luminance channel of a host image or video frame, measures visual and extraction quality, searches the parameter space, and evaluates robustness against image attacks.

## Current Status

The fully evaluated workflow is image-first and uses a fixed working size of `640x480` by default.

- Stage 1: all 300 combinations were evaluated on a second host image.
- Stage 2: three recommended configurations were processed independently.
- Robustness: six image attacks were applied to each Stage 2 result, producing 18 evaluations.
- Video scripts are retained for the earlier frame-by-frame workflow, but temporal attacks and a complete video parameter sweep are not yet implemented.

The complete measured analysis is in [comprehensive_watermarking_report.md](comprehensive_watermarking_report.md).

## How the Algorithm Works

For each host image or frame:

1. Open the host image as a BGR color image and the watermark as grayscale.
2. Convert the host from BGR to YCrCb.
3. Keep the `Y` luminance channel for embedding; preserve `Cr` and `Cb` unchanged.
4. Apply a multilevel 2D DWT using one of five wavelet families: `haar`, `db2`, `db4`, `sym2`, or `sym4`.
5. Select one coefficient band: `LL`, `LH`, `HL`, or `HH`.
6. Resize the watermark to the selected coefficient matrix dimensions.
7. Compute SVD for the selected host subband and resized watermark.
8. Modify the host singular values using embedding strength alpha:

$$S_{modified} = S_{host} + \alpha S_{watermark}$$

9. Reconstruct the modified subband, perform the inverse DWT, clip luminance values to `[0, 255]`, and convert back to BGR.
10. For non-blind extraction, decompose both the original and watermarked host images, subtract their singular values, divide by alpha, and reconstruct the watermark using the watermark SVD basis.

The public frame embedder is in [run_video_watermark.py](run_video_watermark.py). Despite its historical filename, `embed_watermark_frame` is used by both image and video experiments.

## Project Layout

| Path | Purpose |
|---|---|
| `run_video_watermark.py` | Core frame embedding, randomized SVD, PSNR helper, and legacy video demo |
| `remove_watermark.py` | Legacy watermark removal for video frames using one-level Haar/LL processing |
| `metrics.py` | Shared PSNR, SSIM, and normalized-correlation functions |
| `optimization_sweep.py` | Stage 1 image sweep over all 300 combinations |
| `stage2_recommended_configs.py` | Processes the three selected configurations independently |
| `attacks.py` | Deterministic image attack functions |
| `evaluate_robustness.py` | Applies attacks and extracts watermarks for all Stage 2 configurations |
| `test_image_alphas.py` | Simple image alpha comparison runner |
| `implementation_test.ipynb` | Earlier interactive notebook implementation |
| `sample/` | Host images, watermarks, and sample videos |
| `media/` | Inputs, reports, and generated experiment artifacts |
| `comprehensive_watermarking_report.md` | Consolidated measured report |

## Requirements

- Windows, macOS, or Linux
- Python 3.10 or newer recommended
- `numpy`
- `opencv-python`
- `PyWavelets`
- `ffmpeg` on `PATH` for the audio-muxing video batch script

Create and activate an environment, then install the Python dependencies:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install numpy opencv-python PyWavelets
```

On macOS or Linux, use `.venv/bin/activate` instead of the PowerShell activation path.

## Reproducing the Image Experiments

Run commands from the project root.

### Stage 1: all 300 combinations

The default command uses `sample/sample.jpg`. The published 300-case report was generated with `eabc51c8a7c1ac63c554d2e37d60edc7.jpg` and `sample/watermark.png`:

```powershell
.\.venv\Scripts\python.exe optimization_sweep.py `
	--image eabc51c8a7c1ac63c554d2e37d60edc7.jpg `
	--watermark sample/watermark.png `
	--output media/image_watermark_tests/all_300_parameter_sweep_eabc_640x480.csv
```

The sweep covers:

| Parameter | Values |
|---|---|
| Wavelet | `haar`, `db2`, `db4`, `sym2`, `sym4` |
| DWT level | `1`, `2`, `3` |
| Subband | `LL`, `LH`, `HL`, `HH` |
| Alpha | `0.01`, `0.05`, `0.1`, `0.15`, `0.2` |

The total is $5 \times 3 \times 4 \times 5 = 300$ rows. Use `--width` and `--height` to change the working size. The default is `640x480`. `--quick_test` runs only one Haar/Level 1/LL/alpha 0.01 case and is intended only for a smoke check.

Each CSV row contains:

- `watermarked_psnr_db`: host-image fidelity after embedding
- `watermarked_ssim`: structural similarity of host and watermarked image
- `watermark_nc`: normalized correlation between original and extracted watermark
- `extracted_psnr_db`: fidelity of the extracted watermark
- `extracted_ssim`: structural similarity of the extracted watermark

### Stage 2: recommended configurations

Stage 2 uses the published recommendations and creates an isolated directory for each:

```powershell
.\.venv\Scripts\python.exe stage2_recommended_configs.py
```

The configurations are:

| Name | Wavelet | Level | Subband | Alpha |
|---|---|---:|---|---:|
| `golden_balance` | `db2` | 2 | `LL` | 0.05 |
| `robustness_focus` | `db2` | 2 | `LL` | 0.10 |
| `deep_level_alternative` | `db4` | 3 | `LL` | 0.10 |

The two recommendations described as `db2 (or sym2)` use `db2` as the representative wavelet. To use another input or size:

```powershell
.\.venv\Scripts\python.exe stage2_recommended_configs.py `
	--image sample/sample.jpg `
	--watermark sample/watermark.png `
	--output media/stage2_recommended_configs_sample `
	--width 640 `
	--height 480
```

Each configuration folder contains:

- `original.png`
- `watermarked.png`
- `extracted_watermark.png`
- `results.csv`

The combined report is `stage2_summary.csv`.

### Robustness evaluation

Run the six image attacks against all three Stage 2 outputs:

```powershell
.\.venv\Scripts\python.exe evaluate_robustness.py
```

The attack implementations are in [attacks.py](attacks.py):

| Attack | Default setting |
|---|---|
| Gaussian noise | sigma `10`, fixed random seed |
| Salt-and-pepper noise | amount `0.01`, fixed random seed |
| JPEG compression | quality `30` |
| Cropping | crop fraction `0.20`, resized back to original dimensions |
| Brightness/contrast | brightness `10`, contrast `1.1` |
| Scaling/resizing | scale `0.75`, resized back to `640x480` |

Each attack output is written as both an attacked image and an extracted watermark. The aggregate report is `media/stage2_robustness/robustness_results.csv`; each configuration also has its own `robustness_results.csv`.

## Measured Results

The published 300-case report contains 300 rows for the host image `eabc51c8a7c1ac63c554d2e37d60edc7.jpg`. The selected Stage 2 results were:

| Configuration | Watermarked PSNR | Watermarked SSIM | NC | Extracted PSNR | Extracted SSIM |
|---|---:|---:|---:|---:|---:|
| `db2`, Level 2, LL, alpha 0.05 | 45.3934 | 0.998513 | 0.999641 | 25.0865 | 0.966405 |
| `db2`, Level 2, LL, alpha 0.10 | 38.5057 | 0.996927 | 0.999938 | 21.5477 | 0.978386 |
| `db4`, Level 3, LL, alpha 0.10 | 45.2224 | 0.998496 | 0.999700 | 23.8340 | 0.950332 |

Across the robustness tests, `robustness_focus` had the strongest average post-attack results:

- Average NC: `0.994677`
- Average extracted SSIM: `0.713902`
- Average attacked PSNR: `26.1032 dB`

These numbers are image-only measurements and should not be treated as video performance claims.

## Video Workflow

The earlier video scripts process video frame by frame at a fixed `TARGET_SIZE = (640, 480)`:

```powershell
.\.venv\Scripts\python.exe process_all_samples.py
```

That script reads videos from `sample/`, copies them into `media/input/`, embeds with the legacy defaults (`haar`, Level 1, LL, alpha `0.05`), removes the watermark, muxes original audio using `ffmpeg`, and writes comparison data to `media/reports/`.

The standalone demo is:

```powershell
.\.venv\Scripts\python.exe run_video_watermark.py
```

The current video path still uses the fixed 640x480 target and the removal helper currently implements one-level Haar/LL removal. The image sweep and Stage 2 scripts are the authoritative implementation for generalized wavelet, level, and subband comparisons. Video-native sizing, parameterized video processing, and temporal attacks remain future work.

## Metric Definitions

For images with maximum pixel value $255$, PSNR is calculated from mean squared error:

$$PSNR = 10 \log_{10}\left(\frac{255^2}{MSE}\right)$$

SSIM is calculated using Gaussian local means, variances, covariance, and constants $C_1 = 6.5025$ and $C_2 = 58.5225$. Normalized correlation is:

$$NC(a,b) = \frac{a \cdot b}{\|a\|\|b\|}$$

The shared functions validate that compared arrays have the same shape and return `0.0` for a zero-norm NC comparison.

## Next Steps

The current experiments establish a complete `640x480` image and video baseline. The next useful phase is to repeat the workflow at higher resolution and broaden the evidence before treating any configuration as generally optimal.

### Repeat the complete project at 1280x720

Run the image Stage 1 sweep at `1280x720` using the same host image and watermark:

```powershell
.\.venv\Scripts\python.exe optimization_sweep.py `
	--image eabc51c8a7c1ac63c554d2e37d60edc7.jpg `
	--watermark sample/watermark.png `
	--width 1280 `
	--height 720 `
	--output media/image_watermark_tests/all_300_parameter_sweep_eabc_1280x720.csv
```

Then process the three Stage 2 configurations independently at the same size:

```powershell
.\.venv\Scripts\python.exe stage2_recommended_configs.py `
	--image eabc51c8a7c1ac63c554d2e37d60edc7.jpg `
	--watermark sample/watermark.png `
	--width 1280 `
	--height 720 `
	--output media/stage2_recommended_configs_1280x720
```

The image attack suite should then be rerun against those new Stage 2 outputs, including the severity-level and combined-attack experiments. Results should remain in separate `1280x720` directories so they can be compared directly with the existing `640x480` reports.

### Repeat the video study at 1280x720

The three Stage 2 video configurations can be evaluated at the higher target size:

```powershell
.\.venv\Scripts\python.exe video_stage2_experiment.py `
	--video sample/test2.mp4 `
	--watermark sample/watermark.png `
	--output media/video_stage2_1280x720/test2 `
	--width 1280 `
	--height 720 `
	--metric-stride 10
```

Repeat this command for `milky.mp4`, `test_small2.mp4`, and the Earth parts. Use a separate output directory for every sample and resolution. Compare frame count, duration, host PSNR/SSIM, watermark NC, extracted SSIM, encoding time, output size, and audio synchronization against the `640x480` baseline.

### Recommended follow-up experiments

1. Repeat the 300-combination image grid at `1280x720` and compare the selected parameters with the `640x480` results.
2. Run the three Stage 2 configurations at both resolutions across every available MP4 sample.
3. Repeat all attacks at multiple severity levels for every video sample, not only for images.
4. Add combined video attack chains such as noise -> resize -> MPEG compression.
5. Test frame dropping and frame averaging at several rates and temporal window sizes.
6. Repeat the study with multiple host images and watermark images to measure content dependence.
7. Add automated audio synchronization and frame-count checks to every video run.
8. Record processing time, memory use, encoded file size, and codec settings alongside quality metrics.
9. Investigate blind extraction and compare it with the current non-blind method.
10. Define a formal selection score or Pareto analysis instead of choosing a winner from one metric alone.

The existing `640x480` results should remain the reference baseline. Higher-resolution and broader experiments should be reported separately rather than replacing the validated baseline files.

## Limitation Countermeasures Already Implemented

The project now includes concrete controls for several limitations:

- **Aspect-ratio distortion:** video processing supports `--resize-mode fit`, which preserves the source aspect ratio with letterboxing. The older `stretch` mode remains available for compatibility.
- **Sparse video metrics:** use `--metric-stride 1` to calculate metrics for every frame. Reports now include mean, minimum, maximum, and standard deviation for baseline metrics.
- **Single attack severity:** video attacks support `low`, `medium`, and `high` profiles through `evaluate_video_attacks.py --attack-profile ...`.
- **Frame integrity:** baseline reports include source frame count, processed frame count, source/output duration, source resolution, target resolution, and `frame_count_match`.
- **Multi-sample dependence:** the complete four-sample study and split Earth parts are aggregated by `aggregate_video_samples.py` rather than relying on one short video.
- **Temporal attack coverage:** frame dropping and frame averaging are implemented and included in the video attack matrix.
- **Codec coverage:** JPEG and MPEG/H.264 compression are both evaluated.

Examples:

```powershell
.\.venv\Scripts\python.exe video_stage2_experiment.py `
	--video sample/test2.mp4 `
	--watermark sample/watermark.png `
	--output media/video_stage2_fit_all_frames/test2 `
	--width 640 `
	--height 480 `
	--resize-mode fit `
	--metric-stride 1
```

```powershell
.\.venv\Scripts\python.exe evaluate_video_attacks.py `
	--source sample/test2.mp4 `
	--watermarked media/video_stage2_fit_all_frames/test2/robustness_focus/watermarked.mp4 `
	--watermark sample/watermark.png `
	--output media/video_attack_profiles/test2 `
	--attack-profile high `
	--metric-stride 1
```

## Limitations and Interpretation

- Results use one host image and one watermark per published experiment.
- Extraction is non-blind and requires the original host image.
- The attack suite uses one severity per attack.
- Frame dropping and frame averaging are not applicable to the current image-only evaluation.
- Attack PSNR/SSIM compares the attacked watermarked image with the pre-attack watermarked image; extracted metrics compare the extracted watermark with a resized original watermark.
- High NC alone does not prove visual quality; PSNR and SSIM must be considered together.
- The generated PNG and video artifacts can be large. CSV reports and analysis documents are the most portable records of the experiments.

## Result Files

- [300-combination Stage 1 CSV](media/image_watermark_tests/all_300_parameter_sweep_eabc_640x480.csv)
- [Stage 2 summary CSV](media/stage2_recommended_configs/stage2_summary.csv)
- [Robustness summary CSV](media/stage2_robustness/robustness_results.csv)
- [Comprehensive report](comprehensive_watermarking_report.md)

## Expanded Internet Dataset

Additional public samples and controlled codec variants are stored under [media/internet_samples](media/internet_samples). Their source URLs and generated conditions are recorded in [dataset_manifest.csv](media/internet_samples/dataset_manifest.csv).

The dataset contains:

- 2 public source videos
- 36 H.264, H.265, and MPEG-4 variants across 3 bitrates and 2 frame rates
- 2 HLS streaming packages with two-second segments
- 2 additional host images
- 2 watermark images
- 1,200 completed Stage 1 image experiments across all four host/watermark pairings

Prepare or reproduce the video variants with:

```powershell
.\.venv\Scripts\python.exe prepare_internet_dataset.py
```

Run the full image matrix with:

```powershell
.\.venv\Scripts\python.exe run_internet_image_experiments.py
```

The per-pairing image reports are in [media/internet_image_results](media/internet_image_results). External assets should be checked for license and attribution requirements before redistribution.

The internet video results are in [media/internet_video_results](media/internet_video_results):

- 36 codec/bitrate/frame-rate variant baselines and attack reports
- 2 reconstructed HLS stream evaluations
- Separate aggregate CSV reports for file variants
- Separate HLS output trees for streaming-condition comparisons