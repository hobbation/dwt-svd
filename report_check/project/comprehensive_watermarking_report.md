# Comprehensive DWT-SVD Watermarking Project Report

## 1. Purpose and Scope

This report documents the image-based DWT-SVD watermarking work completed in the project. The work was organized as a progressive evaluation:

1. Establish a working watermark embedding and extraction pipeline.
2. Test the complete parameter grid rather than assuming one parameter set is optimal.
3. Select representative configurations for focused comparison.
4. Test the selected configurations against common image degradation attacks.
5. Preserve numerical reports and image artifacts for inspection and reproduction.

The current validated study is deliberately image-first. It does not claim that image results are equivalent to video results. Video utilities remain in the project, but temporal attacks and a full video parameter study are outside this report.

## 2. Experimental Inputs and Fixed Conditions

| Item | Value |
|---|---|
| Host image | `eabc51c8a7c1ac63c554d2e37d60edc7.jpg` |
| Watermark | `sample/watermark.png` |
| Working resolution | `640x480` |
| Host representation | BGR input converted to YCrCb |
| Embedding channel | Luminance `Y` only |
| Color channels | `Cr` and `Cb` preserved during embedding |
| Extraction type | Non-blind; original host image available |
| Output images | PNG |
| Measurements | CSV |

Keeping a fixed `640x480` working size makes all combinations directly comparable. The scripts accept `--width` and `--height`, so the experiments can later be repeated at another size without changing the algorithm.

## 3. Complete Processing Pipeline

### 3.1 Host preparation

The host image is loaded as a three-channel BGR image and resized to the selected working dimensions. It is then converted to YCrCb, separating luminance from chrominance. Only the luminance channel is modified; the two chrominance channels are retained and merged back after reconstruction.

### 3.2 DWT decomposition

A two-dimensional multilevel discrete wavelet transform decomposes the luminance channel. Five wavelet families were tested:

- Haar
- Daubechies 2 (`db2`)
- Daubechies 4 (`db4`)
- Symlet 2 (`sym2`)
- Symlet 4 (`sym4`)

The tested coefficient bands were `LL`, `LH`, `HL`, and `HH`. `LL` represents the low-frequency approximation, while the other bands represent directional detail information.

### 3.3 SVD embedding

The grayscale watermark is resized to the selected DWT subband dimensions. SVD is applied to both the host subband and resized watermark:

$$A = U_A S_A V_A^T$$

$$W = U_W S_W V_W^T$$

The host singular values are modified using embedding strength alpha:

$$S_{modified} = S_A + \alpha S_W$$

A small alpha reduces host-image distortion but may make the watermark more vulnerable to attacks. A larger alpha strengthens the watermark signal but reduces host-image quality.

The modified subband is inserted into the DWT coefficient structure. Inverse DWT reconstructs the luminance channel, values are clipped to `[0, 255]`, and the luminance is merged with the original `Cr` and `Cb` channels before conversion back to BGR.

### 3.4 Non-blind extraction

Extraction decomposes the original and watermarked host images using the same wavelet, level, and subband. Their singular values are compared:

$$S_{recovered} = \frac{S_{watermarked} - S_{original}}{\alpha}$$

The recovered values are combined with the watermark singular-vector bases to reconstruct the watermark estimate. The reconstructed watermark is normalized to the 8-bit range for saving and metric calculation.

This is non-blind extraction because the original host image is supplied. A blind detector would require a different design.

## 4. Software Components

| File | Responsibility |
|---|---|
| `run_video_watermark.py` | Core frame embedding, randomized SVD helper, and legacy video demonstration |
| `remove_watermark.py` | Legacy video-frame removal using one-level Haar/LL processing |
| `metrics.py` | Shared PSNR, SSIM, and normalized-correlation functions |
| `optimization_sweep.py` | Complete image parameter sweep and extraction |
| `stage2_recommended_configs.py` | Independent processing of the three selected configurations |
| `attacks.py` | Deterministic image attack implementations |
| `evaluate_robustness.py` | Robustness evaluation for all Stage 2 configurations |
| `test_image_alphas.py` | Basic image alpha comparison runner |
| `implementation_test.ipynb` | Earlier interactive notebook implementation |
| `comprehensive_watermarking_report.md` | This consolidated report |

The implementation uses OpenCV for image I/O, color conversion, resizing, and JPEG simulation; NumPy for matrix operations; and PyWavelets for DWT and inverse DWT operations.

## 5. Metrics

### 5.1 PSNR

Peak signal-to-noise ratio measures pixel-level fidelity. For 8-bit images:

$$PSNR = 10 \log_{10}\left(\frac{255^2}{MSE}\right)$$

where:

$$MSE = \frac{1}{N}\sum_{i=1}^{N}(I_i - K_i)^2$$

Higher PSNR means a smaller numerical difference. Host PSNR compares the original and watermarked host images. Extracted PSNR compares the original and recovered watermarks after resizing them to matching dimensions.

### 5.2 SSIM

Structural similarity evaluates local luminance, contrast, and structure. The implementation uses Gaussian local statistics with $C_1 = 6.5025$ and $C_2 = 58.5225$. Host SSIM measures imperceptibility; extracted SSIM measures watermark reconstruction quality.

### 5.3 Normalized correlation

Normalized correlation measures alignment between original and recovered watermark arrays:

$$NC(a,b) = \frac{a \cdot b}{\|a\|\|b\|}$$

Values closer to `1.0` indicate stronger correlation. NC must be interpreted together with extracted SSIM and PSNR because high correlation alone does not guarantee visually faithful recovery.

## 6. Stage 1: Full 300-Combination Search

### 6.1 Objective

Stage 1 was created to replace arbitrary parameter selection with measured evidence. Every combination used the same host image, watermark, resolution, embedding procedure, extraction procedure, and metric calculations.

### 6.2 Search grid

| Parameter | Values | Count |
|---|---|---:|
| Wavelet | `haar`, `db2`, `db4`, `sym2`, `sym4` | 5 |
| DWT level | `1`, `2`, `3` | 3 |
| Subband | `LL`, `LH`, `HL`, `HH` | 4 |
| Alpha | `0.01`, `0.05`, `0.1`, `0.15`, `0.2` | 5 |
| **Total** |  | **300** |

