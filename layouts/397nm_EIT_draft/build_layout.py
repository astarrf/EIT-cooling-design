"""397 nm five-double-pass draft for Optical Layout Designer (2026-11-05).

User choices: 1200 x 900 mm conventional post-mounted table; laser on table;
free-space outputs only, no fiber-coupling hardware yet. Preserve the original
Doppler/readout and pumping targets in the two supplied source images. Keep
the agreed -240 MHz laser reference and 115/120/about 180 MHz RF plan.

Path: DL pro (integrated isolator) -> cylindrical correction pair -> fused
silica wavemeter pickoff -> turning mirror -> five successive HWP/PBS taps.
Every tap feeds its own HWP + DP PBS + waist-matching lens + AOM + cat's-eye
lens + QWP + order selector + retro mirror. Return retraces the same optics
and exits the DP PBS down, then turns right to a free-space output.
The app's standard DP convention draws the forward chain once and starts a
separate return-output chain at the DP PBS. No extra AOM is implied.

The Doppler selector is the existing ELL15 rescue aperture, rather than a
new independent rescue fiber. Closed/selective: +1/+1 light. Open rescue:
allow 0/0 return, with AOM RF disabled as needed; acceptance, residual orders,
and the shared return alignment must be checked experimentally.

Provisional mechanics: 25 mm grid, generic 1/2-inch plate/mirror holders,
generic AOM housing, generic ELL15 iris symbol, 260 x 150 mm laser keepout.
Cat's-eye f = 100 mm with AOM-lens and lens-mirror distances each 100 mm;
the input waist lens and spacing are starting points, not an ABCD solution.
Nominal AOM beam diameters (from the referenced chat's 397 nm data):
100 um for TEM-110-25-397 and 50 um for TEM-200-50-397. These are NOT the
approximately 60 um ion waist from the original apparatus description.
The first-order angular offsets and zero-order mask position are abstracted;
this is an editable placement/topology draft, not a diffraction ray trace.
"""

from __future__ import annotations

import json
import os
import sys
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
APP_ROOT = HERE.parents[1] / "Optical-Layout-Designer"
sys.path.insert(0, str(APP_ROOT))
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
os.environ.setdefault("QT_QPA_FONTDIR", "C:/Windows/Fonts")
os.environ.setdefault("MPLCONFIGDIR", str(HERE / ".render-cache"))

from optolayout.model import Beam, Component, Layout, SchElement, SchLink, Table

W, H, NM = 1200.0, 900.0, 397.0
COLOR = "#7c3aed"
PM, HWP, QWP, PBS, LENS = "mirror_polaris_half", "hwp_half", "qwp_half", "pbs_half", "lens_1in"
ROWS = [240.0, 370.0, 500.0, 630.0, 760.0]
CHANNELS = [
    dict(key="D", name="Doppler / readout", model="TEM-110-25-397", rf=115.0, det=-10.0,
         diameter=100, target="At ions: cooling 26 uW; readout 270 uW; maximum about 400 uW; waist about 60 um (source definition). Rescue about 1 mW through the same output; unshifted laser -240 MHz. Future delivery: original non-PM fiber, then existing NPBS and common focusing lens."),
    dict(key="P", name="Optical pumping", model="TEM-110-25-397", rf=120.0, det=0.0,
         diameter=100, target="At ions: pumping about 20 uW; maximum about 200 uW; waist about 60 um (source definition); circular polarization at ions. Future delivery: original PM single-mode fiber, then HWP/PBS linear cleanup and HWP/QWP polarization setting before the existing NPBS and common focusing lens. The free-space output on this table is linear, not yet the ion polarization."),
    dict(key="E1", name="EIT sigma+ 1", model="TEM-200-50-397", rf=180.0, det=120.0,
         diameter=50, target="Provisional sigma+ channel assignment. RF baseline 180 MHz; example with B=3.5 G and the previously discussed Lambda system: about 183.27 MHz. Final transition, polarization, ion waist, and power remain to be specified. Phase-coherent RF references required across EIT channels."),
    dict(key="E2", name="EIT sigma+ 2", model="TEM-200-50-397", rf=180.0, det=120.0,
         diameter=50, target="Provisional second sigma+ channel; same RF as E1 only if driving the same transition. RF baseline 180 MHz; previous B=3.5 G example about 183.27 MHz. Final geometry, ion waist, and power remain to be specified. Phase-coherent RF references required across EIT channels."),
    dict(key="E3", name="EIT pi", model="TEM-200-50-397", rf=180.0, det=120.0,
         diameter=50, target="Provisional pi channel assignment. RF baseline 180 MHz; previous B=3.5 G Lambda example about 178.36 MHz. Final transition, polarization, ion waist, and power remain to be specified. Phase-coherent RF references required across EIT channels."),
]
PART_NUMBERS: dict[str, str] = {}


