# Complete Video Watermarking Report

## 1. Report Scope

This document records the complete video-watermarking work completed in the project. It covers:

- The configurable frame-by-frame DWT-SVD video pipeline.
- Three selected Stage 2 watermark configurations.
- Baseline processing and restoration.
- Nine video attacks, including spatial, noise, codec, and temporal attacks.
- Single-video validation.
- Processing of all four local MP4 samples, including the split long Earth sample.
- Public internet-sourced video samples.
- Codec, bitrate, and frame-rate variants.
- HLS streaming reconstruction and evaluation.
- Source/output integrity checks, audio handling, metrics, limitations, and future work.

The image experiments are documented separately in [comprehensive_watermarking_report.md](comprehensive_watermarking_report.md). This report focuses only on video processing and video-related outputs.

## 2. Final Video Configuration

The primary robustness-focused configuration used for the video studies is:

| Parameter | Value |
|---|---|
| Wavelet | `db2` |
| DWT level | `2` |
| Subband | `LL` |
| Alpha | `0.10` |
| SVD rank | `128` |
| Default output size | `640x480` |
| Default resize mode | `stretch` for compatibility, `fit` for aspect-ratio preservation |
| Default metric stride | `10` frames |

The two other Stage 2 configurations were also evaluated:

| Name | Wavelet | Level | Subband | Alpha | Intended use |
|---|---|---:|---|---:|---|
| `golden_balance` | `db2` | 2 | LL | 0.05 | Better host-image imperceptibility |
| `robustness_focus` | `db2` | 2 | LL | 0.10 | Stronger attacked recovery |
| `deep_level_alternative` | `db4` | 3 | LL | 0.10 | Deeper decomposition comparison |

## 3. Video Watermarking Algorithm

### 3.1 Frame preparation

For each input frame:

1. Read the source frame with OpenCV.
2. Resize it to the configured target dimensions.
3. Either stretch it to the target rectangle or preserve aspect ratio with centered letterboxing using `--resize-mode fit`.
4. Convert BGR to YCrCb.
5. Use only the luminance `Y` channel for embedding.
6. Preserve `Cr` and `Cb` for recombination after reconstruction.

### 3.2 Wavelet decomposition

The luminance channel is decomposed using a two-dimensional multilevel DWT. The supported wavelets are:

- `haar`
- `db2`
- `db4`
- `sym2`
- `sym4`

The supported coefficient bands are:

- `LL`: low-frequency approximation
- `LH`: directional detail
- `HL`: directional detail
- `HH`: diagonal detail

The selected wavelet, level, and band must be identical during embedding and extraction.

### 3.3 SVD embedding

The watermark is converted to grayscale and resized to the selected DWT subband dimensions. SVD is applied to the host subband and watermark:

$$A = U_A S_A V_A^T$$

$$W = U_W S_W V_W^T$$

The singular values are modified as:

$$S_{modified} = S_A + \alpha S_W$$

The modified subband is inserted into the DWT coefficient structure. Inverse DWT reconstructs the luminance channel. The modified luminance and original chrominance channels are converted back to BGR.

### 3.4 Extraction and restoration

The system uses non-blind extraction. The original host frame is available during extraction. The original and watermarked frames are decomposed using the same parameters, and their singular values are compared:

$$S_{recovered} = \frac{S_{watermarked} - S_{original}}{\alpha}$$

The recovered values are combined with the watermark SVD bases to reconstruct the watermark estimate.

Restoration subtracts the estimated watermark contribution from the watermarked subband and applies the inverse DWT to produce a restored frame.

## 4. Implementation Files