$$5 \times 3 \times 4 \times 5 = 300$$

Coverage was verified as:

- 60 rows for each wavelet
- 75 rows for each subband
- 300 data rows overall

### 6.3 Stage 1 output

The complete raw data is available in [all_300_parameter_sweep_eabc_640x480.csv](media/image_watermark_tests/all_300_parameter_sweep_eabc_640x480.csv).

Each row contains the wavelet, level, subband, alpha, watermarked PSNR, watermarked SSIM, watermark NC, extracted PSNR, and extracted SSIM.

### 6.4 Aggregate behavior by wavelet

These averages are calculated over all 60 rows for each wavelet, including different levels, bands, and alpha values:

| Wavelet | Rows | Average host PSNR | Average host SSIM | Average NC | Average extracted SSIM |
|---|---:|---:|---:|---:|---:|
| `haar` | 60 | 40.1493 | 0.981217 | 0.965759 | 0.904176 |
| `db2` | 60 | 40.3750 | 0.983773 | 0.965758 | 0.914033 |
| `db4` | 60 | 40.5030 | 0.986647 | 0.965680 | 0.915233 |
| `sym2` | 60 | 40.3750 | 0.983773 | 0.965758 | 0.914033 |
| `sym4` | 60 | 40.5077 | 0.987031 | 0.965623 | 0.913000 |

These averages support broad comparison but do not identify one universal winner because they combine multiple parameter values.

### 6.5 Alpha behavior

The measured results show the expected trade-off:

- Alpha `0.01` generally gives the best host-image quality but can produce weak extracted structure.
- Alpha `0.05` gives a strong balance between imperceptibility and recovery.
- Alpha `0.10` strengthens the watermark and generally improves recovery after attacks, with lower host PSNR.
- Alpha `0.15` and `0.20` increase signal strength further but cause greater host-image distortion.

### 6.6 Level and subband behavior

The measured data supports the following conclusions for this implementation:

- `LL` is the most reliable embedding band for extraction.
- Detail bands can have low visible distortion but are more sensitive to image transformations.
- Level 2 is a practical middle ground.
- Level 3 can preserve host-image quality but is more vulnerable during attacked extraction.

### 6.7 Quality-filtered candidates

Using `watermarked_psnr_db >= 35 dB` and `watermarked_ssim >= 0.98`, the strongest candidates by extracted SSIM included:

| Wavelet | Level | Band | Alpha | Host PSNR | Host SSIM | NC | Extracted PSNR | Extracted SSIM |
|---|---:|---|---:|---:|---:|---:|---:|---:|
| `sym4` | 1 | LL | 0.05 | 38.5062 | 0.996930 | 0.999937 | 24.4316 | 0.984579 |
| `db4` | 1 | LL | 0.05 | 38.5370 | 0.996939 | 0.999936 | 24.8167 | 0.983749 |
| `sym4` | 3 | LL | 0.20 | 38.1069 | 0.996801 | 0.999964 | 22.0150 | 0.981729 |
| `db2` | 1 | LL | 0.05 | 38.5582 | 0.996951 | 0.999919 | 22.8257 | 0.980208 |

This illustrates why PSNR, SSIM, and NC must be considered together.

## 7. Stage 2: Three Recommended Configurations

### 7.1 Objective

Stage 2 moved from broad search to focused comparison. Three configurations were processed independently so each retained its own original image, watermarked image, extracted watermark, and result CSV.

The recommendations described as `db2 (or sym2)` were implemented using `db2` as the representative wavelet.

### 7.2 Selected configurations

| Configuration | Wavelet | Level | Subband | Alpha | Main priority |
|---|---|---:|---|---:|---|
| `golden_balance` | `db2` | 2 | LL | 0.05 | Host quality with strong recovery |
| `robustness_focus` | `db2` | 2 | LL | 0.10 | Recovery after degradation |
| `deep_level_alternative` | `db4` | 3 | LL | 0.10 | Deeper decomposition alternative |

### 7.3 Measured Stage 2 results

| Configuration | Host PSNR (dB) | Host SSIM | NC | Extracted PSNR (dB) | Extracted SSIM |
|---|---:|---:|---:|---:|---:|
| `golden_balance` | 45.3934 | 0.998513 | 0.999641 | 25.0865 | 0.966405 |
| `robustness_focus` | 38.5057 | 0.996927 | 0.999938 | 21.5477 | 0.978386 |
| `deep_level_alternative` | 45.2224 | 0.998496 | 0.999700 | 23.8340 | 0.950332 |

The results show the intended trade-off:

- `golden_balance` has higher host PSNR than the alpha `0.10` configuration.
- `robustness_focus` has stronger NC and extracted SSIM before attacks.
- `deep_level_alternative` preserves host quality but has the weakest extracted SSIM of the three.

### 7.4 Stage 2 artifacts

The combined report is [stage2_summary.csv](media/stage2_recommended_configs/stage2_summary.csv).

Separate configuration folders are:

- [golden_balance](media/stage2_recommended_configs/golden_balance)
- [robustness_focus](media/stage2_recommended_configs/robustness_focus)
- [deep_level_alternative](media/stage2_recommended_configs/deep_level_alternative)

Each contains:

- `original.png`
- `watermarked.png`
- `extracted_watermark.png`
- `results.csv`

## 8. Robustness Evaluation

### 8.1 Objective

The robustness stage tested whether the Stage 2 watermarks remained recoverable after common image transformations. Each configuration was tested against the same six deterministic attack profiles, producing 18 evaluations.

### 8.2 Attacks

| Attack | Parameters | Description |
|---|---|---|
| Gaussian noise | sigma `10` | Adds normally distributed pixel noise |
| Salt-and-pepper noise | amount `0.01` | Inserts black and white impulse pixels |
| JPEG compression | quality `30` | Performs lossy JPEG encode/decode |
| Cropping | fraction `0.20` | Removes a centered area and resizes back |
| Brightness/contrast | brightness `10`, contrast `1.1` | Changes luminance and contrast |
| Scaling/resizing | scale `0.75` | Downscales and restores to `640x480` |