def build():
    """Return the repository clearance-checker parts/chains interface."""
    parts, chains = {}, []

    def part(eid, kind, typ, label, x, y, angle=0, notes="", pn=""):
        parts[eid] = (kind, typ, label, float(x), float(y), float(angle), notes)
        PART_NUMBERS[eid] = pn or {"hwp": "397 nm HWP (TBD)", "qwp": "397 nm QWP (TBD)", "pbs": "397 nm PBS (TBD)"}.get(kind, "397 nm optic (TBD)")
        return eid

    def mirror(eid, label, x, y, notes=""):
        return part(eid, "mirror", PM, label, x, y, notes=notes,
                    pn="397 nm mirror / half-inch mount")

    def marker(eid, label, x, y, notes):
        return part(eid, "laser", "beam_entry", label, x, y, notes=notes,
                    pn="Free-space interface")

    part("laser", "laser", "laser", "397 nm DL pro", 250, 100,
         notes="Toptica DL pro with integrated 30 dB isolator, per original apparatus text. Laser detuning -240 MHz. Laser keepout x=20..280, y=25..175 mm is provisional; model artwork is 160 x 120 mm. Measure the actual head and connector/cable envelope before fixing placement.",
         pn="TOPTICA DL pro 397 nm; integrated isolator")
    part("cyl1", "lens", LENS, "CYL1", 320, 100,
         notes="Existing cylindrical beam-correction optics; generic round lens symbol. Preserve existing optical settings; focal length and orientation not supplied.",
         pn="Existing cylinder lens 1")
    part("cyl2", "lens", LENS, "CYL2", 380, 100,
         notes="Existing cylindrical correction train. Two symbols reserve the region; confirm actual lens count, focal lengths and spacings.",
         pn="Existing cylinder lens 2 (TBD)")
    part("wm_pick", "bs", "bs", "WM pickoff", 440, 100,
         notes="Existing fused-silica window weak reflection to wavemeter. Cube symbol is a stand-in: this is NOT a 50:50 beamsplitter. Pickoff ratio unchanged from existing system.",
         pn="Fused-silica window pickoff; existing")
    mirror("wm_m", "M-WM", 440, 35, "Wavemeter sample turning mirror; coupling hardware deferred.")
    marker("wm_out", "To wavemeter", 570, 35, "Free-space handoff to existing wavemeter fiber coupling; coupler intentionally omitted.")
    mirror("bus_in", "M-BUS", 650, 100, "Turns corrected, sampled 397 nm beam down the distribution bus.")
    bus = ["laser", "cyl1", "cyl2", "wm_pick", "bus_in"]
    chains.append(["wm_pick", "wm_m", "wm_out"])

    for ch, y in zip(CHANNELS, ROWS):
        k = ch["key"]
        label = ch["name"]
        hw = part(f"tap_h_{k}", "hwp", HWP, f"H-T{k}", 650, y - 40, 90,
                  f"Adjusts the fraction of remaining bus power sent to {label}. Set splitting from measured loss budget, not equal powers by default.")
        ps = part(f"tap_p_{k}", "pbs", PBS, f"TAP-{k}", 650, y, 0,
                  f"Independent passive tap for {label}: reflected branch goes left; transmitted remainder continues down the bus. AOM RF switching does not reallocate the bus powers.")
        bus += [hw, ps]
        part(f"h_{k}", "hwp", HWP, f"H-{k}", 595, y, 0,
             f"Sets linear polarization entering {ch['model']} / DP PBS. Distinct from bus power-setting HWP.")
        part(f"pbs_{k}", "pbs", PBS, f"DP-{k}", 545, y, 90,
             "DP input comes from the right and transmits left. Returning +1/+1 light travels right and reflects DOWN after double traversal of QWP. PBS diagonal explicitly fixed for the RETURN direction; the apparent down-going branch is not a first-pass split.")
        part(f"focus_{k}", "lens", LENS, f"LF-{k}", 440, y, 180,
             f"Waist-matching lens reserve, nominal starting f=100 mm at 100 mm before AOM. Target AOM beam DIAMETER {ch['diameter']} um from referenced 397 nm sheet. Final prescription requires measured input Gaussian q parameter, M2, and a round-trip calculation; do not identify this with the 60 um waist at ions.",
             pn="397 nm LF; f=100 mm (TBD)")
        part(f"aom_{k}", "aom", "aom", f"{k}-{110 if k in ('D','P') else 200}", 340, y, 180,
             f"Brimrose {ch['model']}; +1/+1 double pass. RF baseline {ch['rf']:g} MHz; output detuning -240+2f_RF={ch['det']:+g} MHz without Zeeman correction. Nominal beam diameter in crystal {ch['diameter']} um. Generic 25 x 66 mm housing is NOT verified Brimrose CAD. {ch['target']} Measured efficiency versus RF and orthogonal return polarization still required.",
             pn=f"Brimrose {ch['model']}")
        part(f"cat_{k}", "lens", LENS, f"LC-{k}", 240, y, 180,
             "Cat's-eye lens f=100 mm provisional. AOM-to-lens=100 mm; lens-to-retro=100 mm. Nominal optic axis is the zero-order axis; actual first-order lateral offset and selector aperture are not resolved in this placement draft.",
             pn="397 nm LC; f=100 mm (TBD)")
        part(f"q_{k}", "qwp", QWP, f"Q-{k}", 210, y, 180,
             "397 nm QWP traversed twice. Set for orthogonal linear polarization on the return; verify Brimrose return-pass efficiency.")
        if k == "D":
            part(f"sel_{k}", "iris", "iris", "ELL15", 175, y, 180,
                 "Existing electrically adjustable zero-order selection aperture. Select +1 for Doppler/readout; open to admit unshifted 0/0 rescue return. Rescue target about 1 mW at ions; bare laser detuning -240 MHz, user-confirmed replacement of old approximately -200 MHz reference. Preserve shared output. Coordinate RF-off state and aperture; check clipping and unwanted mixed orders. Generic iris drawing; conservative 50 x 50 mm keepout used in separate check.",
                 pn="Thorlabs ELL15; existing rescue aperture")
        else:
            part(f"sel_{k}", "iris", "iris", f"SEL-{k}", 175, y, 180,
                 "First-order selection iris / opaque mask, with zeroth order blocked. Final stop center and aperture are set from actual diffracted-beam separation; center in this layout is a topology placeholder.",
                 pn="397 nm order selector / opaque zero-order stop")
        mirror(f"retro_{k}", f"R-{k}", 140, y,
               "Retro mirror; 100 mm after cat's-eye lens. Returns selected first-order beam through the same lens, QWP, AOM and waist lens. Tune lens spacing and mirror angle during alignment.")
        chains.append([ps, f"h_{k}", f"pbs_{k}", f"focus_{k}", f"aom_{k}",
                       f"cat_{k}", f"q_{k}", f"sel_{k}", f"retro_{k}"])
        mirror(f"out_m_{k}", f"M-OUT-{k}", 545, y + 50,
               "Turns the PBS-separated RETURN beam right to free-space handoff. Further steering and fiber coupling are deferred.")
        marker(f"out_{k}", f"OUT-{k} / RF {ch['rf']:g}", 890, y + 50,
               f"{label}. FREE-SPACE OUTPUT, not ion-plane power. {ch['target']} Ion-target powers must be divided by measured downstream throughput to determine required power here. No fiber coupler drawn.")
        chains.append([f"pbs_{k}", f"out_m_{k}", f"out_{k}"])
    part("bus_dump", "dump", "dump", "BUS dump", 650, 855, 90,
         "Terminate unused bus power after the final PBS. Last branch also has HWP/PBS, as requested.", pn="UV-compatible beam dump")
    bus.append("bus_dump")
    chains.append(bus)
    return parts, chains


