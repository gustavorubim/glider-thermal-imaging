# Glider thermal imaging · bench study 02

[![CI](https://github.com/gustavorubim/glider-thermal-imaging/actions/workflows/verify.yml/badge.svg)](https://github.com/gustavorubim/glider-thermal-imaging/actions/workflows/verify.yml)

**Decision: do not use this as a lift display.** A Lepton 3.5 is interesting for a controlled, fixed-background research experiment. A moving glider has no simultaneous view of the same undisturbed air. In the best-performing nominal IR-only moving scenario, 16.4% of simulated encounters triggered a detection within 75 m of the initial core. The result fell to 1.5% under one plausible but unmeasured drift scenario at that camera angle. No measurements on physical sensors or aircraft were made.

![Lepton comparison](results/LeptonStudy.png)

## What changed

The earlier clear-air reference test gave the optical algorithm an extra photograph at every pose. This study removes that advantage, varies the lenses and motion prior, fits an MLP, simulates evolving air with a coarse 3D dry Boussinesq solver, and adds FLIR Lepton 3.5 radiometry. The motion experiment actually warps and exposes full images. The large search sweep instead samples projected noise using Blender-derived image gradients and traced signals. It does not render a separate video for each random trial.

**Success** requires an alarm plus an initial horizontal location error ≤75 m. Each model's threshold targets 5% false alarms per search in a separate set of 10,000 null draws. Detection alone does not imply a useful position. The detector looks between 0° and 40° right, 150–500 m ahead. It never estimates vertical velocity from images.

| Model | Detection | Success | False alarm |
|---|---:|---:|---:|
| 6 mm color, 25° down | 6.1% | 1.4% | 5.2% |
| 6 mm mono, 25° down | 8.0% | 2.4% | 5.1% |
| 12 mm mono, 25° down | 6.3% | 1.7% | 4.6% |
| 16 mm mono, 25° down | 6.2% | 1.4% | 4.8% |
| 6 mm mono pair, 10° + 25° down | 9.0% | 2.9% | 5.0% |
| Same pair with MLP | 7.2% | 2.1% | 5.2% |
| MLX90640, 45° down | 5.2% | 0.9% | 5.2% |
| Lepton, 45° down | 28.1% | 16.4% | 4.8% |
| Lepton, 45° down + 6 mm color | 29.4% | 17.2% | 5.2% |

Rows use the simulated 5 µrad attitude prior for visible images and perfectly registered, unknown constant ground brightness for IR. The latter is highly favorable. Small differences in this table are inconclusive. Each scenario tests 96 positions in three held-out flow runs with 128 independent noise draws per position, **not 12,288 independent atmospheric realizations**. No confidence claim extends to real soaring.

### Theoretical improvement from the Lepton

- The original tilted plume test uses native sampling and a known template. The MLX gives d′ = 0.54 and the Lepton 14.60 over two seconds, a **27.2× increase in ideal signal detectability**. That ratio applies to a matched test with a perfectly known background and independent noise. It is neither a range ratio nor an accuracy ratio.
- The new 3D flow test is separate. With the Lepton pointed 45° down, success changes from 95.1% with known terrain radiance to 92.0% with a separate noisy matching reference and 16.4% when estimating each patch's background from the moving sequence. Removing a frame-wide brightness offset leaves 6.9%. Allowing an additional 5 mK RMS of spatially smooth variation leaves 1.5%. At 25° down and 20° right, the corresponding moving cases are 14.8%, 10.4% and 2.8%.
- Changing assumed atmospheric extinction from 0.03 to 0.30/km moves 45° success from 1.7% to 43.3% under ideal background tracking. These are illustrative sensitivity endpoints, not estimates for Florida. The radiative-transfer approximation is the largest uncertainty. Humidity, gradients of the atmosphere itself, spectral response, camera shutter corrections and the window material all matter.
- The path-only test follows the same ground patches. At 45° the change in path caused 9.34 mK RMS variation even without a thermal. Assuming 10% too little extinction in the correction left 0.93 mK. This is a separate diagnostic. The smooth residuals in the tests are explicit assumptions.
- In a 60-frame synthetic registration check, median RMS attitude-induced displacement went from 1.29 pixels to 0.0103 with an optimistic IMU prior and 0.0102 with feature refinement. The pose prior is simulated. The proposed low-cost IMU has not been demonstrated at that precision.

## Reproduce

Python 3.12, Blender 4.3.2 with Cycles CPU and CadQuery 2.7.0. Use a fresh clone or extraction. On Windows set BLENDER to the full blender.exe path if necessary. From the project root in PowerShell run

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe run.py
$env:BLENDER = 'C:\Program Files\Blender Foundation\Blender 4.3\blender.exe'
.\.venv\Scripts\python.exe run.py --full
```

On Linux use python3 -m venv .venv and .venv/bin/python instead. Default mode checks the saved tables. Full mode overwrites generated files, rebuilding the terrain, packed scene, optical and radiometric signals, trials, geometry, and plots. Allow several minutes, about 8 GB RAM and 2 GB disk. The .blend is generated from scene.py and terrain.py. The downloadable archive also includes a packed scene. Nonessential intermediates are reproducible. Floating-point order and dependency versions can change the last digits. See [METHODS.md](METHODS.md), [rig/BUILD.md](rig/BUILD.md) and [results](results).

The lightweight CI check runs only `python verify.py` against published result tables; it does not rerun Blender, simulations, or physical experiments. See [contributing](CONTRIBUTING.md) and [licensing status](LICENSING.md).

## Bench concept

![Prototype](results/BenchFixture.png)

Use the Raspberry Pi already on hand as a synchronized-data logging experiment. A Pi Global Shutter Camera is a color device. The monochrome comparison is hypothetical. The open fixture holds the visible module and IMU only. A Lepton would need a separate unobstructed LWIR view, a compatible carrier and an additional mount. No onboard wiring or aircraft attachment has been validated.

## Next gate

Before buying a thermal core, try to borrow a radiometric unit. Record fixed, uncompressed radiometric frames of a textured, thermally stable background across a controlled warm-air source. Independently measure temperature and vertical air motion. Randomize source state, include a warm stationary decoy and keep shutter events, gain and timestamps. Measure spatially correlated residuals over 2 s and compare blind detections with no-source controls. Repeat with known camera translation. A promising fixed-camera result cannot establish airborne reliability.
