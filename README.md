# 397 nm EIT Cooling Optical Design

Optical layouts, mechanical assemblies and Gaussian propagation studies for five 397 nm double-pass AOM channels: Doppler cooling/readout, optical pumping, and three EIT channels.

**Current design snapshot: 2026-11-13.** The project now has two independent, fiber-fed AOM boards. The final combined layout on the original 36 × 24 in platform is preserved separately as **compact V6**. The older V5 procurement workbook remains available as a historical estimate.

## Start here

| Deliverable | File |
| --- | --- |
| 433 × 475 mm low-axis EIT board, Rev 5 | [Complete STEP assemblies, machining parts, Optiverse scenes and drawings](layouts/397nm_low_axis_433_rev5/) · [Three output HWPs after the steering mirrors](layouts/397nm_low_axis_433_rev5/output_detail.png) |
| 433 x 450 mm low-axis EIT board, Rev 4 | [STEP assemblies, machining parts, Optiverse scenes and drawings](layouts/397nm_low_axis_433_rev4/) |
| New Doppler + Pumping board, edge ports V3 | [Files and reproduction guide](outputs/397nm_DP_3d_gaussian_2026-11-11/README.md) · [Review HTML](outputs/397nm_DP_3d_gaussian_2026-11-11/index.html) · [STEP](outputs/397nm_DP_3d_gaussian_2026-11-11/cad_edge_ports_v3/397nm_DP_edge_ports.step) |
| New independent EIT board, V1 | [Files and reproduction guide](outputs/397nm_EIT_3d_gaussian_2026-11-12/README.md) · [Review HTML](outputs/397nm_EIT_3d_gaussian_2026-11-12/index.html) · [STEP](outputs/397nm_EIT_3d_gaussian_2026-11-12/cad/397nm_EIT_low_axis_v1.step) |
| Final original-platform design, compact V6 | [Files and design basis](layouts/397nm_fiber_compact_v6/README.md) · [Editable layout](layouts/397nm_fiber_compact_v6/397nm_fiber_compact_v6.json) · [Review HTML](layouts/397nm_fiber_compact_v6/397nm_fiber_compact_v6_review.html) |
| Recovered EIT frequency calculation | [Conditions, source records and ray check](outputs/397nm_EIT_3d_gaussian_2026-11-12/frequency_reference.json) |
| Historical V5 English BOM and Budget Review | [397nm_Scheme_B_v5_BOM_EN.xlsx](outputs/01a1aac9-cce6-7050-be04-70d37f5289dc/397nm_Scheme_B_v5_BOM_EN.xlsx) |
| Historical V5 hardware selections | [hardware_selection.json](layouts/397nm_schemeB_mechanical_v5/hardware_selection.json) |
| Historical V5 mechanical review, Chinese | [HTML report](layouts/397nm_schemeB_mechanical_v5/方案B_Thorlabs选型与安装审查.html) |
| Preserved Scheme A versus Scheme B comparison | [Comparison PNG](layouts/397nm_long_edge_v4/397nm_layout_A_vs_B.png) · [Notes](layouts/397nm_long_edge_v4/两种布局对比.md) |
| Public reference-price evidence | [price_evidence.json](outputs/01a1aac9-cce6-7050-be04-70d37f5289dc/bom_work/price_evidence.json) |

Download or clone the repository to use the offline HTML viewers. GitHub shows their source in its file browser; it does not execute the 3D viewers there. STEP units are mm and GLB units are m. Each board guide links its GLB, interactive viewer, Gaussian overlay, numerical results and verification records.

![Doppler and pumping board V3](outputs/397nm_DP_3d_gaussian_2026-11-11/cad_edge_ports_v3/397nm_DP_3d_isometric.png)

![Independent EIT board V1](outputs/397nm_EIT_3d_gaussian_2026-11-12/cad/397nm_EIT_isometric.png)

## Current design basis

