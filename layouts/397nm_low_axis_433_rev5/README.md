# 397 nm EIT board · Rev 5

Each double-pass output leaves its shared PBS, reflects from steering mirrors M1 and M2, passes through its output half-wave plate (HWP), and enters a CFC5A-A fiber collimator. The first build equips E2 and E3 and uses the lab-printed dump. The CAD includes E1 so its installation space and mounting holes can be checked before fabrication.

| Downloads | Contents |
|---|---|
| [Complete Inventor assembly with dump](EIT_433_rev5_Inventor_dump.zip) | Complete multi-component STEP assembly with the dump interception point and the mounting features for a later output. |
| [Complete Inventor assembly with future output](EIT_433_rev5_Inventor_future.zip) | Same plate fitted with the terminal mirror and collimator. |
| [Machining parts](EIT_433_rev5_Machining.zip) | Single-solid STEP models of the Rev 5 baseplate and the Rev 4 one-piece AOM translator used on this board. |
| [Portable Optiverse scenes](EIT_433_rev5_Optiverse.zip) | Both terminal configurations, with the revised optical paths and their assets. |
| [Board plan](board_top.png) · [Three output details](output_detail.png) | Scaled top views. E1 is drawn with a dashed optical path. |

In Inventor, extract the chosen assembly ZIP and import its STEP using **Convert Model → Assembly**, with solid bodies enabled and units set to millimeters. For Optiverse, extract the entire Optiverse ZIP, keep its assets folder beside the scenes, and use **File → Open Assembly**.

## Output placement

All three final beam segments travel in +X at Z = 12.7 mm. X and Y are measured from the original CAD datum. The board spans X = 0 to 475 mm and Y = 15 to 448 mm.

| Output | Beam Y (mm) | M2 reflecting surface X (mm) | HWP mount datum X (mm) | CFC front X (mm) |
|---|---:|---:|---:|---:|
| E1, reserved | 253 | 386 | 404 | 443 |
| E2, first build | 160 | 386 | 404 | 443 |
| E3, first build | 52 | 386 | 404 | 443 |

The M2 surface and HWP mount datum are 18 mm apart. The HWP mount datum and CFC front face are 39 mm apart. The crystal sits inside its mounted cell. The STEP places the last crystal face 29.92 mm before the CFC front. The three output RSP05 mounts use #8-32 studs and nuts in underside recesses. The revised blank has the bores and underside recesses at the new HWP positions.

The exported assemblies were reopened and checked at each output. A 360° rotation envelope around the HWP has at least 6.87 mm of clearance to the second mirror mount with its adjusters at the modeled settings. A 20 mm forward removal stroke for each science CFC leaves at least 3.87 mm to the HWP assembly. A 3 mm diameter beam centered on the nominal reflected ray clears the waveplate cell and the collimator entrance. Mode-specific results are included as `mechanical_checks_dump.json` and `mechanical_checks_future.json`.

## Board and rack

The plate measures **433 mm across the rack × 475 mm front to back × 11.4247 mm thick**. The additional 25 mm lies at the +X fiber end. The input, wavemeter and three EIT CFC front faces remain aligned at X = 443 mm. The separate future terminal port faces the opposite end. The rack hold-down pattern measures **406.4 mm across × 381 mm front to back**, with X centers at 25.4 and 406.4 mm and Y centers at 25.4 and 431.8 mm.

The modeled straight FC/APC connector envelope projects about 25.4 mm beyond the fiber edge. A closed enclosure therefore needs about **500.4 mm** from the X = 0 board edge to the inside of that end panel, plus space for the actual cable bend. A panel opening can accommodate the connector overhang. The measured 443 mm enclosure width establishes the lateral clearance. The available depth and cable exits still require comparison with the actual enclosure.

![Three output paths with both steering mirrors upstream of the HWP](output_detail.png)