Randomized attacks use a fixed seed for reproducibility. Attack PSNR and SSIM compare the attacked watermarked image with the pre-attack watermarked image. Extraction metrics compare the recovered watermark with the original resized watermark.

### 8.3 Attack-level averages

| Attack | Average NC | Average extracted SSIM | Average attacked PSNR |
|---|---:|---:|---:|
| Gaussian noise | 0.988284 | 0.456067 | 28.3982 |
| Salt-and-pepper noise | 0.982682 | 0.375164 | 24.5477 |
| JPEG compression | 0.998124 | 0.782249 | 34.1597 |
| Cropping | 0.997784 | 0.881522 | 10.8310 |
| Brightness/contrast | 0.999442 | 0.922640 | 23.1153 |
| Scaling/resizing | 0.987294 | 0.536845 | 35.6320 |

Interpretation:

- Brightness/contrast was least damaging by extracted SSIM.
- Cropping retained high extracted SSIM, despite low attacked-image PSNR because the spatial content changed substantially.
- JPEG compression retained useful watermark structure.
- Gaussian and salt-and-pepper noise caused the largest extracted-SSIM reductions.
- Scaling/resizing damaged frequency information and reduced recovery quality.

### 8.4 Configuration-level averages

| Configuration | Attacks | Average NC | Average extracted SSIM | Average attacked PSNR |
|---|---:|---:|---:|---:|
| `golden_balance` | 6 | 0.991205 | 0.659008 | 26.1191 |
| `robustness_focus` | 6 | 0.994677 | 0.713902 | 26.1032 |
| `deep_level_alternative` | 6 | 0.990923 | 0.604332 | 26.1197 |

`robustness_focus` has the highest average NC and extracted SSIM. It also has the highest extracted SSIM for each of the six individual attacks in the current dataset:

| Attack | Best configuration by extracted SSIM |
|---|---|
| Gaussian noise | `robustness_focus` |
| Salt-and-pepper noise | `robustness_focus` |
| JPEG compression | `robustness_focus` |
| Cropping | `robustness_focus` |
| Brightness/contrast | `robustness_focus` |
| Scaling/resizing | `robustness_focus` |

This supports `db2`, Level 2, LL, alpha `0.10` as the strongest current image configuration for attacked recovery. It is evidence for the tested conditions, not a universal guarantee.

### 8.5 Robustness artifacts

The aggregate report is [robustness_results.csv](media/stage2_robustness/robustness_results.csv).

Separate attack outputs are stored under [media/stage2_robustness](media/stage2_robustness):

- [golden_balance](media/stage2_robustness/golden_balance)
- [robustness_focus](media/stage2_robustness/robustness_focus)
- [deep_level_alternative](media/stage2_robustness/deep_level_alternative)

For every attack, the configuration directory contains the attacked image, extracted watermark, and configuration-specific `robustness_results.csv`.

## 9. Overall Conclusions

### 9.1 Best host-image quality

`golden_balance` is the better choice when host-image imperceptibility is the primary requirement. Alpha `0.05` gives much higher host PSNR than alpha `0.10` while retaining strong un-attacked recovery.

### 9.2 Best attacked recovery

`robustness_focus` is the strongest current choice when post-attack recovery is more important than maximizing host PSNR:

- Wavelet: `db2`
- DWT level: `2`
- Subband: `LL`
- Alpha: `0.10`

It achieved the highest average post-attack NC and extracted SSIM and ranked first by extracted SSIM for every tested attack.

### 9.3 Level 3 assessment

`deep_level_alternative` shows that deeper decomposition can preserve high host-image quality. Its extracted SSIM was lower before attacks and its average post-attack extracted SSIM was the weakest, so it is a comparison point rather than the preferred robust configuration.

### 9.4 Subband assessment

The full search and focused configurations support LL as the most dependable band for this SVD implementation. Low-frequency embedding gives a stronger signal under the tested transformations, but high alpha values must still be controlled to avoid visible host distortion.

## 10. Reproduction

### 10.1 Environment

Required Python packages:

- NumPy
- OpenCV Python bindings
- PyWavelets

Example Windows setup:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install numpy opencv-python PyWavelets
```

### 10.2 Stage 1

```powershell
.\.venv\Scripts\python.exe optimization_sweep.py `
  --image eabc51c8a7c1ac63c554d2e37d60edc7.jpg `
  --watermark sample/watermark.png `
  --output media/image_watermark_tests/all_300_parameter_sweep_eabc_640x480.csv
```

The default working size is `640x480`. Add `--width` and `--height` to repeat the experiment at another size. `--quick_test` evaluates only one case and is a smoke test, not the full experiment.

### 10.3 Stage 2

```powershell
.\.venv\Scripts\python.exe stage2_recommended_configs.py
```

Use `--image`, `--watermark`, `--output`, `--width`, and `--height` to run an independent result set.

### 10.4 Robustness

```powershell
.\.venv\Scripts\python.exe evaluate_robustness.py
```

Use `--stage2-root`, `--watermark`, and `--output` to evaluate another Stage 2 result set.

## 11. Limitations and Future Work

1. Published image experiments use one host image and one watermark.
2. Extraction is non-blind and requires the original host image.
3. Each attack has one severity setting rather than a severity sweep.
4. Frame dropping and frame averaging were not tested because they are temporal video attacks.
5. Image robustness tests do not model MPEG encoding, frame-rate changes, packet loss, or audio handling.
6. The current video batch workflow retains a fixed `640x480` target and legacy Haar/LL removal behavior.
7. Attack PSNR/SSIM compares the attacked watermarked image with the pre-attack watermarked image, not with the original unwatermarked host.
8. High NC alone does not prove visual recovery quality.
9. Results may change with host content, watermark dimensions, codec behavior, or numerical precision.

### 11.1 Countermeasures implemented

