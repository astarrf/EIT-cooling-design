# Final combined breadboard design — compact V6

This is the last revision on the original 36 × 24 in (914.4 × 609.6 mm) platform, before the design was divided into two independent low-axis AOM boards. It retains the 240 mm DL pro allowance, an input FiberPort, five independent double passes, six outgoing fiber couplers and grouped D/P versus EIT power distribution. It uses a 49.8 mm nominal optical axis with post-mounted hardware.

- [Editable Optical Layout Designer project](397nm_fiber_compact_v6.json).
- [Review report](397nm_fiber_compact_v6_review.html).
- [Native layout PNG](397nm_fiber_compact_native.png) and [mechanical allowance PNG](397nm_fiber_compact_mechanical.png).
- [Geometry and Gaussian checks](verification.json), [application-load check](ui_verification.json), [component positions](component_positions.json), and [changes from V5](component_changes_v5_to_v6.json).
- [Prior V5 procurement workbook](../../outputs/01a1aac9-cce6-7050-be04-70d37f5289dc/397nm_Scheme_B_v5_BOM_EN.xlsx). This workbook predates V6 and the two independent boards; it is not an updated BOM for these versions.

![Combined breadboard V6](397nm_fiber_compact_mechanical.png)

Open the JSON using the repository's pinned Optical Layout Designer submodule. This version is a 2D layout with hardware allowances and a thin-lens Gaussian model. It is not a full manufacturer-CAD STEP assembly. The later independent D/P and EIT boards have their own STEP deliverables and different optical calculations.

The generator `build_fiber_compact_layout.py` uses the preserved V5 input in `saved_v5/` and the earlier V5/v4 source modules already in the repository. Save any manual changes before running it; it replaces the generated layout and verification files.
