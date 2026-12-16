# Can we trust the atoms? Ask the shot noise.

Challenge 1.18, Microscopy Hackathon 3. Team: ______. Code: [github.com/iborshon/can-we-trust-the-atoms](https://github.com/iborshon/can-we-trust-the-atoms). Try it in a browser: [interactive explorer](https://raw.githack.com/iborshon/can-we-trust-the-atoms/main/docs/index.html). Video: [2 minutes](https://drive.google.com/file/d/1bWX_s93fUWiP2XGk2oe1vsGf86geQRRm/view?usp=drivesdk).

![Figure 1. One held-out test image at dose level 9 of 12. Left: the starter reports 99 atoms with confidence 0.93; 46 of them are not atoms. Middle: after the 5σ test on the raw counts, 53 atoms remain (2 false), each with a 95% error circle (drawn 3× larger). Right: true scale; 50 of the 51 true positions fall inside their circle.](../figures/fig0_hero.png "6.9")

The starter finder in this challenge is often confidently wrong. On 4,848 held-out images its image confidence hardly follows image quality (Spearman 0.26 against F1), and one in five of its most confident images still fails. We did not try to train a better finder. A STEM image is a count of scattered electrons, so its noise follows known physics, and that is enough to answer the four questions a microscopist actually asks: which atoms are real, how precisely each one is placed, which images can be used, and when to stop collecting frames. The layer wraps the unchanged starter (or any finder or denoiser) and never sees a label at run time.

## What we noticed before building anything

Three things in the starter's output set the design. First, at high noise most false atoms are bright noise pixels: on a 252-image subset, 78% of them stand less than 5σ above their local background in the raw counts. Second, the starter's image confidence is the median of each peak's prominence against a noise estimate, so a field of noise peaks can look as confident as a field of atoms. Third, on the 10 real images, 96% of the "false positives" lie within 4 px of the frame edge, about one lattice spacing from the nearest label. They are cut-off columns the annotators skipped. Ignoring a 2 px border lifts raw precision from 0.924 to 0.996, so the experimental F1 is limited by an annotation convention, not by the detector.

## Method

**Read the noise from the image.** We fit var = a·μ + b per image with an Immerkær Laplacian estimator. On the synthetic dose ladder, a returns 1/dose within 3% at every level, so each image carries its own dose estimate.

**Test every atom on the raw counts.** A matched filter at each detection gives a z-score under that noise model. An atom is supported if z > 5. Image confidence is the fraction of supported atoms.

**Certify which images to accept.** One threshold, chosen on the 96 validation scenes by fixed-sequence testing with a one-sided Clopper-Pearson bound. We count scenes, not images, because the 12 dose versions of a scene are not independent. What comes out is a failure rate for accepted images, not a score.

**Place each atom and bound its error.** All columns are fitted jointly with neighbour subtraction (shot-noise-weighted Gauss-Newton). Each atom's error circle starts from its Cramér-Rao bound (CRLB), the best precision the counts allow, adds a 0.23 px systematic floor, and is scaled once by a split-conformal factor from validation.

**Measure the noise when it is not white.** Real STEM noise is correlated along the scan. There the covariance comes from the frame-to-frame scatter of repeat frames (a sandwich estimator), and an acquisition agent keeps imaging until those error bars meet the target.

## Data and protocol

ParticleLocSeg through the starter: 500 synthetic scenes × 12 dose levels (96 validation and 404 test scenes, all versions of a scene in one split) and the 10 experimental images (the paper says nine; the file holds ten). The synthetic images are procedural and carry no pixel size, so their errors stay in pixels. For physical units we used a noise-free HAADF image of an SrTiO₃ grain boundary from the TEM-view digital twin (challenge 1.10 kit, 337 columns, 22.3 pm per pixel) and added noise with known statistics. Every setting was frozen on validation before the first test run, and every score comes from the challenge's own evaluator.

## Results (held-out test unless stated)

| | Starter | Trust layer |
|---|---|---|
| Failures among the 25% most confident raw images | 19.1% | **0.5%** |
| Spearman(confidence, F1), raw / Gaussian finder | 0.26 / 0.04 | **0.89 / 0.47** |
| Real vs false atom AUROC, raw / Gaussian | 0.65 / 0.47 | **0.94 / 0.86** |
| Images accepted at a certified ≤ 5% failure rate, Gaussian / raw | none certifiable | **95% / 65%** (observed 1.6%) |
| F1, raw finder | 0.829 | **0.923** |
| Mean position error, raw / Gaussian (px) | 0.738 / 0.461 | **0.349 / 0.346** |
| Real images: distance to labels (px) | 0.410 | **0.208** |
| 95% error circles that contain the truth, synthetic / real | n/a | **94.2% / 96%** |

No image beat the CRLB (0 of 1,209 checked). That was the sanity check we wanted: an estimator below the bound would point to a bug or to label leakage. The joint fit sits at about 1.3× the bound, against 1.8–2.9× for the starter's Gaussian centroid. So the error that remains is mostly set by the dose, not by the algorithm: halving it now takes about four times the electrons. We also put four common denoisers through the same finder and test. None beat the bound. BM3D came closest (1.5×), non-local means erased real columns at low dose, and total variation kept the columns but moved them by 0.65 px on average.

## Why the error bars matter physically

Picometre column shifts are the raw material of polarization, octahedral-tilt and strain maps, and such maps are only as good as the error bar on each column. On the SrTiO₃ twin with scan-correlated noise, single-image 95% ellipses contained the true position 20–22% of the time. Repeat-frame ellipses contained it 93–95% of the time at every dose and frame count we tried, and the two agreed when we switched the correlation off. The difference decides when imaging stops (Figure 2c).

![Figure 2. Digital twin (SrTiO₃ grain boundary, noise added by us with known statistics). (a) With correlated scan noise, single-image 95% ellipses cover the truth 21% of the time; repeat-frame ellipses 94%. (b) The same columns with both ellipses (10× size). (c) Task: 90% of columns within 4 pm at 95% confidence. The single-image agent stops after 3 frames believing it has 3.2 pm; the true 95% error is 9.7 pm, and 0 of 8 runs pass. The repeat-frame agent stops at 32 frames and passes 8 of 8, at half the dose of the fixed plan that is safe (64 frames).](../figures/fig3_twin.png "6.9")

## What did not work, and limits

Two single-frame estimators of correlated noise (from fit residuals and from atom-free background) beat the CRLB in 8–30% of synthetic images, so we dropped them; on a single real frame we therefore cannot certify how close to the physical limit a fit is. Breaking confidence ties with low z-percentiles made the ranking worse and was dropped too. The 68% circles are not calibrated (the errors are heavy-tailed), so we claim only 95%. With 96 calibration scenes the smallest certifiable failure rate is about 2.4%. The twin's noise is ours because TEM-view's headless acquire() returned the same noise-free image at every dose (reproducer in docs/temview_noise_finding.md). We did not run the Wei benchmark, which has no scriptable download.

## What a microscopist gets

Instead of "the model found 99 atoms", the layer reports: 53 atoms are supported at 5σ, each comes with a 95% circle that is within about 1.3× of what the dose allows, and this image fails the 5% acceptance rule, so collect more frames. At the microscope it says when you have enough. The next step is the experiment the twin can only stand in for: repeat frames of a real sample, to measure the correlated noise and test the stopping rule live.