The project has added controls to reduce several of these risks:

- Aspect-ratio-preserving video resize mode (`fit`) with centered letterboxing.
- Full-frame metric mode using `--metric-stride 1`.
- Minimum, maximum, and standard-deviation fields alongside average baseline metrics.
- Low, medium, and high video attack profiles.
- Source/output frame-count, duration, resolution, and frame-count-match fields.
- Four-source video evaluation, with the longer Earth sample split into three complete parts.
- Frame dropping, frame averaging, JPEG compression, and MPEG/H.264 compression in the video attack framework.

These controls improve experimental coverage and auditability, but they do not remove the need for more host images, watermarks, resolutions, codec settings, and attack severities.

### 11.2 Higher-resolution validation

A complete higher-resolution check was run on `sample/test2.mp4`:

| Item | Value |
|---|---|
| Source | `test2.mp4` |
| Source resolution | `1920x1080` |
| Target resolution | `1280x720` |
| Frames per configuration | `113` |
| Frame-count match | `True` for all configurations |
| Metric stride | `10` |
| Attack coverage | All 9 video attacks |
| Audio preservation | `True` |

The measured baselines were:

| Configuration | Host PSNR | Host SSIM | NC | Restored PSNR | Restored SSIM |
|---|---:|---:|---:|---:|---:|
| `golden_balance` | 47.168870 | 0.999539 | 0.998503 | 42.637084 | 0.984917 |
| `robustness_focus` | 40.007402 | 0.998769 | 0.995883 | 41.606258 | 0.984642 |
| `deep_level_alternative` | 47.142496 | 0.999541 | 0.998353 | 46.539120 | 0.999309 |

This confirms that the higher-resolution path is operational and preserves frame integrity. It is a validation run, not yet a replacement for repeating the entire image and multi-sample video study at `1280x720`.

Recommended next experiments:

- Repeat the 300-case grid across multiple host images and watermarks.
- Sweep attack severity instead of using one setting.
- Apply the selected configurations frame by frame to video.
- Add video-native resolution as a configurable option while retaining `640x480` as the default.
- Add frame dropping and frame averaging.
- Evaluate actual video compression and codec effects.
- Investigate blind extraction where the original host cannot be retained.

## 12. Final Result

The project progressed from a fixed-parameter watermarking prototype to a measured, multi-stage image evaluation. Stage 1 established parameter behavior across all 300 combinations. Stage 2 preserved three leading alternatives independently. Robustness testing then compared those alternatives under six controlled attacks.

For the current image evidence, the recommended default for robustness is:

**Wavelet `db2`, DWT Level `2`, Subband `LL`, Alpha `0.10`.**

When host-image imperceptibility is the stricter requirement, use:

**Wavelet `db2`, DWT Level `2`, Subband `LL`, Alpha `0.05`.**

## 14. Video Implementation and Evaluation

### 14.1 Video implementation scope

The video phase was implemented after the image experiments. It processes a video frame by frame using the same generalized DWT-SVD embedder and non-blind extraction logic used by the image workflow.

The new video pipeline supports:

- Configurable output width and height
- Configurable wavelet family
- DWT levels `1`, `2`, or `3`
- Subbands `LL`, `LH`, `HL`, and `HH`
- Configurable alpha
- Configurable SVD rank
- Frame-level metric sampling using `--metric-stride`
- Watermarked and restored video outputs
- Audio remuxing with `ffmpeg` when available
- Preview images for selected frames

The default video configuration is the robustness-focused image configuration:

| Parameter | Default |
|---|---|
| Wavelet | `db2` |
| DWT level | `2` |
| Subband | `LL` |
| Alpha | `0.10` |
| SVD rank | `128` |
| Output size | `640x480` |

The video implementation is separated into these files:

- `video_pipeline.py`: configurable frame processing, generalized removal, audio remuxing, and baseline metrics
- `video_attacks.py`: spatial, codec, and temporal video transformations
- `evaluate_video_attacks.py`: attack generation and sampled watermark recovery metrics
- `video_stage2_experiment.py`: runs all three Stage 2 configurations independently

### 14.2 Video processing sequence

For every source frame:

1. Read the source frame with OpenCV.
2. Resize it to the configured target dimensions.
3. Embed the watermark in the selected luminance DWT subband.
4. Write the watermarked frame to a temporary video-only stream.
5. Reconstruct a restored frame by subtracting the configured watermark contribution.
6. Write the restored frame to a second temporary stream.
7. On sampled frames, calculate host PSNR, host SSIM, watermark NC, restored PSNR, and restored SSIM.
8. Close the video streams.
9. Remux the original audio into the watermarked and restored outputs when `ffmpeg` is available.

The pipeline intentionally does not use `-shortest` during remuxing. This prevents a shorter audio stream from truncating the video stream. The validation run preserved all 115 source frames and the complete 3.83-second duration.

### 14.3 Video baseline input and integrity validation

The first complete video run used:

| Item | Value |
|---|---|
| Source | `sample/test_small.mp4` |
| Source resolution | `1920x1080` |
| Output resolution | `640x480` |
| Source/output frame rate | `30 fps` |
| Source/output frames | `115` |
| Source/output duration | `3.83 seconds` |
| Metric stride | Every 10th frame |
| Sampled metric frames | `12` |

The baseline output was validated for frame count, dimensions, duration, and audio preservation. No frame loss occurred in the baseline processing path.

### 14.4 Video Stage 2 baseline results

All three selected configurations were processed independently on the same video:

| Configuration | Wavelet | Level | Alpha | Host PSNR | Host SSIM | NC | Restored PSNR | Restored SSIM |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| `golden_balance` | `db2` | 2 | 0.05 | 45.120672 | 0.996753 | 0.995273 | 58.183962 | 0.999889 |
| `robustness_focus` | `db2` | 2 | 0.10 | 38.646294 | 0.992257 | 0.994539 | 56.416018 | 0.999831 |
| `deep_level_alternative` | `db4` | 3 | 0.10 | 44.759311 | 0.996358 | 0.994934 | 58.169924 | 0.999881 |

