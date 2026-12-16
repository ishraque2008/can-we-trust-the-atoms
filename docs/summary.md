# Can we trust the atoms? A physics trust layer for atom-column finding

**Challenge 1.18** · Microscopy Hackathon 3 · code: `trust_layer/` (every number reproducible; scored with the challenge's own evaluator)

![Figure 1. Same held-out image (dose level 9 of 12), two answers. Left: the starter reports 99 atoms, 46 false, with confidence 0.93. Middle: the trust layer keeps 53 atoms supported at 5σ (2 false) and gives each a 95% position-error circle (drawn ×3). Right: true scale; 50 of 51 true positions lie inside their circle.](../figures/fig0_hero.png "6.9")

## The gap

Atom finders and denoisers return coordinates, not whether each coordinate deserves belief. The starter's own image confidence barely tracks quality: on 4,848 held-out images its Spearman correlation with image F1 is 0.26 (raw finder) and 0.04 (Gaussian finder). Its most confident quarter of raw images still fails (F1 < 0.8) 19% of the time.

## The idea: let the physics of the measurement decide

STEM images are shot-noise limited, so the noise sets what an image can support. The trust layer wraps any finder or enhancer and uses only the image itself:

- **Noise model.** var = a·μ + b, fitted per image. It recovers the dose of the synthetic ladder within 3%.
- **Is each atom there?** A matched-filter z-test of every detection on the raw data. z > 5 means supported at 5σ. Image confidence is the fraction of supported atoms.
- **Can the image be accepted?** A threshold certified on validation scenes, using fixed-sequence testing with a Clopper-Pearson bound counted per scene. It bounds the failure rate among accepted images.
- **Where exactly, and how sure?** A joint Gaussian fit of all columns on the raw image. Each atom gets an error ellipse from the Cramér-Rao bound (CRLB), the physical precision limit.
- **When noise is correlated.** The noise covariance is measured from repeat frames, and an acquisition agent keeps imaging until every error bar truly meets the target.

![Figure 2. The trust layer in five steps, each drawn from real data.](../figures/fig_pipeline.png "6.9")

## Data and protocol

We use ParticleLocSeg via the starter: 500 synthetic scenes × 12 dose levels (96 validation and 404 test scenes, all variants of a scene in one split) and 10 experimental images. We also use a noise-free HAADF-STEM image of an SrTiO₃ grain boundary (337 columns) from the TEM-view digital twin in the challenge 1.10 kit. Every setting was frozen on validation before any test run. The starter detector is unchanged.

## Results (held-out test unless stated)

| | Starter | Trust layer |
|---|---|---|
| Failures among the 25% most confident images (raw) | 19.1% | **0.5%** |
| Spearman(image confidence, F1), raw / Gaussian | 0.26 / 0.04 | **0.89 / 0.47** |
| Real-vs-false atom AUROC, raw / Gaussian | 0.65 / 0.47 | **0.94 / 0.86** |
| Accepted at ≤ 5% certified failure, Gaussian / raw | none certifiable | **95% / 65%** (observed 1.6% / 1.6%) |
| F1, raw finder | 0.829 | **0.923** (z filter + fit) |
| Mean position error, raw / Gaussian (px) | 0.738 / 0.461 | **0.349 / 0.346** |
| Real images: error vs labels (px) | 0.410 | **0.208** |
| 95% error-circle coverage, synthetic / real | n/a | **94.2% / 96%** |

**Precision vs physics.** The CRLB is never beaten (0 of 1,209 images). The joint fit reaches about 1.3× the limit, against about 2× for the Gaussian centroid. No enhancer beats it either: BM3D comes closest (1.5×), non-local means erases columns at low dose, and total variation displaces them.

**Real images.** 96% of the experimental "false positives" lie within 4 px of the image edge, about one lattice spacing from the nearest label: they are edge-cut columns the labels omit. Ignoring a 2 px border, raw precision rises from 0.924 to 0.996.

![Figure 3. Digital twin (SrTiO₃, our noise with known statistics). (a) Under correlated scan noise, single-image 95% ellipses contain the truth 21% of the time; repeat-frame ellipses 94%. (b) The same atoms with both ellipses (×10). (c) The single-image agent stops after 3 frames and is wrong (0/8 runs pass); the trust agent stops at 32 frames and passes 8/8, at half the dose of a safe fixed plan.](../figures/fig3_twin.png "6.9")

**Correlated noise and closing the loop.** Real STEM noise is correlated (whiteness ratio 1.7–7.9, against about 1.1 for white noise), so single-image error bars can be badly overconfident. On the twin we measured the noise from frame-to-frame residuals and used the fit's sandwich covariance. This restores 93–95% coverage in every condition, while single-image bars cover 20–22%. Driven by these error bars, the acquisition agent stops only when the target is truly met.

## Validation and honest limits

- Every claim was checked on held-out scenes. Two single-frame correlated-noise estimators failed synthetic validation and were rejected.
- The twin's noise is ours: TEM-view's headless acquisition returns noise-free images, independent of dose (reproducible report in `docs/temview_noise_finding.md`).
- 96 calibration scenes allow failure-rate guarantees down to about 2.4%.
- The Wei benchmark was not run (no scriptable download).

## Why it matters

The trust layer turns "the model found 60 atoms" into: "58 atoms are real at 5σ. Each carries an honest 95% error ellipse within 1.3× of what the dose allows. Accept this image; its certified failure rate is ≤ 5%." When precision is not yet good enough, it says "acquire more frames", and it says when to stop.