def make_layout(parts, chains):
    lay = Layout(table=Table(name="397 nm | 5 double passes | 2x110 + 3x200 | DRAFT v1",
                             width=W, height=H, hole_pitch=25.0, hole_offset=12.5))
    for eid, (kind, typ, label, x, y, angle, notes) in parts.items():
        fixed = eid.startswith("pbs_") or typ == "beam_entry"
        pn = PART_NUMBERS[eid]
        lay.schematic.elements[eid] = SchElement(id=eid, kind=kind, x=x*2, y=y*2,
            angle=angle, label=label, notes=notes, part=typ, part_number=pn, auto_angle=not fixed)
        lay.components[f"c_{eid}"] = Component(id=f"c_{eid}", type=typ, x=x, y=y,
            angle=angle, label=label, notes=notes, part_number=pn, sch_id=eid,
            pinned=True, auto_angle=not fixed)
    for chain in chains:
        for a, b in zip(chain, chain[1:]):
            eid = f"k_{a}_{b}"
            desc = "return output +2f_RF (0/0 rescue possible on D)" if a.startswith("pbs_") and b.startswith("out_m_") else "397 nm"
            lay.schematic.links[eid] = SchLink(id=eid, source=a, target=b, color=COLOR,
                                              wavelength_nm=NM, label=desc)
            lay.beams[eid] = Beam(id=eid, source=f"c_{a}", target=f"c_{b}",
                                 color=COLOR, wavelength_nm=NM, label=desc)
    return lay


