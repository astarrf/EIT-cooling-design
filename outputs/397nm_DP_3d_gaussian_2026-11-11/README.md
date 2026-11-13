# Doppler + Pumping AOM board — edge ports V3

This is the current 600 × 450 × 12.7 mm independent D/P board, with a 12.7 mm optical axis and five FiberPorts on the same right-hand edge. The laser and initial fiber launch are off-board. The board supplies Doppler, pumping, EIT-feed and wavemeter outputs from one PM-fiber input. The nominal RF values are 115 and 120 MHz for the two TEM-110-25-397 double passes.

## Open the delivered files

- [Review report](index.html), including installation details and the current Gaussian results.
- [STEP assembly](cad_edge_ports_v3/397nm_DP_edge_ports.step), in mm; [GLB](cad_edge_ports_v3/397nm_DP_edge_ports.glb), in m.
- [Offline interactive viewer](cad_edge_ports_v3/397nm_DP_interactive_3d.html) and [Gaussian overlay](cad_edge_ports_v3/397nm_DP_gaussian_overlay.html). Download or clone the repository and open the HTML locally; GitHub's file page does not execute the viewer.
- [Assembly and interface checks](cad_edge_ports_v3/verification_edge_ports.json), [Gaussian data](analysis_edge_ports_v3/gaussian_results_edge_ports.json), and [delivery hashes](delivery_edge_ports_v3.json).
- [EIT board](../397nm_EIT_3d_gaussian_2026-11-12/README.md) and [final combined breadboard V6](../../layouts/397nm_fiber_compact_v6/README.md).

![D/P V3](cad_edge_ports_v3/397nm_DP_3d_isometric.png)

The final STEP was read back with 89 assembly instances. The recorded checks include 44 plate intersections, five FiberPort/bracket interfaces and six new or extended beam passages. Nominal forward AOM beam diameters are 91.17 µm for Doppler and 86.09 µm for pumping; these are intensity 1/e² diameters under the documented source and optical assumptions.

## Source files and reproduction

Use [the root CAD requirements](../../requirements-cad.txt) in a fresh Python environment. The delivered model and standalone HTML do not require Python to view. These files preserve the calculations and geometry used for the current board:

1. `scripts/gaussian_model.py` and `scripts/edge_ports_config.py`: optical model and edge-port coordinates.
2. `scripts/build_assembly.py`: original coordinate model and shared manufacturer-CAD loader; `scripts/build_edge_ports.py`: the V3 assembly derivative.
3. `scripts/analyze_edge_ports.py`, `scripts/render_edge_ports_details.py`, `scripts/verify_edge_ports.py`, and `scripts/build_edge_ports_review.py`: numerical analysis, views, verification and report.

The baseline coordinate manifest at `cad/assembly_manifest.json`, the previous-path numerical data in `analysis/`, and the frozen input in `sources/baseline.optiverse.json` are retained because V3 checks compare against them. The matching original Optiverse layout is at `../../layouts/397nm_DP_optiverse_v1/397nm_Doppler_Pumping_v1.optiverse.json`. Manufacturer STEP files, drawings, optical prescriptions, source links and attribution are in `sources/`.

After installing the requirements, the current rebuild sequence from this directory is:

```sh
python scripts/analyze_edge_ports.py
python scripts/build_edge_ports.py
python scripts/render_edge_ports_details.py
python scripts/verify_edge_ports.py
python scripts/build_edge_ports_review.py
```

The build and analysis commands overwrite generated outputs; copy the folder before regeneration if it contains manual changes. Mesh caches are regenerated. Older helper scripts are retained as design provenance; their complete intermediate exports remain on the original workstation and are not part of this final-version snapshot.

This is a nominal optical and mechanical integration study, not a fabrication release. Fasteners, threads, tolerances, adjustment envelopes, thermal behavior, cable routing and measured optical performance remain open. The browser rotation check was not repeated for V3; the static renders and the exported STEP were checked.
