# Can we trust the atoms? A physics-grounded trust layer for atom-column finding

**Challenge 1.18** · Microscopy Hackathon 3 · code: `trust_layer/` (reproducible; all numbers from the starter's own evaluator)

## Context and gap

Atom-column finders and denoisers report positions, but not whether each position deserves belief. Learned
denoisers can invent or move columns. Heuristic confidences, including the starter's, are not tied to the
physics of the measurement. On the 4,848-image synthetic noise-ladder test set the starter's image
confidence barely correlates with image quality: Spearman 0.26 for the raw finder and 0.04 for the
Gaussian-smoothed finder. Its *most* confident quarter of raw images fails (F1 < 0.8) 19% of the time.

## Idea

Shot noise sets hard limits on what a STEM image can support. We turn those limits into a **trust layer**
that wraps any finder or enhancer and answers three questions per atom and per image, using only the
image itself:

- **Is the atom there?** We fit a Poisson-Gaussian noise model (var = a·μ + b) to each image. It
   recovers the true dose of the synthetic ladder within 3%. A matched-filter z-score then tests each
   detection against its local background. Image confidence = the fraction of detections with z > 5.
- **Can the image be accepted?** An accept threshold is calibrated on validation scenes with a
   Clopper-Pearson bound by fixed-sequence testing, counting scenes rather than images. It certifies a
   maximum failure rate among accepted images.
- **Where is the atom, and how sure are we?** A joint Gaussian fit of all columns on the *raw* data
   gives positions. The Cramér-Rao lower bound (CRLB) gives each atom's physical precision limit. The
   error bar adds a systematic floor measured on noiseless validation images, then a split-conformal
   scale.

Then we audit enhancers (Gaussian, non-local means, total variation, BM3D) against the same physics.

## Data and protocol

ParticleLocSeg via the starter. We use 500 synthetic scenes × 12 dose levels: 96 validation scenes,
404 test scenes, with all variants of a scene kept in one split. We also use the 10 experimental images.
Every setting was frozen on validation before any test run (`FROZEN.md`). The starter detector is
unchanged; predictions are scored with `atoms_challenge.cli evaluate`.

## Results (test split unless stated)

| | Starter | Trust layer |
|---|---|---|
| Spearman(image confidence, F1), raw | 0.26 | **0.89** |
| Failures in top 25% most confident, raw | 19.1% | **0.5%** |
| Risk-coverage AURC, raw / Gaussian | 0.249 / 0.075 | **0.051 / 0.008** |
| Real-vs-false atom AUROC, raw / Gaussian | 0.65 / 0.47 | **0.94 / 0.86** |
| Pooled F1, raw finder (drop z ≤ 5) | 0.829 | **0.896** |
| Images passing at noise level 09, raw | 25% | **60%** |
| Accepted images at ≤ 5% certified failure (raw / Gaussian) | none certifiable | **65% / 95%**, observed 1.6% / 1.6% |

**Precision.** The CRLB is never beaten on synthetic data (0 of 1,209 images, raw or Gaussian). The
Gaussian centroid sits about 2× above the limit and raw 2.4–5.4×. The joint fit on raw data reaches
about 1.3× the limit. Official scores on the full test set: the raw finder with the z filter and the fit
reaches F1 0.923 (starter raw 0.829) and cuts mean error from 0.738 to 0.349 px. The Gaussian finder
with the fit keeps F1 0.955 and cuts error from 0.461 to 0.346 px. Its 95% error circles, calibrated on
validation, cover 94.2% of test atoms (93–95% at every noise level).

**Real images.** The joint fit on raw data halves the error against the reference labels, from 0.41 to
0.21 px, and beats Gaussian smoothing (0.26 px). Error circles calibrated only on synthetic data still
cover 96% of real atoms. 96% of the experimental "false positives" lie within 4 px of the image edge,
about one lattice spacing from the nearest label: they are edge-cut columns the labels omit. Ignoring a
2 px border, raw precision rises from 0.924 to 0.996. Experimental F1 is capped by an annotation
convention, not by the detector.

**Enhancer audit.** No enhancer beats the physical limit. BM3D comes closest (about 1.5× the CRLB, with
the best synthetic F1, 0.975). Non-local means erases columns at low dose (F1 0.57 at the highest
noise). Total variation keeps detections but displaces them: its false atoms sit on real intensity, so
a support test alone cannot catch them, but the position check can. On real images the ranking flips:
Gaussian smoothing agrees best with the labels. This is consistent with, but does not prove, a
smoothing bias in the reference labels.

## Validation and honest limits

- Every guarantee was checked on held-out test scenes. Two correlated-noise CRLB estimators that failed
  synthetic validation were **rejected**, not reported as results.
- Real STEM noise is spatially correlated (whiteness ratio 1.7–7.9 vs about 1.1 for synthetic), so a
  single-frame CRLB cannot certify the real images. That needs repeated frames or a vacuum reference,
  which is a concrete acquisition recommendation.
- With 96 calibration scenes the tightest certifiable failure rate is about 2.4%.
- Wei benchmark transfer was not run: its data page offers no scriptable download.

## Why it matters

The trust layer converts "the model found 60 atoms" into "58 atoms are real at 5σ. Each carries its own
95% error circle, within 1.3× of what the dose allows. Accept this image; its certified failure
rate is ≤ 5%." It is detector-agnostic, label-free at inference, and cheap. It also tells the operator
when more dose, not more processing, is the only fix.
