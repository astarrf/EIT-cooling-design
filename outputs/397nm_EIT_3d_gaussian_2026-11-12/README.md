# Independent EIT AOM board — V1

Three independent TEM-200-50-397 double passes on a 450 × 450 × 12.7 mm plate, with a 12.7 mm optical axis. One PM-fiber input from the D/P board and three PM-fiber outputs use four removable L-shaped brackets on the right edge.

## Open the delivered files

- [Review report](index.html), including the recovered frequency calculation and installation details.
- [STEP assembly](cad/397nm_EIT_low_axis_v1.step), in mm; [GLB](cad/397nm_EIT_low_axis_v1.glb), in m.
- [Offline interactive viewer](cad/397nm_EIT_interactive_3d.html) and [Gaussian overlay](cad/397nm_EIT_gaussian_overlay.html). Clone or download the files and open the HTML locally; GitHub does not run this viewer in its file page.
- [Gaussian results and sensitivities](analysis/gaussian_results.json), [CAD verification](cad/verification.json), [frequency record](frequency_reference.json), and [delivery hashes](delivery.json).
- [D/P board](../397nm_DP_3d_gaussian_2026-11-11/README.md) and [final combined breadboard V6](../../layouts/397nm_fiber_compact_v6/README.md).

![EIT V1](cad/397nm_EIT_isometric.png)

The nominal geometry uses approximately 180 MHz RF in each arm. The bare-laser offset is −240 MHz. Under the historical 3.5 G, σ⁺–π Λ example with +120 MHz blue detuning from each addressed transition, the recovered settings are 183.27 MHz for σ⁺ and 178.36 MHz for π. E2 shares E1's frequency only if it addresses the same transition with the same target detuning. The exact geometry snapshot remains the 180 MHz baseline; the recovered-frequency ray check is recorded separately.

The final STEP was read back with 100 assembly instances. Nominal forward and return AOM beam diameters are 52.05 / 50.17 / 47.95 µm for E1 / E2 / E3, using intensity 1/e² diameters. The model assumptions and the distinction between a calculated mode-overlap ceiling and an actual coupling efficiency are retained in the report.

## Source files and reproduction

Install [the root CAD requirements](../../requirements-cad.txt) in a fresh Python environment. Source scripts and all required manufacturer geometry and optical prescriptions are included. The rebuild sequence from this directory is:

```sh
python scripts/analyze_eit.py
python scripts/build_eit.py
python scripts/render_eit.py
python scripts/verify_eit.py
python scripts/build_report.py
```

Regeneration overwrites generated files; use a copy if the folder contains manual changes. `frequency_reference.json` retains the later historical-frequency review independently of the 180 MHz nominal geometry. Some provenance records contain original workstation paths; the included scripts resolve their design directories relative to themselves.

The nominal CAD and Gaussian checks passed. Browser rotation was not tested because the browser tool rejected the local file protocol; this is explicitly recorded in `cad/viewer_verification.json`. This remains a design review, not a machining release or a measured optical-performance result.