The video baseline reproduces the image-level trade-off:

- `golden_balance` provides the highest host PSNR and host SSIM among the three video runs.
- `robustness_focus` uses stronger embedding and therefore has lower host PSNR, but it is intended to survive degradation better.
- `deep_level_alternative` retains high host quality but uses a deeper decomposition.

### 14.5 Video attack framework

Nine attacks were applied to each watermarked video:

| Attack | Setting |
|---|---|
| Gaussian noise | sigma `10` on every frame |
| Salt-and-pepper noise | amount `0.01` on every frame |
| JPEG compression | quality `30` per frame |
| MPEG/H.264 compression | `libx264`, CRF `28` |
| Cropping | centered crop fraction `0.20`, restored to frame size |
| Brightness/contrast | brightness `10`, contrast `1.1` |
| Scaling/resizing | scale `0.75`, restored to frame size |
| Frame dropping | drops every 10th frame |
| Frame averaging | averages each frame with its previous frame |

The full evaluation produced 321 sampled attack rows. Most attacks retained 115 frames. Frame dropping produced 104 frames, as expected from removing every tenth frame.

### 14.6 Video attack averages

The following table averages the three Stage 2 configurations for each attack:

| Attack | Average NC | Average extracted SSIM |
|---|---:|---:|
| Gaussian noise | 0.984319 | 0.676369 |
| Salt-and-pepper noise | 0.983871 | 0.587757 |
| JPEG compression | 0.986315 | 0.789160 |
| MPEG/H.264 compression | 0.987423 | 0.760180 |
| Cropping | 0.976613 | 0.693430 |
| Brightness/contrast | 0.991674 | 0.795493 |
| Scaling/resizing | 0.981780 | 0.672597 |
| Frame dropping | 0.988086 | 0.785502 |
| Frame averaging | 0.989337 | 0.775111 |

Brightness/contrast had the strongest average extracted SSIM. Salt-and-pepper noise was the most damaging by average extracted SSIM. Compression, frame dropping, and frame averaging retained comparatively strong recovery in this short test video. Cropping had the lowest average NC because spatial content changed substantially.

### 14.7 Video configuration comparison

The sampled attack averages by configuration were:

| Configuration | Attack | Average NC | Average extracted SSIM |
|---|---|---:|---:|
| `golden_balance` | Gaussian noise | 0.984000 | 0.650668 |
| `golden_balance` | Salt-and-pepper | 0.985956 | 0.598738 |
| `golden_balance` | JPEG | 0.985026 | 0.775680 |
| `golden_balance` | MPEG/H.264 | 0.988209 | 0.753390 |
| `golden_balance` | Cropping | 0.974891 | 0.718695 |
| `golden_balance` | Brightness/contrast | 0.992337 | 0.821479 |
| `golden_balance` | Scaling | 0.977463 | 0.607507 |
| `golden_balance` | Frame dropping | 0.987966 | 0.772757 |
| `golden_balance` | Frame averaging | 0.989147 | 0.761803 |
| `robustness_focus` | Gaussian noise | 0.986133 | 0.696689 |
| `robustness_focus` | Salt-and-pepper | 0.986046 | 0.601897 |
| `robustness_focus` | JPEG | 0.989329 | 0.834149 |
| `robustness_focus` | MPEG/H.264 | 0.989550 | 0.788072 |
| `robustness_focus` | Cropping | 0.980398 | 0.729885 |
| `robustness_focus` | Brightness/contrast | 0.992091 | 0.820704 |
| `robustness_focus` | Scaling | 0.986057 | 0.744042 |
| `robustness_focus` | Frame dropping | 0.990454 | 0.826789 |
| `robustness_focus` | Frame averaging | 0.991481 | 0.807406 |
| `deep_level_alternative` | Gaussian noise | 0.982824 | 0.681751 |
| `deep_level_alternative` | Salt-and-pepper | 0.979612 | 0.562636 |
| `deep_level_alternative` | JPEG | 0.984591 | 0.757651 |
| `deep_level_alternative` | MPEG/H.264 | 0.984511 | 0.739078 |
| `deep_level_alternative` | Cropping | 0.974550 | 0.631709 |
| `deep_level_alternative` | Brightness/contrast | 0.990595 | 0.744297 |
| `deep_level_alternative` | Scaling | 0.981819 | 0.666243 |
| `deep_level_alternative` | Frame dropping | 0.985838 | 0.756959 |
| `deep_level_alternative` | Frame averaging | 0.987384 | 0.756123 |

`robustness_focus` has the strongest recovered watermark SSIM for most attack classes and is the best overall candidate for the next video experiments. Its main advantage is visible under JPEG, MPEG/H.264, scaling, frame dropping, and frame averaging.

### 14.8 Video result artifacts

The complete video result tree is [media/video_stage2](media/video_stage2):

- `video_stage2_summary.csv`: one baseline row per Stage 2 configuration
- `video_robustness_summary.csv`: all sampled video attack metrics
- One directory per configuration
- Each configuration directory contains `watermarked.mp4`, `restored.mp4`, `video_metrics.csv`, previews, and an `attacks` directory
- Each attack directory contains the attacked video, an extracted watermark preview, and the aggregate attack CSV

The first baseline validation is in [media/video_baseline](media/video_baseline). The independent configurable pipeline can also be run directly with `video_pipeline.py`.

### 14.9 Video reproduction commands

Run one configurable video baseline:

```powershell
.\.venv\Scripts\python.exe video_pipeline.py `
  --video sample/test_small.mp4 `
  --watermark sample/watermark.png `
  --output-watermarked media/video_baseline/watermarked.mp4 `
  --output-restored media/video_baseline/restored.mp4 `
  --report media/video_baseline/video_metrics.csv `
  --preview-dir media/video_baseline/previews
```

Run all three Stage 2 configurations and all nine video attacks:

```powershell
.\.venv\Scripts\python.exe video_stage2_experiment.py `
  --video sample/test_small.mp4 `
  --watermark sample/watermark.png `
  --output media/video_stage2 `
  --width 640 `
  --height 480 `
  --metric-stride 10
```