| File | Role |
|---|---|
| `video_pipeline.py` | Configurable video embedding, restoration, frame metrics, resize handling, and audio remuxing |
| `video_attacks.py` | Video attack functions and low/medium/high profiles |
| `evaluate_video_attacks.py` | Attack generation and sampled frame-level recovery metrics |
| `video_stage2_experiment.py` | Runs all three Stage 2 configurations for a video |
| `aggregate_video_samples.py` | Combines independent sample reports |
| `evaluate_internet_video_variants.py` | Runs the matrix over public codec/bitrate/frame-rate variants |
| `prepare_internet_dataset.py` | Downloads and prepares public video/image data and controlled variants |
| `metrics.py` | Shared PSNR, SSIM, and normalized-correlation metrics |
| `run_video_watermark.py` | Core frame embedder and randomized SVD helper |
| `remove_watermark.py` | Earlier legacy one-level Haar/LL removal helper |

## 5. Metrics and Reporting

### 5.1 Host-image metrics

- **Watermarked PSNR:** compares original processed luminance with watermarked luminance.
- **Watermarked SSIM:** measures structural change to the host frame.
- **Watermarked NC:** compares the original and extracted watermark.

### 5.2 Restoration metrics

- **Restored PSNR:** compares original processed luminance with restored luminance.
- **Restored SSIM:** measures structural similarity after removing the watermark.

### 5.3 Attack metrics

For attacked videos:

- `attacked_psnr_db` compares the attacked frame with the pre-attack watermarked frame.
- `attacked_ssim` compares the attacked frame with the pre-attack watermarked frame.
- `watermark_nc` compares the extracted watermark with the original watermark.
- `extracted_psnr_db` and `extracted_ssim` measure recovered watermark quality.

Attack metrics are sampled at `metric_stride`. Use `--metric-stride 1` to measure every frame.

The baseline report also records:

- Source frame count
- Processed frame count
- Source and target resolution
- Source and output duration
- FPS
- Frame-count match
- Audio preservation status
- Mean, minimum, maximum, and standard deviation for baseline metrics

## 6. Video Attack Framework

Nine attacks were implemented.

| Attack | Medium profile |
|---|---|
| Gaussian noise | sigma `10` |
| Salt-and-pepper noise | amount `0.01` |
| JPEG compression | quality `50` in configurable profiles; earlier baseline used quality `30` |
| MPEG/H.264 compression | CRF `28` |
| Cropping | centered crop fraction `0.20`, resized back to frame size |
| Brightness/contrast | brightness `10`, contrast `1.1` |
| Scaling/resizing | scale `0.75`, resized back to frame size |
| Frame dropping | every tenth frame |
| Frame averaging | current frame averaged with previous frame |

Three profiles are available:

- `low`: lighter noise, higher codec quality, smaller crop, mild scaling, fewer dropped frames.
- `medium`: default profile used for the primary video reports.
- `high`: stronger noise, lower codec quality, larger crop, stronger scaling, and more frequent frame dropping.

The evaluator can be run with:

```powershell
.\.venv\Scripts\python.exe evaluate_video_attacks.py `
  --source <source-video> `
  --watermarked <watermarked-video> `
  --watermark <watermark-image> `
  --output <attack-output-directory> `
  --attack-profile high `
  --metric-stride 1
```

## 7. Initial Single-Video Validation

The first full video validation used `sample/test_small.mp4`:

| Property | Value |
|---|---|
| Original resolution | `1920x1080` |
| Output resolution | `640x480` |
| FPS | `30` |
| Frames | `115` |
| Duration | `3.83 seconds` |
| Configuration count | 3 |
| Attack count | 9 |
| Sampled attack rows | 321 |
| Audio preservation | Successful |

Baseline results:

| Configuration | Host PSNR | Host SSIM | NC | Restored PSNR | Restored SSIM |
|---|---:|---:|---:|---:|---:|
| `golden_balance` | 45.120672 | 0.996753 | 0.995273 | 58.183962 | 0.999889 |
| `robustness_focus` | 38.646294 | 0.992257 | 0.994539 | 56.416018 | 0.999831 |
| `deep_level_alternative` | 44.759311 | 0.996358 | 0.994934 | 58.169924 | 0.999881 |

Attack averages across the three configurations:

| Attack | Average NC | Average extracted SSIM |
|---|---:|---:|
| Brightness/contrast | 0.991674 | 0.795493 |
| JPEG compression | 0.986315 | 0.789160 |
| Frame dropping | 0.988086 | 0.785502 |
| Frame averaging | 0.989337 | 0.775111 |
| MPEG compression | 0.987423 | 0.760180 |
| Cropping | 0.976613 | 0.693430 |
| Gaussian noise | 0.984319 | 0.676369 |
| Scaling/resizing | 0.981780 | 0.672597 |
| Salt-and-pepper noise | 0.983871 | 0.587757 |

## 8. All Four Local MP4 Samples

The local sample set contained four MP4 files:

| Source | Frames | Resolution | Duration |
|---|---:|---|---:|
| `earth_no_audio.mp4` | 901 | `1280x720` | 30.03 seconds |
| `milky.mp4` | 221 | `1280x720` | 7.37 seconds |
| `test2.mp4` | 113 | `1920x1080` | 3.77 seconds |
| `test_small2.mp4` | 68 | `1920x1080` | 2.27 seconds |

The Earth video was split into three processing units because it was longer:

| Unit | Frames | Duration |
|---|---:|---:|
| `earth_part_00.mp4` | 550 | 18.33 seconds |
| `earth_part_01.mp4` | 300 | 10.00 seconds |
| `earth_part_02.mp4` | 51 | 1.70 seconds |
| **Total** | **901** | **30.03 seconds** |

All six processing units were evaluated at `640x480` with all three configurations and all nine attacks.

Coverage:

- 6 processing units
- 18 baseline configuration runs
- 3,528 sampled attack rows
- 9 attacks per configuration

### 8.1 Multi-sample baseline averages

| Configuration | Units | Average host PSNR | Average host SSIM | Average NC | Average restored SSIM |
|---|---:|---:|---:|---:|---:|
| `golden_balance` | 6 | 45.616988 | 0.993403 | 0.999267 | 0.998602 |
| `robustness_focus` | 6 | 38.792024 | 0.984303 | 0.998231 | 0.998563 |
| `deep_level_alternative` | 6 | 45.142475 | 0.992760 | 0.999126 | 0.998597 |

### 8.2 Multi-sample attack averages

| Attack | Average NC | Average extracted SSIM |
|---|---:|---:|
| Brightness/contrast | 0.996272 | 0.885262 |
| Cropping | 0.994983 | 0.808611 |
| MPEG/H.264 compression | 0.993930 | 0.708049 |
| JPEG compression | 0.985275 | 0.643740 |
| Frame dropping | 0.983070 | 0.618714 |
| Frame averaging | 0.981306 | 0.603104 |
| Scaling/resizing | 0.978251 | 0.569945 |
| Salt-and-pepper noise | 0.986344 | 0.487649 |
| Gaussian noise | 0.970979 | 0.385844 |

## 9. Aspect-Ratio and Higher-Resolution Validation

The original pipeline used fixed `640x480` output dimensions. Two controls were added:

- `--resize-mode stretch`: compatibility mode that fills the target rectangle.
- `--resize-mode fit`: preserves source aspect ratio and centers the resized frame with letterboxing.

A complete `1280x720` validation was run on `sample/test2.mp4` using `fit` mode:

| Property | Value |
|---|---|
| Source | `test2.mp4` |
| Source resolution | `1920x1080` |
| Target resolution | `1280x720` |
| Frames per configuration | `113` |
| Frame-count match | `True` for all configurations |
| Metric stride | `10` |
| Attack coverage | All 9 attacks |
| Audio preservation | `True` |

Results:

| Configuration | Host PSNR | Host SSIM | NC | Restored PSNR | Restored SSIM |
|---|---:|---:|---:|---:|---:|
| `golden_balance` | 47.168870 | 0.999539 | 0.998503 | 42.637084 | 0.984917 |
| `robustness_focus` | 40.007402 | 0.998769 | 0.995883 | 41.606258 | 0.984642 |
| `deep_level_alternative` | 47.142496 | 0.999541 | 0.998353 | 46.539120 | 0.999309 |

