# Measurement Trust Layer for atom-column finding

Microscopy Hackathon 3, challenge 1.18 "Can we trust the atoms?"

The question the challenge asks is not "how do we find more atoms" but "when should a measured atom
be believed?". This trust layer sits on top of the unchanged starter detector and answers it with physics
rather than heuristics. Everything is label-free at inference time; labels are used only for evaluation.

1. **Noise model from the image itself.** STEM images are shot-noise limited, so pixel variance grows
   with intensity. A Poisson-Gaussian model var(mu) = a*mu + b is fitted to each image
   (`noise_confidence.py`). It recovers the true dose of the synthetic ladder within 3%.
2. **Is each atom supported by the data?** A matched-filter z-score tests each detection against its
   local background, given the noise expected at that intensity. z > 5 means the column is real at
   five sigma. Image confidence = the fraction of supported detections (an estimated precision).
3. **Accept/reject with a certified failure rate** (`accept_rule.py`). A threshold is calibrated on
   validation scenes by fixed-sequence testing with a Clopper-Pearson bound counted per scene. The
   accepted test images then stay under the requested failure rate.
4. **How precisely can each atom be located?** The Cramer-Rao lower bound (`crlb.py`) gives the
   physical precision limit per column from dose, contrast and PSF width. A joint Gaussian fit of all
   columns (`mle.py`) moves positions toward that limit and attaches an error bar to every atom.
5. **Enhancement audit** (`denoise_audit.py`). Gaussian, non-local means, total variation and BM3D
   (the last three on Anscombe-stabilised data) run through the same fixed finder. Each enhanced atom
   is checked against the raw data: is it supported, and did enhancement move it more than its error bar?

Settings were frozen on the validation split before any test run (`FROZEN.md`). Results are in
`RESULTS.md`; figures are in `figures/`.

## Reproduce

The starter repository `DL4EM/michack3-trustworthy-atoms` sits in `../repos/`. Its virtual environment
also needs `pandas`, `scikit-image` and `bm3d`.

```bash
PY=../repos/DL4EM_michack3-trustworthy-atoms/.venv/Scripts/python   # or bin/python
D=../repos/DL4EM_michack3-trustworthy-atoms/data/prepared

# data (starter CLI): experimental test set + full noise ladder
$PY -m atoms_challenge.cli download --kind ladder --allow-large
$PY -m atoms_challenge.cli prepare --kind ladder --allow-large \
    --source data/raw/simulated_SSIM_test_set.pkl --out data/prepared/ladder-500

# 1-3: features, confidence, accept rule
$PY extract.py --data $D/ladder-500 --split validation --out out/ladder500-val
bash run_ladder500.sh                       # starter baseline + trust layer on 404 test scenes
$PY compare.py ../repos/DL4EM_michack3-trustworthy-atoms/outputs/ladder500-test out/ladder500-test
$PY accept_rule.py out/ladder500-val out/ladder500-test out/accept_rule.csv

# 4: precision limit and joint fit
$PY run_crlb.py --data $D/ladder-500 --split test --every 4 \
    --starter ../repos/DL4EM_michack3-trustworthy-atoms/outputs/ladder500-test \
    --out out/crlb-ladder500-test-every4
$PY run_mle.py --data $D/ladder-500 --split test --out out/mle-ladder500-test

# 5: enhancement audit
$PY denoise_audit.py --data $D/ladder-30 --split test --out out/audit-ladder-30

$PY make_figures.py
```

All prediction files follow the challenge format (`image_id,x,y,confidence,image_confidence`, plus
`method`) and are scored with the starter's own `atoms_challenge.cli evaluate`.

## Note on the starter

`download.py` in the starter fails on Windows: it checks the file size and renames the file while the
temporary file is still open. Our copy closes the file first (a three-line change). The checksum
verification is unchanged.