- D/P board: 600 × 450 × 12.7 mm; EIT board: 450 × 450 × 12.7 mm. Both use a 12.7 mm optical axis above the plate with native holders seated directly on the plate or in shallow recesses.
- The laser and initial fiber launch are off-board in the new architecture. A PM-fiber input feeds D/P; its EIT output supplies the independent EIT board by PM fiber.
- D/P has five same-edge FiberPorts: input, Doppler output, pumping output, EIT feed and wavemeter output. EIT has one input and three independent outputs. Each port uses a removable L bracket with its fiber connector facing outwards.
- Two Brimrose TEM-110-25-397 AOMs serve Doppler and pumping; three TEM-200-50-397 AOMs serve EIT.
- Bare-laser offset: −240 MHz. Nominal RF values: 115 MHz Doppler, 120 MHz pumping, approximately 180 MHz EIT. Under +1/+1 double pass, the output offset from the same common reference is −240 + 2 f_RF MHz.
- The historical EIT example at 3.5 G and +120 MHz detuning from each addressed transition gives σ⁺ RF ≈183.27 MHz and π RF ≈178.36 MHz. E2 shares E1's value only if it addresses the same transition. The delivered EIT geometry uses the 180 MHz baseline; the recovered-frequency check is recorded separately.
- New-board Gaussian calculations use surface-based lens prescriptions and each actual free-space route, with documented assumptions for the fibers, FiberPorts and AOM internals. Calculated coupling overlaps are lossless coaxial ceilings, not measured efficiencies.
- D/P STEP: 89 assembly instances with 44 plate-intersection checks. EIT STEP: 100 instances with 36 plate-intersection checks. Each final model was exported and read back. These nominal checks do not constitute a fabrication release.

The original-platform V6 remains a separate design: 914.4 × 609.6 mm with a 240 mm laser-head allowance, 49.8 mm nominal axis, post-mounted hardware, five double passes and six outgoing fiber couplers. Its native application file contains 95 parts and 93 beam segments. It is a 2D layout with allowances and a thin-lens Gaussian model; it does not have the later boards' manufacturer-CAD STEP assemblies. Earlier versions retain their original assumptions.

## Historical V5 procurement budget

This workbook predates compact V6 and the two independent AOM boards. The quantities and subtotals below have not been recosted for the current designs.

Reference prices were checked on **2026-11-07**. The following are gross design-quantity estimates in USD, before inventory deductions, taxes, shipping, customs charges or discounts. No contingency is added.

| Priced scope | USD |
| --- | ---: |
| Selected models with available reference prices | 7,450.40 |
| Priced conditional selections | 6,088.44 |
| **Known selected + conditional subtotal** | **13,538.84** |
| Possible ELL15 replacement, if reuse is unavailable | 600.27 |
| All priced lines including ELL15 replacement | 14,139.11 |

**This is an incomplete hardware estimate, not a complete system budget.** Fourteen of 29 BOM lines have reference prices. AOM quotations, mirror optics, waveplates, PBSs, fiber cables, unresolved mechanical supports and RF equipment remain outside these subtotals. The workbook separately lists missing prices, models to select, and equipment to check for reuse.

Some manufacturer prices are older search-index records; other prices come from public vendor/marketplace listings. Each priced row includes the source URL and limitations. Enter usable stock in `BOM Summary` column I to calculate quantities to order. A missing price stays blank and is not treated as zero.

## Repository contents