This validates the higher-resolution path but does not replace the complete multi-sample `640x480` study.

## 10. Public Internet Video Dataset

To test codec and delivery dependence, two public W3C videos were downloaded:

- `sintel_trailer.mp4`
- `bunny_trailer.mp4`

The exact URLs and generated conditions are stored in [dataset_manifest.csv](media/internet_samples/dataset_manifest.csv).

### 10.1 Controlled codec matrix

Each source was converted into:

| Dimension | Values |
|---|---|
| Codec | H.264, H.265, MPEG-4 Part 2 |
| Bitrate | `500k`, `1500k`, `3000k` |
| Frame rate | `15 FPS`, `30 FPS` |
| Total file variants | 36 |

All 36 variants passed `ffprobe` validation.

### 10.2 Image assets

The internet dataset also contains:

- `fronalpstock_big.jpg` host image
- `transparency_demo.png` host image
- `javascript_logo.png` watermark
- `project_watermark.png` watermark

All four host/watermark pairings were evaluated with the full 300-combination image grid, producing 1,200 new image experiments. Those results are outside this video report but are recorded in [media/internet_image_results](media/internet_image_results).

## 11. Internet Video Variant Evaluation

All 36 codec variants were watermarked with:

- `db2`
- Level `2`
- Subband `LL`
- Alpha `0.10`
- SVD rank `128`
- Target size `640x480`
- Aspect-ratio mode `fit`
- Metric stride `10`

Coverage:

- 36 baseline rows
- 30,672 sampled attack rows
- 9 attacks per variant

### 11.1 Baseline averages by codec

| Codec | Variants | Average host PSNR | Average host SSIM | Average NC |
|---|---:|---:|---:|---:|
| H.264 | 12 | 43.064934 | 0.991894 | 0.992484 |
| H.265 | 12 | 42.859895 | 0.991652 | 0.992377 |
| MPEG-4 | 12 | 42.570387 | 0.991667 | 0.993498 |

### 11.2 Attack averages across all variants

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

The file-variant aggregate reports are:

- [internet_video_variant_baselines.csv](media/internet_video_results/reports/internet_video_variant_baselines.csv)
- [internet_video_variant_attacks.csv](media/internet_video_results/reports/internet_video_variant_attacks.csv)

## 12. HLS Streaming Evaluation

HLS packages were generated with H.264, `1500k`, 30 FPS, two-second segments, and a fixed GOP structure. Both playlists were reconstructed into MP4 streams and evaluated with all three configurations and all nine attacks.

Coverage:

- 2 reconstructed HLS streams
- 6 baseline rows
- 6,807 attack rows

### 12.1 HLS baseline averages

| Configuration | Rows | Average host PSNR | Average host SSIM | Average NC |
|---|---:|---:|---:|---:|
| `golden_balance` | 2 | 49.571502 | 0.998170 | 0.994862 |
| `robustness_focus` | 2 | 43.124896 | 0.994614 | 0.992666 |
| `deep_level_alternative` | 2 | 49.505634 | 0.997900 | 0.993434 |

### 12.2 HLS attack averages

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

HLS results are stored under [media/internet_video_results/hls](media/internet_video_results/hls). HLS reconstruction generally produced lower extracted SSIM than the file-variant matrix, showing that streaming segmentation is a separate degradation condition.

## 13. Output Reports and Artifacts

### Local single-video reports

- [video_stage2_summary.csv](media/video_stage2/video_stage2_summary.csv)
- [video_robustness_summary.csv](media/video_stage2/video_robustness_summary.csv)
- [media/video_stage2](media/video_stage2)

### Local multi-sample reports

- [all_video_stage2_baselines.csv](media/video_all_samples/reports/all_video_stage2_baselines.csv)
- [all_video_attack_results.csv](media/video_all_samples/reports/all_video_attack_results.csv)
- [media/video_all_samples](media/video_all_samples)

