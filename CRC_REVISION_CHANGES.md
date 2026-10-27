# ICICC 2027 CRC revision changes

This branch contains the project-wide implementation and manuscript updates made
from `CRC_REVISION_STEPS.txt` for Paper ID 346.

## Code and experiment changes

- Corrected the classic DWT-SVD baseline normalization in
  `scripts/run_classic_baselines.py`.
- Added `SVD_WATERMARK_SCALE = 255.0` so the watermark singular values use the
  same scale as the host DWT subband.
- Applied the calibrated scale to both the conventional singular-value
  baseline and the project additive-subband method.
- Added the scale value to generated baseline CSV rows for auditability.
- Regenerated `media/classic_baselines/classic_baseline_comparison.csv`.
- Added `scripts/generate_crc_statistics.py` to generate reproducible
  uncertainty and factor summaries from the experiment CSV files.
- Generated:
  - `report_check/classic_baseline_summary.csv`
  - `report_check/internet_video/factor_summary.csv`

## Regenerated baseline result

The former 103.005 dB standard DWT-SVD result was confirmed to be a
scale-mismatch and quantization artifact. The calibrated rerun produced:

- baseline PSNR: 45.730 dB;
- baseline SSIM: 0.9996;
- baseline NC: 0.9983;
- attacked NC: 0.9912 +/- 0.0066;
- attacked extracted SSIM: 0.7330 +/- 0.1795.

The uncalibrated value remains documented in the manuscript only to explain the
reviewer-reported anomaly.

## Manuscript changes

`paper/springer_manuscript.tex` now includes:

- the contrast between conventional singular-value modification and additive
  subband reconstruction;
- the formal multi-objective ranking function and Pareto selection criteria;
- cross-source alpha validation over 1,200 public-image sweep rows;
- mean and standard-deviation reporting for local-video results;
- separate source, codec, bitrate, and frame-rate summaries;
- the NC-versus-SSIM explanation for Gaussian noise;
- stride-10 motivation and stride-1 validation;
- temporal frame-index and alignment handling;
- Sintel and Blender Bunny per-source results;
- computational timing, throughput, and memory measurements;
- non-blind deployment boundaries;
- informed-adversary and security limitations;
- practical relevance and societal impact;
- the calibrated baseline comparison and normalization explanation.

The bibliography and manuscript source are included in the Springer package at
`paper/Conference/CRC_LNCS/`.

## Springer package

The `paper/Conference/CRC_LNCS/` directory contains:

- `main.tex`, using the Springer LNCS document class;
- `references.bib`;
- all seven PDF figure assets;
- all seven PNG figure assets.

## Documentation

`CRC_revision_implementation_report.pdf` provides a detailed implementation
report covering the code changes, regenerated metrics, reviewer coverage,
validation checks, and remaining submission-side tasks.

## Validation performed

- Python syntax checks passed for the changed scripts.
- The calibrated classic-baseline experiment completed successfully.
- Statistical summary generation completed successfully.
- Citation-key audit found no missing citation keys.
- The LNCS document class was confirmed.
- Eight equations and eight equation labels were detected.
- All seven manuscript figures were present; PNG figures were approximately
  300 DPI.

## Remaining submission-side tasks

The following items intentionally remain for the authors:

- replace the ORCID placeholders with verified author identifiers;
- insert the final public repository or Zenodo URL;
- compile the Springer manuscript locally and verify the final 10--12 page
  requirement;
- run the required external similarity/plagiarism check.