def verify_and_render(lay, parts, chains):
    from PySide6.QtCore import QRectF, Qt
    from PySide6.QtGui import QColor, QFont, QPen, QBrush
    from PySide6.QtWidgets import QApplication, QGraphicsRectItem, QGraphicsTextItem
    from optolayout.scene import LayoutScene
    from optolayout.schematic import SchematicScene
    from optolayout.app import export_scene
    from optolayout.symbols import SYMBOLS
    from tools import check_clearance as cc

    app = QApplication.instance() or QApplication([])
    scene = LayoutScene(lay)
    scene.sync_from_schematic()
    scene.show_coords = False
    scene.show_ratsnest = False
    scene.layout_annotations()
    app.processEvents()
    output = HERE / "397nm_5DP_110_200_v1.json"
    lay.save(output)
    assert Layout.load(output).to_dict() == lay.to_dict()
    assert Counter(c.part_number for c in lay.components.values() if c.type == "aom") == {
        "Brimrose TEM-110-25-397": 2, "Brimrose TEM-200-50-397": 3}
    assert sum(c.type.startswith("fiber") for c in lay.components.values()) == 0
    assert len([k for k in lay.schematic.elements if k.startswith("out_") and not k.startswith("out_m_")]) == 5
    assert all(b.source in lay.components and b.target in lay.components for b in lay.beams.values())
    assert all(lay.components[f"c_pbs_{c['key']}"] .angle == 90 for c in CHANNELS)
    geometric = cc.check(parts, chains, W, H)

    # A second check uses actual app orientations and conservative replacement
    # envelopes for the unknown laser, AOM package, and ELL15 housing.
    rects = {}
    for cid, c in lay.components.items():
        if not SYMBOLS[c.type].physical:
            continue
        import math
        a = math.radians(c.angle)
        ux = (math.cos(a), -math.sin(a))
        uy = (-ux[1], ux[0])
        if cid == "c_laser":
            fp = (-230, 30, -75, 75)
        elif c.type == "aom":
            fp = (-25, 25, -45, 45)
        elif cid == "c_sel_D":
            fp = (-25, 25, -25, 25)
        else:
            r = SYMBOLS[c.type].bounds
            fp = (r.left(), r.right(), r.top(), r.bottom())
        rects[cid] = (c.x, c.y, ux, uy, fp)
    envelope_issues = []
    ids = list(rects)
    for i, a in enumerate(ids):
        for b in ids[i+1:]:
            if cc.overlap(rects[a], rects[b]):
                envelope_issues.append(["envelopes touch", a, b])
    for beam in lay.beams.values():
        p = lay.components[beam.source]
        q = lay.components[beam.target]
        for cid, r in rects.items():
            if cid not in (beam.source, beam.target) and cc.seg_hits(r, (p.x, p.y), (q.x, q.y)):
                envelope_issues.append(["beam through envelope", beam.id, cid])
    for cid, r in rects.items():
        if any(not (0 <= x <= W and 0 <= y <= H) for x, y in cc.corners(r)):
            envelope_issues.append(["envelope off board", cid])
    report = dict(table_mm=[W, H], component_count=len(lay.components),
                  physical_component_count=sum(SYMBOLS[c.type].physical for c in lay.components.values()),
                  beam_segments=len(lay.beams), aom_models=dict(Counter(c.part_number for c in lay.components.values() if c.type == "aom")),
                  free_space_science_outputs=5, fiber_couplers=0,
                  repository_clearance_issues=geometric, app_overlap_component_ids=sorted(scene.clashes),
                  conservative_envelope_issues=envelope_issues,
                  cat_eye_distances_mm={c["key"]:[100,100] for c in CHANNELS},
                  serialization_round_trip="passed", status="draft geometry checked; no optical power or diffraction simulation",
                  limitations=["Generic AOM and iris artwork, not manufacturer CAD", "Input mode matching and beam powers unvalidated", "Ion delivery optics deferred; target powers are not measurements", "Zero/first order separation abstracted; ELL15 rescue alignment needs validation"])
    (HERE / "verification.json").write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    export_scene(scene, str(HERE / "397nm_layout_native.png"), px_per_mm=2)
    export_scene(scene, str(HERE / "397nm_layout_native.svg"))

    # Explanatory overlay for the exported review image only. The native JSON
    # retains all component notes, whereas the overlay is not an app feature.
    def box(x,y,w,h,fill="#f8fafc",stroke="#cbd5e1",dash=False):
        it = QGraphicsRectItem(x,y,w,h)
        pen = QPen(QColor(stroke), .7)
        if dash: pen.setStyle(Qt.DashLine)
        it.setPen(pen); it.setBrush(QBrush(QColor(fill)))
        it.setZValue(-.2); scene.addItem(it)
        return it

    def text(x,y,w,s,size=8,color="#1e293b",bold=False):
        it = QGraphicsTextItem()
        f = QFont("Segoe UI"); f.setPixelSize(size); f.setBold(bold)
        it.setFont(f); it.setDefaultTextColor(QColor(color)); it.setTextWidth(w)
        it.setPlainText(s); it.setPos(x,y); it.setZValue(20); scene.addItem(it)
        return it

    box(20,25,260,150,"#fafafa","#94a3b8",True).setZValue(-.5)
    text(28,163,245,"Provisional laser envelope; integrated isolator",7,"#475569")
    text(695,30,475,"397 nm  /  five independent double passes",17,"#0f172a",True)
    text(695,60,475,"1200 x 900 mm | post mounts | free-space draft v1",10)
    text(695,85,475,"Laser reference -240 MHz. All AOMs use +1 / +1.\nSequential HWP + PBS taps set independent branch powers.\nForward / return paths share the same axis (return omitted).",9)
    box(950,180,225,655,"#f8fafc","#cbd5e1",True)
    text(958,187,208,"OUTPUT TARGETS / FUTURE DELIVERY",9,"#475569",True)
    panels = [
        ("DOPPLER / READOUT", "RF 115 MHz -> -10 MHz\nAT IONS: 26 uW cooling\n270 uW readout | max ~400 uW\nwaist ~60 um (original definition)\nELL15 rescue: ~1 mW, -240 MHz", "#1d4ed8"),
        ("OPTICAL PUMPING", "RF 120 MHz -> 0 MHz\nAT IONS: ~20 uW pumping\nmax ~200 uW | waist ~60 um\nCircular polarization at ions\nRetain PM delivery / polarization chain", "#b45309"),
        ("EIT sigma+ 1", "RF baseline 180 MHz -> +120 MHz\n3.5 G example: RF ~183.27 MHz\nTEM-200-50-397\nPower / ion waist / delivery TBD", "#047857"),
        ("EIT sigma+ 2", "RF baseline 180 MHz -> +120 MHz\nSame transition as E1: same RF\nTEM-200-50-397\nPower / ion waist / delivery TBD", "#047857"),
        ("EIT pi", "RF baseline 180 MHz -> +120 MHz\n3.5 G example: RF ~178.36 MHz\nTEM-200-50-397\nPower / ion waist / delivery TBD", "#047857"),
    ]
    for ch, y, (title,body,col) in zip(CHANNELS,ROWS,panels):
        text(35,y-55,520,f"{ch['key']}  |  {ch['name']}  |  {ch['model']}",11,col,True)
        text(720,y-5,205,"Adjustable share of remaining power",8,"#64748b")
        text(665,y+65,270,"FREE-SPACE HANDOFF -> coupling added later",8,"#475569")
        text(958,y-24,208,title,10,col,True)
        text(958,y-7,208,body,8)
    text(28,855,570,"LF: waist matching (provisional) | LC: cat's-eye f=100 mm\nAOM-LC = LC-retro = 100 mm. Order spacing is not drawn to scale.",8,"#475569")
    text(715,850,465,"Power numbers are ion-plane requirements, not simulated output.\nGeneric mechanical proxies; no finalized hole or procurement drawing.",8,"#475569")
    export_scene(scene, str(HERE / "397nm_layout_review.png"), px_per_mm=2)
    export_scene(scene, str(HERE / "397nm_layout_review.svg"))
    sch_scene = SchematicScene(scene.undo)
    sch_scene.set_layout(lay)
    export_scene(sch_scene, str(HERE / "397nm_schematic.png"), px_per_mm=1)
    export_scene(sch_scene, str(HERE / "397nm_schematic.svg"))
    print(json.dumps(report, ensure_ascii=False, indent=2))
    if geometric or scene.clashes or envelope_issues:
        raise SystemExit("Clearance review required")


if __name__ == "__main__":
    parts, chains = build()
    verify_and_render(make_layout(parts, chains), parts, chains)