To use a different working resolution, change `--width` and `--height`. To calculate metrics more frequently, lower `--metric-stride` to `1`, at the cost of additional processing time.

### 14.10 Video limitations

The current video run is a complete baseline and attack evaluation, but the evidence remains limited:

1. It uses one short video, `sample/test_small.mp4`, with 115 frames.
2. It uses one output size, `640x480`, although the pipeline is configurable.
3. The video attack settings use one severity each.
4. Frame dropping changes the frame count, so its temporal alignment is evaluated using a source-frame mapping rather than one-to-one frame identity.
5. MPEG/H.264 compression requires `ffmpeg` and produces a video-only attacked stream.
6. Audio is preserved in baseline watermarked/restored outputs when `ffmpeg` is available; attack streams are evaluated as video streams.
7. More videos, resolutions, codec settings, attack severities, and combined temporal/spatial attacks are still needed for general conclusions.

## 15. Multi-Sample Video Evaluation

### 15.1 Scope

The video workflow was expanded from one short sample to all four MP4 samples present in the `sample` directory:

| Source sample | Original frames | Original resolution | Duration |
|---|---:|---|---:|
| `earth_no_audio.mp4` | 901 | `1280x720` | 30.03 seconds |
| `milky.mp4` | 221 | `1280x720` | 7.37 seconds |
| `test2.mp4` | 113 | `1920x1080` | 3.77 seconds |
| `test_small2.mp4` | 68 | `1920x1080` | 2.27 seconds |

The Earth video was split into three independently processable parts because it was substantially longer than the other samples. The generated parts contained 550, 300, and 51 frames, totaling all 901 source frames:

| Processing unit | Frames | Resolution | Duration |
|---|---:|---|---:|
| `earth_part_00.mp4` | 550 | `1280x720` | 18.33 seconds |
| `earth_part_01.mp4` | 300 | `1280x720` | 10.00 seconds |
| `earth_part_02.mp4` | 51 | `1280x720` | 1.70 seconds |

All six processing units were resized to `640x480` and evaluated with all three Stage 2 configurations. Every configuration received the same nine video attacks.

### 15.2 Coverage

The complete multi-sample run contains:

- 6 processing units
- 3 configurations per unit
- 18 baseline configuration runs
- 9 attacks per configuration
- 3,528 sampled attack metric rows

The attack row count is larger for longer videos because metrics are sampled every 10th frame. Frame dropping produces fewer output frames and therefore fewer sampled rows.

### 15.3 Multi-sample baseline averages

These values average the six processing units for each configuration:

| Configuration | Units | Average host PSNR | Average host SSIM | Average NC | Average restored SSIM |
|---|---:|---:|---:|---:|---:|
| `golden_balance` | 6 | 45.616988 | 0.993403 | 0.999267 | 0.998602 |
| `robustness_focus` | 6 | 38.792024 | 0.984303 | 0.998231 | 0.998563 |
| `deep_level_alternative` | 6 | 45.142475 | 0.992760 | 0.999126 | 0.998597 |

The multi-sample averages preserve the Stage 2 trade-off observed earlier:

- `golden_balance` provides the highest average host PSNR and host SSIM.
- `robustness_focus` intentionally accepts lower host quality for stronger attacked recovery.
- `deep_level_alternative` retains high host quality but remains the deeper-level alternative.

### 15.4 Multi-sample attack averages

The following results average all available sampled rows across six processing units and three configurations:

| Attack | Rows | Average NC | Average extracted SSIM |
|---|---:|---:|---:|
| Gaussian noise | 396 | 0.970979 | 0.385844 |
| Salt-and-pepper noise | 396 | 0.986344 | 0.487649 |
| JPEG compression | 396 | 0.985275 | 0.643740 |
| MPEG/H.264 compression | 396 | 0.993930 | 0.708049 |
| Cropping | 396 | 0.994983 | 0.808611 |
| Brightness/contrast | 396 | 0.996272 | 0.885262 |
| Scaling/resizing | 396 | 0.978251 | 0.569945 |
| Frame dropping | 360 | 0.983070 | 0.618714 |
| Frame averaging | 396 | 0.981306 | 0.603104 |

The larger multi-sample study shows that the most difficult attack in this dataset is Gaussian noise, followed by scaling/resizing and salt-and-pepper noise. Brightness/contrast remains the least damaging by extracted SSIM. MPEG/H.264 compression performs better than the pixel-noise attacks under the tested settings.

### 15.5 Multi-sample configuration averages after attacks

Across all six processing units and nine attacks, the configuration-level averages were:

| Configuration | Attack rows | Average NC | Average extracted SSIM |
|---|---:|---:|---:|
| `golden_balance` | 1,176 | 0.982956 | 0.615442 |
| `robustness_focus` | 1,176 | 0.991774 | 0.707780 |
| `deep_level_alternative` | 1,176 | 0.982151 | 0.580903 |

The result strengthens the selection of `robustness_focus` for video use. It has the highest average NC and extracted SSIM across all samples, parts, and attack types. The ranking is based on a larger population than the original one-video study, although it still depends on the selected videos and attack settings.

### 15.6 Multi-sample artifacts and reproduction

All multi-sample outputs are stored under [media/video_all_samples](media/video_all_samples):

- `inputs/`: copied source samples and split Earth parts
- `results/<sample_unit>/`: separate three-configuration results for each unit
- `reports/all_video_stage2_baselines.csv`: 18 baseline rows
- `reports/all_video_attack_results.csv`: 3,528 sampled attack rows

The aggregation script is `aggregate_video_samples.py`. The processing commands were:

```powershell
.\.venv\Scripts\python.exe video_stage2_experiment.py `
  --video <sample-or-earth-part> `
  --watermark sample/watermark.png `
  --output <separate-output-directory> `
  --width 640 `
  --height 480 `
  --metric-stride 10
```

After all processing units completed:

```powershell
.\.venv\Scripts\python.exe aggregate_video_samples.py `
  --root media/video_all_samples