### Internet dataset and reports

- [dataset_manifest.csv](media/internet_samples/dataset_manifest.csv)
- [internet_video_variant_baselines.csv](media/internet_video_results/reports/internet_video_variant_baselines.csv)
- [internet_video_variant_attacks.csv](media/internet_video_results/reports/internet_video_variant_attacks.csv)
- [media/internet_image_results](media/internet_image_results)
- [media/internet_video_results](media/internet_video_results)

### Higher-resolution and mitigation checks

- [video_1280x720_check](media/video_1280x720_check)
- [limitations_fit_check](media/limitations_fit_check)
- [limitations_low_attack_check](media/limitations_low_attack_check)

## 14. Reproduction Commands

### Single video

```powershell
.\.venv\Scripts\python.exe video_pipeline.py `
  --video sample/test2.mp4 `
  --watermark sample/watermark.png `
  --output-watermarked media/video_baseline/watermarked.mp4 `
  --output-restored media/video_baseline/restored.mp4 `
  --report media/video_baseline/video_metrics.csv `
  --width 640 `
  --height 480 `
  --resize-mode fit `
  --metric-stride 1
```

### All three configurations for one video

```powershell
.\.venv\Scripts\python.exe video_stage2_experiment.py `
  --video sample/test2.mp4 `
  --watermark sample/watermark.png `
  --output media/video_stage2 `
  --width 640 `
  --height 480 `
  --resize-mode fit `
  --metric-stride 10
```

### Local multi-sample aggregation

```powershell
.\.venv\Scripts\python.exe aggregate_video_samples.py `
  --root media/video_all_samples
```

### Internet dataset preparation

```powershell
.\.venv\Scripts\python.exe prepare_internet_dataset.py
```

### Internet codec matrix

```powershell
.\.venv\Scripts\python.exe evaluate_internet_video_variants.py `
  --root media/internet_samples `
  --watermark media/internet_samples/images/watermarks/project_watermark.png `
  --output media/internet_video_results `
  --width 640 `
  --height 480 `
  --metric-stride 10
