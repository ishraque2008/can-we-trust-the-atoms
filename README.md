# Can we trust the atoms? A physics trust layer for atom-column finding

Microscopy Hackathon 3, challenge 1.18.

![Same image, two answers](figures/fig0_hero.png)

The challenge asks not "how do we find more atoms" but "when should a measured atom be believed?". This
trust layer wraps the unchanged starter detector (or any finder or denoiser) and answers with the physics of
the measurement. It uses only the image at inference time; labels are used only to evaluate.

![Pipeline](figures/fig_pipeline.png)

1. **Noise from the image itself** (`noise_confidence.py`). STEM is shot-noise limited: var = a·μ + b, fitted
   per image. It recovers the true dose of the synthetic ladder within 3%.
2. **Is each atom there?** A matched-filter z-test of each detection on the raw data; z > 5 means the atom is
   supported at 5σ. Image confidence = the fraction of supported atoms.
3. **Can the image be accepted?** (`accept_rule.py`) A threshold calibrated on validation scenes by
   fixed-sequence testing with a Clopper-Pearson bound counted per scene. It certifies a maximum failure rate.
4. **Where exactly, and how sure?** (`mle.py`, `crlb.py`, `errorbars.py`) A joint Gaussian fit of all columns on
   the raw image, with per-atom error ellipses from the Cramér-Rao bound, a systematic floor and conformal
   calibration.
5. **Correlated noise and acquisition** (`twin_study.py`, `twin_agent.py`) On a TEM-view digital-twin image,
   noise covariance is measured from repeat frames (sandwich covariance), and an agent acquires frames until
   the error bars truly meet a target.
6. **Enhancer audit** (`denoise_audit.py`) Gaussian, NLM, TV and BM3D through the same finder, checked against
   the raw data and the CRLB.

![Digital twin](figures/fig3_twin.png)

## Headline results (held-out test; full tables in `RESULTS.md`)

| | Starter | Trust layer |
|---|---|---|
| Failures among the 25% most confident images (raw) | 19.1% | **0.5%** |
| Accepted at ≤ 5% certified failure, Gaussian / raw | none | **95% / 65%** (1.6% observed) |
| F1, raw finder | 0.829 | **0.923** |
| Mean position error, raw (px) | 0.738 | **0.349** (about 1.3× the CRLB) |
| 95% error-circle coverage, synthetic / real | - | **94.2% / 96%** |
| Twin, correlated noise: 95% coverage (single-image / repeat-frame) | - | **21% / 94%** |
| Twin agent: runs meeting the precision target (naive / trust) | - | **0/8 / 8/8**, half the dose of a safe fixed plan |

## Layout

| Path | What |
|---|---|
| `*.py` | method and experiments (see above) |
| `FROZEN.md` | settings frozen on validation before any test run |
| `RESULTS.md` | every number, with protocol, including rejected methods |
| `figures/` | all figures (`*_dark.png` for video) and their scripts `make_*.py` |
| `video/` | narrated 2-minute video, its storyboard (`narration.json`) and build scripts |
| `docs/` | 2-page summary (.md, .docx, .pdf), submission checklist, video remake guide, TEM-view finding |
| `sim/` | the noise-free TEM-view SrTiO₃ frames used as twin ground truth |

## Reproduce

The starter `DL4EM/michack3-trustworthy-atoms` and `Advanced-EM/TEM-view` (pinned commit
`54f8bba`) sit in `../repos/`. The starter's virtual environment also needs `pandas scikit-image bm3d
imageio-ffmpeg` (see `requirements.txt`).

```bash
PY=../repos/DL4EM_michack3-trustworthy-atoms/.venv/Scripts/python   # bin/python on Linux/macOS
D=../repos/DL4EM_michack3-trustworthy-atoms/data/prepared

# data (starter CLI)
$PY -m atoms_challenge.cli download --kind ladder --allow-large
$PY -m atoms_challenge.cli prepare --kind ladder --allow-large \
    --source data/raw/simulated_SSIM_test_set.pkl --out data/prepared/ladder-500

# confidence and accept rule
$PY extract.py --data $D/ladder-500 --split validation --out out/ladder500-val
bash run_ladder500.sh
$PY compare.py ../repos/DL4EM_michack3-trustworthy-atoms/outputs/ladder500-test out/ladder500-test
$PY accept_rule.py out/ladder500-val out/ladder500-test out/accept_rule.csv

# precision: CRLB, joint fit, calibrated error bars
$PY run_crlb.py --data $D/ladder-500 --split test --every 4 \
    --starter ../repos/DL4EM_michack3-trustworthy-atoms/outputs/ladder500-test --out out/crlb-ladder500-test-every4
$PY run_mle.py --data $D/ladder-500 --split validation --out out/mle-ladder500-val
$PY run_mle.py --data $D/ladder-500 --split test --out out/mle-ladder500-test
$PY errorbars.py out/mle-ladder500-val out/mle-ladder500-test

# enhancer audit, digital twin, agent
$PY denoise_audit.py --data $D/ladder-30 --split test --out out/audit-ladder-30
$PY twin_study.py
$PY twin_agent.py

# figures and video
$PY make_figures.py && $PY make_figures.py --panels --dark && $PY make_hero.py
$PY make_pipeline.py light && $PY make_pipeline.py dark && $PY make_twin_figs.py light && $PY make_twin_figs.py dark
cd video && $PY make_agent_anim.py && $PY build_video.py
```

Prediction files follow the challenge format (`image_id,x,y,confidence,image_confidence`, plus `method`) and
are scored with the starter's own `atoms_challenge.cli evaluate`.

## Notes

- The starter's `download.py` fails on Windows: it checks the size and renames the file while the temporary
  file is still open. Our local copy closes the file first; the checksum check is unchanged.
- TEM-view's headless `acquire()` returns noise-free images, independent of dose. The twin study therefore adds
  noise with known statistics itself. See `docs/temview_noise_finding.md`.
- On Windows the TEM-view kit needs `PYTHONUTF8=1`.
