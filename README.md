# 397 nm EIT Cooling Optical Design

Optical layouts and procurement planning for five 397 nm double-pass AOM channels: Doppler cooling/readout, optical pumping, and three EIT channels. The current working design is **Scheme B, mechanical review v5**, on a **36 × 24 in breadboard**.

## Start here

| Deliverable | File |
| --- | --- |
| Current editable Scheme B layout | [397nm_schemeB_Thorlabs_v5.json](layouts/397nm_schemeB_mechanical_v5/397nm_schemeB_Thorlabs_v5.json) |
| Current layout and mechanical allowances | [Mechanical review PNG](layouts/397nm_schemeB_mechanical_v5/397nm_schemeB_mechanical_review.png) · [SVG](layouts/397nm_schemeB_mechanical_v5/397nm_schemeB_mechanical_review.svg) |
| English BOM with reference prices and Budget Review | [397nm_Scheme_B_v5_BOM_EN.xlsx](outputs/01a1aac9-cce6-7050-be04-70d37f5289dc/397nm_Scheme_B_v5_BOM_EN.xlsx) |
| Hardware selections | [hardware_selection.json](layouts/397nm_schemeB_mechanical_v5/hardware_selection.json) |
| Detailed mechanical review, Chinese | [HTML report](layouts/397nm_schemeB_mechanical_v5/方案B_Thorlabs选型与安装审查.html) |
| Preserved Scheme A versus Scheme B comparison | [Comparison PNG](layouts/397nm_long_edge_v4/397nm_layout_A_vs_B.png) · [Notes](layouts/397nm_long_edge_v4/两种布局对比.md) |
| Public reference-price evidence | [price_evidence.json](outputs/01a1aac9-cce6-7050-be04-70d37f5289dc/bom_work/price_evidence.json) |

![Scheme B mechanical review](layouts/397nm_schemeB_mechanical_v5/397nm_schemeB_mechanical_review.png)

## Current design basis

- 914.4 × 609.6 mm honeycomb breadboard with imperial 1/4-20 holes.
- A 240 mm TOPTICA DL pro laser head is included on the board.
- The first HWP/PBS splits the source into a Doppler/pumping group and a separate EIT group. Five double passes are arranged along the long edge.
- Two Brimrose TEM-110-25-397 AOMs serve Doppler and pumping; three TEM-200-50-397 AOMs serve EIT.
- Bare-laser offset: −240 MHz. Initial RF values: 115 MHz Doppler, 120 MHz pumping, approximately 180 MHz EIT. Under the +1/+1 double-pass convention, output offsets are approximately −10, 0, and +120 MHz respectively.
- Five science fiber-input assemblies plus one wavemeter fiber input are included. Trap-side output collimators are outside this board BOM.
- Cylindrical lenses are omitted in the current revision. The lens estimate assumes an approximately collimated 1 mm input 1/e² beam diameter, pending measurement.
- The current layout contains 93 optical positions and 92 drawn beam segments. Return paths follow the editor's double-pass drawing convention.

Earlier revisions deliberately retain their original assumptions. Use v5 for current work; the older 1200 × 900 mm free-space draft and the 300 mm laser allowance in v3 are historical.

## Preliminary procurement budget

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

- `layouts/397nm_schemeB_mechanical_v5/`: current layout, saved user v4 input, hardware selections, mechanical review, generator, and recorded checks.
- `layouts/397nm_long_edge_v4/`: long-edge Scheme B and the preserved Scheme A comparison.
- Other `layouts/` directories: v1–v3 design history, supporting calculations, and reference extracts.
- `outputs/01a1aac9-cce6-7050-be04-70d37f5289dc/`: English priced workbook and the original Chinese workbook. The Chinese file predates the English pricing update.
- `outputs/.../bom_work/`: workbook source data, authoring scripts, pricing evidence and checks. The `before_pricing.xlsx` file is the frozen input used by the pricing builder and its validation.
- `verification/`: historical application-installation metadata and dependency versions.
- `Optical-Layout-Designer/`: upstream application as a Git submodule, pinned to commit `64c6f3eafc1e6cfa8da487355f51d857f1c45b4d`.

Local environments, dependency caches, logs, generated Python bytecode and workstation shortcuts are excluded from Git.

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
& './Start Optical Layout Designer.cmd' "$PWD/layouts/397nm_schemeB_mechanical_v5/397nm_schemeB_Thorlabs_v5.json"
```

The optional web dependencies match the original installation. See the upstream README for its platform-specific requirements. `Open Demo.cmd` opens the upstream example; `Start Optical Layout Designer.cmd` accepts a layout path.

## Generation and verification

Layout-generation scripts are stored alongside each revision. They use the pinned application and prior revision modules. Regeneration can overwrite generated files in that revision directory; save manual edits before running a generator. The v5 generator checks the hash of its frozen user-v4 input.

Workbook authoring uses `@oai/artifact-tool` supplied by the Codex spreadsheet runtime. This dependency and its `node_modules` junction are not distributed in this repository. The delivered `.xlsx` is directly usable in Excel without that runtime. Source scripts are retained for reproducibility in an environment with the bundled dependency.

The original workbook pipeline is `build_bom.mjs` → `translate_bom.mjs` → `finalize_translation.py` → `price_bom.mjs`. The final validation script, `check_priced_export.py`, uses the Python standard library and verifies cached totals, blank inventory handling, source-sheet preservation and Excel table filters. Running the full pipeline rebuilds the delivered workbook, so retain any later inventory or purchasing edits first.

Recorded geometry and serialization checks are design-review evidence. They do not establish actual AOM efficiency, optical mode matching, achieved fiber-coupling efficiency, ion-plane powers, complete mounting-hole compatibility, or installation access. Those remain subject to measurement and detailed assembly checks.

## Attribution

The layout editor is [FrankLyu/Optical-Layout-Designer](https://github.com/FrankLyu/Optical-Layout-Designer). Its own license and notices apply to the submodule. Manufacturer reference drawings and excerpts retain their original attribution; their links are recorded in the design notes and hardware-selection data.