```

## 15. Limitations and Interpretation

The project now has broad coverage, but the following limitations still affect how the results should be interpreted.

### 15.1 Dataset limitations

1. The local study uses four source videos, and the long Earth source is split into three processing units. All frames are preserved, but splitting creates independent segment boundaries and may hide long-range temporal effects.
2. The public dataset contains two source videos. Its 36 variants are controlled encodes of those sources, not 36 independent real-world videos.
3. The host and watermark image study is larger than the original study, but the video watermarking conclusions still use a limited variety of scenes, motion patterns, watermark shapes, and watermark sizes.
4. Results may change for high-motion scenes, dark scenes, textured scenes, animation, camera cuts, or videos with large amounts of fine detail.

### 15.2 Extraction and algorithm limitations

5. Extraction is non-blind and requires the original host frame. This is unsuitable for applications where the original video cannot be retained or securely accessed.
6. The implementation modifies the luminance channel only. It does not compare luminance embedding with chrominance or multi-channel embedding.
7. The selected configuration is not universally optimal. `db2`, Level 2, LL, alpha `0.10` is the strongest current candidate for the tested data, not a mathematical guarantee for every video or attack.
8. The current implementation does not compare against DCT, spread-spectrum, alternative SVD schemes, or learning-based watermarking methods.

### 15.3 Resolution and geometry limitations

9. The baseline study uses `640x480`, while the original videos include `1280x720` and `1920x1080` sources. The `1280x720` validation is complete for one short video, but the full multi-sample project has not yet been repeated at that resolution.
10. `fit` mode preserves aspect ratio through letterboxing, while `stretch` mode can distort geometry. Results from the two modes should not be compared as if they used identical spatial content.
11. Resizing changes the frequency content before watermarking, so results at different output sizes are not direct measurements of native-resolution behavior.

### 15.4 Attack and streaming limitations

12. The standard attack matrix uses one medium severity per attack. Low and high profiles exist, but the complete low/medium/high matrix has not been run across every codec variant and every HLS stream.
13. Combined video attack sequences have not been exhaustively evaluated across the full codec, bitrate, frame-rate, and streaming matrix.
14. Frame dropping is evaluated by mapping output frames back to source indices. This measures watermark recovery after temporal loss, but it is not a full model of player buffering, timestamp correction, or playback concealment.
15. Frame averaging uses a simple two-frame average. Real temporal filtering can use longer windows, motion compensation, or adaptive filters.
16. HLS evaluation reconstructs playlists locally. It does not simulate packet loss, network jitter, segment stalls, CDN caching, adaptive bitrate switching, player buffering, or live-stream timing.
17. MPEG/H.264 and H.265 tests use local ffmpeg encodes. Real camera encoders and social-media transcoders may use different GOP structures, rate control, presets, B-frames, chroma formats, and metadata.
18. Attack outputs are primarily evaluated as video-only streams. Audio is preserved for baseline watermarked/restored outputs when ffmpeg and a source audio stream are available, but audio attack behavior and synchronization after every attack are not fully modeled.

### 15.5 Metric and statistical limitations

19. Default video metrics use every tenth frame. Full-frame sampling is available with `--metric-stride 1`, but not every published aggregate was calculated at stride `1`.
20. Mean values can hide individual-frame failures. Minimum, maximum, and standard-deviation fields are available for baseline reports, but attack reports still require frame-level inspection for worst-case behavior.
21. Attack PSNR and SSIM compare an attacked watermarked frame with the pre-attack watermarked frame. They do not directly measure fidelity to the original unwatermarked frame.
22. NC can remain high even when extracted SSIM is poor. No single metric should be treated as sufficient evidence of successful watermark recovery.
23. The number of attack rows differs between videos because metric sampling depends on frame count and frame dropping changes output length. Aggregate averages are therefore not always equally weighted by source duration.

### 15.6 Reproducibility, cost, and external-data limitations

24. Full-resolution and full-frame experiments are computationally expensive because every sampled frame performs DWT, SVD, extraction, and metric calculations.
25. The internet dataset depends on externally hosted assets. URLs can change, downloads can become unavailable, and redistribution may require separate license or attribution checks.
26. Generated codec variants are reproducible with the local ffmpeg build, but different ffmpeg versions, encoder libraries, operating systems, or hardware acceleration settings can produce different bitstreams and metrics.
27. The HLS packages represent one segment duration and GOP policy. Other segment lengths, keyframe intervals, manifests, and packaging formats may produce different results.
28. The experiments do not yet include network packet-loss simulation, encrypted media, DRM behavior, or real-time latency constraints.

These limitations do not invalidate the measurements. They define the conditions under which the measurements are valid and identify the experiments required before making broader claims.

## 16. Final Conclusions

The project progressed from a fixed-parameter video prototype to a configurable, measured video watermarking system.

The completed work includes:

- Generalized DWT-SVD frame embedding and restoration.
- Configurable resolution with aspect-ratio-preserving fit mode.
- Frame-count, duration, resolution, and audio-integrity checks.
- Mean, minimum, maximum, and standard-deviation baseline metrics.
- Nine video attacks covering noise, spatial changes, compression, and temporal changes.
- Three Stage 2 configurations.
- Four local MP4 sources, including all 901 frames of the split Earth source.
- 36 public codec/bitrate/frame-rate variants.
- Two HLS streaming evaluations.
- Aggregate CSV reports for all major studies.

For the current evidence, `robustness_focus` remains the preferred video configuration for attacked recovery:

**Wavelet `db2`, DWT Level `2`, Subband `LL`, Alpha `0.10`.**

`golden_balance` remains the preferred alternative when host-image imperceptibility is the primary constraint:

**Wavelet `db2`, DWT Level `2`, Subband `LL`, Alpha `0.05`.**
