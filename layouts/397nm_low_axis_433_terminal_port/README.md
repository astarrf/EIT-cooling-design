# 397 nm EIT board · Rev 3

## Select the terminal configuration

| Assembly to open in Inventor | Terminal hardware |
|---|---|
| EIT_433_rev3_dump.step | The lab's printed dump intercepts the residual beam after the E3 shared PBS. The STEP marks the beam interception point. |
| EIT_433_rev3_future.step | One fold mirror replaces the printed dump and feeds a CFC5A-A in the CFC-compatible upright FiberPlateRevD. |

Open the desired STEP in Inventor using **Convert Model → Assembly** with solids enabled and the import unit set to millimetres. Save the resulting IAM and IPT files together. Both assemblies use the same machined plate. The three EIT channels are present for planning. E2 and E3 are in the first build, and the E1 hardware remains deferred. The new terminal mirror, collimator and associated hardware are future equipment. Current procurement adds no optical hardware. The dump and mirror share a receiver and are fitted one at a time.

## Terminal installation

The residual light travels from the E3 shared PBS at (326, 100) along −Y to the existing dump point at (326, 49). The future mirror turns it along −X. The CFC mechanical front is at (295, 49), 31 mm from the reflecting surface along the outgoing ray. All these points are on the Z = 12.7 mm optical axis. The fiber plug faces the X = 0 end of the plate.

| Interface | Saved geometry and coordinates, mm |
|---|---|
| Printed dump / future mirror foot | One blind M4 × 0.7 tapped receiver at (335.912, 39.088). Full thread depth 6.4. Full-diameter drill depth 8.2 from the finished top face. |
| CFC clamp | Use the existing CFC-compatible FiberPlateRevD with a Ø14.85 bore and collar relief. The two lock screws are accessed from +Y. |
| Clamp mounting | Two Ø3.4 through-clearances at (282.489, 39.067) and (282.489, 65.067); Ø5.7 counterbores are on the underside. Screws enter from below into the clamp. |
| Clamp seat | X = 277.476…287.501, Y = 26.017…77.317. |
| Board / cabinet | X = 0…450, Y = 15…448. Y is the rack-width direction. Centering this 433 mm board in 443 mm of internal clear width gives 5 mm per side. |

The model identifies the original dump interception point. The printed dump body and cabinet end panel are lab-specific. Keep the incident beam at the stated intercept and use the shared tapped receiver for the printed foot. The CFC metal body reaches X = 277.917. The rear FC/APC axis tilts about 4° upwards toward −X. The fit check uses a Ø12 × 40 mm connector envelope and a 20 mm forward insertion / withdrawal stroke. The connector envelope fits inside the plate outline. Route the flexible patch lead to suit the actual enclosure exit and patch-cord bend radius. The drawing and checks use nominal CAD dimensions. Fiber launch efficiency requires bench alignment and measurement.

## Assembly checks

| Check with the optional output fitted | Result from the exported STEP solid |
|---|---|
| Nearest separate optical station | 10.43 mm clear in the nominal assembly. |
| E3 slide travel | At least 6.05 mm to new hardware throughout the checked travel. |
| Side-lock access | Both Ø3 × 40.1 mm tool envelopes fit from +Y. Nearest external hardware is 17.13 mm away. |
| Removing the CFC | Unplug the fiber and retract the two side-lock tips. A 20 mm forward stroke clears the future mirror mount by 3.52 mm. Nominal radial clearance through the modified clamp is 0.058 mm. Verify the finished bore and barrel fit before assembly. |
| Connector | The Ø12 × 40 mm envelope along the FC/APC axis clears adjacent hardware by 23.57 mm and the plate outline by 28.00 mm. |
| Beam through to the nominal CFC lens plane | Ø3 mm probe clears the PBS holder by 2.95 mm, the fold mount by 4.12 mm, and the CFC entrance bore by 1.50 mm. |
| Machining | At least 6.90 mm separates the new cuts from existing machining at overlapping depths. The nearest new cut is 11.02 mm from the plate edge. |

## Files

- board_top.png shows the full board with the optional terminal output installed.
- terminal_detail.png compares the present and future terminal configurations at the same scale.
- state_check.json records the parent and output STEP digests, component counts, shared-plate geometry and the new cut features.
- terminal_verification.json records the mechanical and optical geometry checks. install_clearance.json records the forward installation sweep and connector clearance.
- The two station plans and CAD manifests describe the respective equipment states. The separate Optiverse ZIP contains both optical scenes and their assets. Extract the entire ZIP and open 01_Current_dump.optiverse.json or 02_Future_output.optiverse.json through File → Open Assembly. Both scenes were reopened in Optiverse 0.3.4. Its native chief rays reach the planned terminal and the existing WM and E1–E3 ports.
