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