- `outputs/397nm_DP_3d_gaussian_2026-11-11/`: final D/P V3 assembly, offline viewers, source CAD, build scripts, calculations and checks. Earlier D/P heavy intermediate exports remain local; the baseline coordinate manifest is included for verification.
- `outputs/397nm_EIT_3d_gaussian_2026-11-12/`: final EIT V1 assembly, offline viewers, source CAD, build scripts, calculations, checks and the recovered frequency record.
- `layouts/397nm_fiber_compact_v6/`: final combined-platform layout, mechanical allowances, frozen V5 input, generator and checks.
- `layouts/397nm_DP_optiverse_v1/`: frozen D/P reference layout and coordinate source used to audit the later 3D assembly. The Optiverse application itself is not bundled in this snapshot.
- `layouts/397nm_schemeB_mechanical_v5/`: historical layout, saved user v4 input, hardware selections, mechanical review, generator, and recorded checks.
- `layouts/397nm_long_edge_v4/`: long-edge Scheme B and the preserved Scheme A comparison.
- Other `layouts/` directories: v1–v3 design history, supporting calculations, and reference extracts.
- `outputs/01a1aac9-cce6-7050-be04-70d37f5289dc/`: English priced workbook and the original Chinese workbook. The Chinese file predates the English pricing update.
- `outputs/.../bom_work/`: workbook source data, authoring scripts, pricing evidence and checks. The `before_pricing.xlsx` file is the frozen input used by the pricing builder and its validation.
- `verification/`: historical application-installation metadata and dependency versions.
- `Optical-Layout-Designer/`: upstream application as a Git submodule, pinned to commit `64c6f3eafc1e6cfa8da487355f51d857f1c45b4d`.

Local environments, dependency and mesh caches, logs, generated Python bytecode and workstation shortcuts are excluded from Git. Full final STEP/GLB/viewer files are included directly in Git; no Git LFS setup is required for this snapshot.

## Open the layout on another computer

Clone with the application submodule:

```sh
git clone --recurse-submodules https://github.com/astarrf/EIT-cooling-design.git
cd EIT-cooling-design
```

If already cloned without submodules, run `git submodule update --init --recursive`.

The existing installation used Python 3.13.7 on Windows. Create a fresh environment rather than copying the old one:

```powershell
py -3.13 -m venv Optical-Layout-Designer/.venv
& ./Optical-Layout-Designer/.venv/Scripts/python.exe -m pip install -r Optical-Layout-Designer/requirements.txt
& ./Optical-Layout-Designer/.venv/Scripts/python.exe -m pip install -r Optical-Layout-Designer/web/requirements.txt
& './Start Optical Layout Designer.cmd' "$PWD/layouts/397nm_fiber_compact_v6/397nm_fiber_compact_v6.json"
```

The optional web dependencies match the original installation. See the upstream README for its platform-specific requirements. `Open Demo.cmd` opens the upstream example; `Start Optical Layout Designer.cmd` accepts a layout path.

To regenerate the new CAD and Gaussian artifacts, create a separate virtual environment and install [requirements-cad.txt](requirements-cad.txt). These are the directly used package versions from the generating environment. Per-board rebuild commands are in the linked guides. No Python environment is needed to inspect the delivered STEP, GLB, PNG or standalone viewer files.

## Generation and verification

Layout-generation scripts are stored alongside each revision. They use the pinned application and prior revision modules. Regeneration can overwrite generated files in that revision directory; save manual edits before running a generator. The v5 generator checks the hash of its frozen user-v4 input.

Workbook authoring uses `@oai/artifact-tool` supplied by the Codex spreadsheet runtime. This dependency and its `node_modules` junction are not distributed in this repository. The delivered `.xlsx` is directly usable in Excel without that runtime. Source scripts are retained for reproducibility in an environment with the bundled dependency.

The original workbook pipeline is `build_bom.mjs` → `translate_bom.mjs` → `finalize_translation.py` → `price_bom.mjs`. The final validation script, `check_priced_export.py`, uses the Python standard library and verifies cached totals, blank inventory handling, source-sheet preservation and Excel table filters. Running the full pipeline rebuilds the delivered workbook, so retain any later inventory or purchasing edits first.

Recorded geometry and serialization checks are design-review evidence. They do not establish actual AOM efficiency, optical mode matching, achieved fiber-coupling efficiency, ion-plane powers, complete mounting-hole compatibility, or installation access. Those remain subject to measurement and detailed assembly checks.

## Attribution

The layout editor is [FrankLyu/Optical-Layout-Designer](https://github.com/FrankLyu/Optical-Layout-Designer). Its own license and notices apply to the submodule. Manufacturer reference drawings and excerpts retain their original attribution; their links are recorded in the design notes and hardware-selection data.