```

No sample was substituted for another: the three ordinary MP4 samples were processed intact, and the entire 901-frame Earth source was processed through its three parts.

## 13. Extended Image-Only Robustness Testing

The original robustness stage used one severity level for each attack. The next image-compatible step was completed without introducing video-only behavior: multiple severities were tested for every existing image attack, and several attacks were applied sequentially.

### 13.1 Severity design

Three severity levels were evaluated for each of the six image attacks:

| Attack | Low | Medium | High |
|---|---|---|---|
| Gaussian noise | sigma `5` | sigma `10` | sigma `20` |
| Salt-and-pepper noise | amount `0.005` | amount `0.01` | amount `0.03` |
| JPEG compression | quality `90` | quality `50` | quality `30` |
| Cropping | fraction `0.10` | fraction `0.20` | fraction `0.30` |
| Brightness/contrast | brightness `5`, contrast `1.05` | brightness `10`, contrast `1.1` | brightness `20`, contrast `1.2` |
| Scaling/resizing | scale `0.90` | scale `0.75` | scale `0.50` |

The severity run contains 54 evaluations:

$$6 \text{ attacks} \times 3 \text{ severities} \times 3 \text{ configurations} = 54$$

The full data is in [severity_results.csv](media/stage2_extended_robustness/severity_results.csv). Per-configuration images and extracted watermarks are under [media/stage2_extended_robustness/severity_levels](media/stage2_extended_robustness/severity_levels).

### 13.2 Average extracted SSIM by severity

The following values average the three Stage 2 configurations for each attack and severity:

| Attack | Low | Medium | High |
|---|---:|---:|---:|
| Gaussian noise | 0.731970 | 0.456067 | 0.272529 |
| Salt-and-pepper noise | 0.426266 | 0.375164 | 0.367828 |
| JPEG compression | 0.947995 | 0.858035 | 0.782249 |
| Cropping | 0.887889 | 0.881522 | 0.930661 |
| Brightness/contrast | 0.921246 | 0.922640 | 0.923917 |
| Scaling/resizing | 0.568555 | 0.536845 | 0.507403 |

The severity results show several important behaviors:

- Gaussian noise has a clear monotonic degradation as sigma increases.
- JPEG quality reduction also produces a clear gradual decline.
- Scaling becomes progressively more damaging as the downscale becomes stronger.
- Brightness/contrast changes remain comparatively stable across the tested range.
- Salt-and-pepper noise is already highly destructive at low severity; the averages do not decline monotonically because impulse placement and clipping affect the recovered structure.
- Cropping remains relatively strong because the implementation crops centrally and resizes the remaining image back to the expected dimensions; its high-severity result should therefore be interpreted as a property of this specific crop-and-resize procedure, not as universal crop immunity.

### 13.3 Combined attack sequences

Four sequential attack chains were evaluated for every Stage 2 configuration:

| Sequence | Operations in order |
|---|---|
| `compression_resize` | JPEG quality `50` -> scale `0.75` |
| `noise_compression` | Gaussian sigma `10` -> JPEG quality `50` |
| `crop_brightness` | Crop fraction `0.20` -> brightness `10`, contrast `1.1` |
| `noise_resize_compression` | Gaussian sigma `10` -> scale `0.75` -> JPEG quality `50` |

This produced 12 combined evaluations:

$$4 \text{ sequences} \times 3 \text{ configurations} = 12$$

The complete data is in [combined_attack_results.csv](media/stage2_extended_robustness/combined_attack_results.csv). Per-configuration artifacts are under [media/stage2_extended_robustness/combined_attacks](media/stage2_extended_robustness/combined_attacks).

### 13.4 Combined-sequence averages

| Sequence | Average NC | Average extracted SSIM | Average attacked PSNR |
|---|---:|---:|---:|
| Compression -> resize | 0.987166 | 0.545683 | 34.0122 |
| Noise -> compression | 0.985472 | 0.417119 | 32.9974 |
| Crop -> brightness | 0.998562 | 0.901236 | 10.0643 |
| Noise -> resize -> compression | 0.981507 | 0.514670 | 32.7055 |

Combined attacks are more representative of a processing pipeline than isolated attacks. The results indicate:

- Noise followed by compression is more damaging than compression alone.
- Adding resizing to noise and compression creates the lowest average NC among the combined sequences.
- Crop followed by brightness preserves high watermark structure, although the host-image PSNR is low because cropping changes the spatial content.
- The strongest combined degradation in this set is the three-step noise, resize, and compression sequence.

### 13.5 Extended-test conclusion

The extended image tests reinforce the earlier Stage 2 conclusion: `robustness_focus` (`db2`, Level 2, LL, alpha `0.10`) is the configuration to carry forward when attacked recovery is the primary objective. The severity and combined tests also show that robustness is attack-specific. Noise, downscaling, and their combinations remain substantially harder than brightness/contrast changes or moderate cropping.

These extended tests are still image-only. They do not simulate frame timing, frame loss, temporal averaging, MPEG motion estimation, or audio/video synchronization.

## 14. Internet-Sourced Dataset Expansion

To reduce dependence on the original local samples, an additional public dataset was prepared under [media/internet_samples](media/internet_samples). Exact URLs and generated-variant metadata are recorded in [dataset_manifest.csv](media/internet_samples/dataset_manifest.csv).

### 14.1 Public video sources and controlled variants

Two publicly hosted W3C video samples were downloaded:

- `sintel_trailer.mp4`
- `bunny_trailer.mp4`

Each source was converted into a controlled codec matrix:

| Dimension | Values |
|---|---|
| Codec | H.264, H.265, MPEG-4 Part 2 |
| Target bitrate | `500k`, `1500k`, `3000k` |
| Frame rate | `15 FPS`, `30 FPS` |
| File variants | 36 total |

Two HLS streaming packages were also generated using H.264, `1500k`, 30 FPS, two-second segments, and a fixed GOP structure. The generated variants are controlled transformations of the downloaded sources, not independent source videos.

All 36 file variants passed `ffprobe` validation, and both HLS playlists were generated successfully.

### 14.2 Additional image sources

The expanded image set contains two public host images and two watermark images:

| Role | Asset |
|---|---|
| Host | `fronalpstock_big.jpg` |
| Host | `transparency_demo.png` |
| Watermark | `javascript_logo.png` |
| Watermark | `project_watermark.png` |

The public URLs are recorded in the dataset manifest. License and attribution information for externally sourced assets should be reviewed before redistributing the files or using them outside this experiment.

### 14.3 Internet-image Stage 1 evaluation

All four host/watermark pairings were evaluated using the complete 300-combination Stage 1 grid at `640x480`:

$$4 \text{ pairings} \times 300 \text{ combinations} = 1200 \text{ experiments}$$

The per-pairing reports are under [media/internet_image_results](media/internet_image_results), with the run summary in [internet_image_experiment_summary.csv](media/internet_image_results/internet_image_experiment_summary.csv).

Each pairing produced exactly 300 rows. The strongest quality-filtered rows using host PSNR at least `35 dB` and host SSIM at least `0.98` were:

| Host | Watermark | Wavelet | Level | Subband | Alpha | Host PSNR | Host SSIM | NC | Extracted SSIM |
|---|---|---|---:|---|---:|---:|---:|---:|---:|
| Fronalpstock | JavaScript logo | `sym4` | 3 | LH | 0.15 | 38.0819 | 0.987437 | 0.998370 | 0.956213 |
| Fronalpstock | Project watermark | `db4` | 3 | HH | 0.20 | 39.1108 | 0.982462 | 0.999987 | 0.959380 |
| Transparency demo | JavaScript logo | `sym4` | 1 | HL | 0.05 | 37.3536 | 0.980435 | 0.998342 | 0.949880 |
| Transparency demo | Project watermark | `sym4` | 3 | HH | 0.10 | 42.5789 | 0.985444 | 0.999802 | 0.977047 |

These results are important because the best quality-filtered band is not always `LL`, unlike the earlier single-image study. Host and watermark content affect the best DWT location and embedding strength. The robustness-focused `db2`/Level 2/LL/alpha `0.10` configuration remains the default candidate for cross-dataset comparisons, but these results demonstrate why additional hosts and watermarks are necessary.

### 14.4 Next use of the expanded video dataset

The 36 codec variants and 2 HLS packages are prepared for the next video experiment:

1. Watermark representative variants from every codec, bitrate, and frame-rate class.
2. Measure baseline host and extracted-watermark metrics.
3. Compare file-based encoding against HLS segment reconstruction.
4. Apply the nine video attacks to selected variants rather than only to the original sources.
5. Report results grouped by codec, bitrate, frame rate, and streaming profile.

This directly addresses codec dependence, bitrate sensitivity, frame-rate sensitivity, and streaming segmentation effects.

### 14.5 Internet-video variant results

The 36 file variants were processed with `db2`, Level 2, LL, alpha `0.10`, at `640x480` using aspect-ratio-preserving fit mode. The aggregate reports contain:

- 36 baseline rows
- 30,672 sampled attack rows
- 9 attacks per variant

Average baseline quality by codec was:

| Codec | Variants | Average host PSNR | Average host SSIM | Average NC |
|---|---:|---:|---:|---:|
| H.264 | 12 | 43.064934 | 0.991894 | 0.992484 |
| H.265 | 12 | 42.859895 | 0.991652 | 0.992377 |
| MPEG-4 | 12 | 42.570387 | 0.991667 | 0.993498 |

Across all file variants and attacks, average extracted SSIM by attack was:

| Attack | Average NC | Average extracted SSIM |
|---|---:|---:|
| Cropping | 0.943503 | 0.652224 |
| Brightness/contrast | 0.964902 | 0.575489 |
| Frame averaging | 0.951414 | 0.563124 |
| Gaussian noise | 0.953363 | 0.549763 |
| Scaling/resizing | 0.949002 | 0.547403 |
| MPEG compression | 0.949214 | 0.547357 |
| JPEG compression | 0.947449 | 0.547303 |
| Salt-and-pepper noise | 0.972173 | 0.547091 |
| Frame dropping | 0.947317 | 0.544006 |

The complete file-variant reports are [internet_video_variant_baselines.csv](media/internet_video_results/reports/internet_video_variant_baselines.csv) and [internet_video_variant_attacks.csv](media/internet_video_results/reports/internet_video_variant_attacks.csv).

### 14.6 HLS streaming results

Both two-second HLS packages were reconstructed into MP4 streams and evaluated with the same three configurations and nine attacks:

- HLS streams: 2
- Baseline rows: 6
- Attack rows: 6,807

Average HLS baseline quality by configuration was:

| Configuration | Rows | Average host PSNR | Average host SSIM | Average NC |
|---|---:|---:|---:|---:|
| `golden_balance` | 2 | 49.571502 | 0.998170 | 0.994862 |
| `robustness_focus` | 2 | 43.124896 | 0.994614 | 0.992666 |
| `deep_level_alternative` | 2 | 49.505634 | 0.997900 | 0.993434 |

Average HLS attack recovery was:

| Attack | Average NC | Average extracted SSIM |
|---|---:|---:|
| Cropping | 0.928277 | 0.603068 |
| Brightness/contrast | 0.961930 | 0.517766 |
| Gaussian noise | 0.950394 | 0.513371 |
| Salt-and-pepper noise | 0.966806 | 0.505462 |
| Frame averaging | 0.936078 | 0.499566 |
| JPEG compression | 0.944586 | 0.497638 |
| MPEG compression | 0.946232 | 0.497479 |
| Scaling/resizing | 0.930056 | 0.485265 |
| Frame dropping | 0.930140 | 0.483961 |

The HLS output is under [media/internet_video_results/hls](media/internet_video_results/hls). Compared with the file-variant matrix, reconstructed HLS streams show lower average extracted SSIM for most attacks. This indicates that segmentation and stream reconstruction introduce additional degradation beyond the nominal codec and bitrate settings. The result supports treating streaming delivery as a separate evaluation condition rather than assuming file-based codec results transfer directly.
