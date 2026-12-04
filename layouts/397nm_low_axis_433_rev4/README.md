# 397 nm EIT board · Mechanical Rev 4

Rev 4 secures the six half-wave plates and three quarter-wave plates from below and replaces the two-piece support under each AOM with a single, interchangeable yaw translator. The 433 × 450 mm layout includes all three EIT channels. E2 and E3 are the first build. E1 has its own set of mounting features for later installation.

| File | Contents |
|---|---|
| [Inventor with dump](EIT_433_rev4_Inventor_dump.zip) · [Inventor with future output](EIT_433_rev4_Inventor_future.zip) | Each ZIP contains its complete STEP assembly, station plan, drawings and verification records. In Inventor open the chosen STEP using **Convert Model → Assembly** and millimetres. |
| [Machining models](EIT_433_rev4_Machining.zip) | Individual single-solid STEP files for the baseplate and one AOM translator. Machine three copies of the translator for the fully populated board. |
| [Optiverse scenes](EIT_433_rev4_Optiverse.zip) | Extract the entire ZIP. Choose **File → Open Assembly** and open `01_Current_dump.optiverse.json` or `02_Future_output.optiverse.json`. |
| [Mechanical detail](mechanical_details.png) · [Board plan](board_top.png) · [Terminal detail](terminal_detail.png) | Sections of the revised parts, positions of the three channels, and the two alternative terminal configurations. |

## Waveplate fixing

The nine RSP05 feet already provide an imperial 8-32 female mounting thread. Rev 3 modeled only a Ø4.4 mm clearance hole beneath each foot. Rev 4 adds the recessed nut, the matching stud, the socket access and the threaded engagement in the foot. These dimensions apply to the imperial RSP05. [Thorlabs RSP05 catalog drawing and specification](https://www.thorlabs.com/catalogpages/V21/290.pdf)

| Item | Nominal geometry at all nine positions |
|---|---|
| Baseplate | Ø4.4 mm through clearance. From the underside, machine a flat-bottom Ø16.00 mm counterbore to 6.70 mm depth. |
| Stud | Flat-ended #8-32 UNC × 1/2 in (12.70 mm). Set 4.00 mm engagement into the RSP05, measured from its seating face, with 8.70 mm of stud projecting below the foot. |
| Nut and tool | #8-32 hex nut, 11/32 in across flats and 1/8 in thick. Use a thin-wall 11/32 in socket with outside diameter at most 15 mm. |
| Setup | Fit the stud to the measured depth, seat the RSP05 squarely on the deck and hold its orientation while tightening the nut from below. Both stud and nut clear the underside so the board can sit flat. |

The plate is 11.4247 mm thick. The recess leaves 4.7247 mm between its floor and the top face. The nominal stud projects 0.80 mm beyond the nut and remains 2.72 mm inside the underside of the board. Allow access beneath the plate during assembly. The catalog identifies the thread size. The 4.00 mm engagement is a design value checked against the supplier CAD. Verify usable depth on the actual RSP05 before tightening.

## One-piece AOM translator

| Feature | Geometry |
|---|---|
| Blank | 60 × 60 × 7.7753 mm nominal, with 2.54 mm corner radii. The former 6.7000 mm carrier and 1.0753 mm shim are replaced by this single part. |
| Datums | In the individual translator STEP the yaw-pivot center is X = Y = 0 and the seating face is Z = 0. In the full assembly this face is at Z = −1.2753 mm and the AOM-foot seating surface is at Z = +6.5000 mm. |
| Fixing and adjustment | Two 4-40 threaded holes hold the AOM foot. The Ø3.302 mm bore fits the Ø3 mm dowel. Two 4.445 mm wide arc slots on a 29.5275 mm centerline radius accept the M3 clamps. The holes and bosses that keyed the former shim are eliminated. |
| Optical position | At nominal yaw the modeled AOM bore is Ø3 mm on the Z = 12.700 mm optical centerline. Across ±4° of yaw, allowing for pivot play and nearby slide travel, the conservative clearance to the closest neighboring station is 12.19 mm. The two head screws engage by 4.2375 mm. |

## Terminal configurations

The printed dump and the future mirror share the M4 × 0.7 receiver at (335.912, 39.088) mm. The future mirror folds the light at (326, 49) mm and feeds the CFC5A-A at (295, 49) mm. Their separation along the outgoing ray is 31 mm. Both models include the same terminal machining.

## Verification and scope

Both assembly STEP files were reopened and compared with the Rev 3 optical datums. The assembly package includes the stud and nut fit checks, translator travel, mounting interfaces, optical routes and the two Optiverse scene checks. The individual machining STEP files were also reopened as single solids. The 3D-printed dump is represented by its beam interception point. Actual machining tolerances, tightening torque, beam alignment and fiber coupling depend on the hardware used in the lab.