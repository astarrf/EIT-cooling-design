"""397 nm fiber-fed compact Scheme B v6, 2026-11-10.

User requested the compact option in Optical Layout Designer: PAF2A-5A,
150/75 mm class focusing lenses, shorter cats where the hardware permits.
Retain the 36 x 24 inch, 1/4-20 post-mounted board, 240 mm DL pro, grouped
D/P and EIT distribution, five independent DPs and six outgoing fibers.
Use the live saved v5 as a frozen source. A new input FiberPort is separate
from those six output couplers. The input cable is a logical fiber link,
not a straight free-space ray in the native editor.

Model all five actual geometric paths, tune a single common source q,
and solve each focusing-lens position to put its waist at its AOM.
All optical sizes are intensity 1/e^2 diameters. Thin-lens, M2=1, nominal
collimator EFL and all-air propagation are provisional engineering models.
"""
from __future__ import annotations

import copy
import hashlib
import heapq
import html
import importlib.util
import json
import math
import os
import sys
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT / "Optical-Layout-Designer"))
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
os.environ.setdefault("QT_QPA_FONTDIR", "C:/Windows/Fonts")
os.environ.setdefault("MPLCONFIGDIR", str(ROOT / ".runtime-cache/matplotlib"))
import numpy as np
from optolayout.model import Layout, Component, Beam, SchElement, SchLink, kind_of_type
from tools import check_clearance as cc

spec = importlib.util.spec_from_file_location("hardware_v5", HERE.parent / "397nm_schemeB_mechanical_v5/build_mechanical_layout.py")
v5 = importlib.util.module_from_spec(spec)
spec.loader.exec_module(v5)

W, H = 914.4, 609.6
WL = 0.000397
MFD = 0.0033
FC = 4.6
LIVE_SOURCE = HERE.parent / "397nm_schemeB_mechanical_v5/397nm_schemeB_Thorlabs_v5.json"
SOURCE = HERE / "saved_v5/397nm_schemeB_Thorlabs_v5.json"
BOM = ROOT / "outputs/01a1aac9-cce6-7050-be04-70d37f5289dc/397nm_Scheme_B_v5_BOM_EN.xlsx"
OUT = HERE / "397nm_fiber_compact_v6.json"
COLS = {"E1": 100., "E2": 275., "E3": 425., "D": 625., "P": 800.}
NARROW_SUPPORTS = {"ma_E3"}
CONFIG = {
    "input_x": 555., "input_y": 225., "wm_pick_y": 272., "group_h_y": 305., "group_y": 350.,
    "dp_bus_y": 535., "dp_retro_y": 75., "eit_retro_y": 30.,
    "dp_pbs_y": 460., "dp_h_y": 497., "dp_walk_y": 410.,
    "d_walk_left_x": 590., "d_fiber_x": 690.,
    "eit_pbs_y": 290., "eit_h_y": 320., "eit_walk_y": 220., "eit_fiber_y": 90.,
    "e3_walk_left_x": 395., "e3_fiber_x": 495., "e3_walk_y": 230.,
    "wm_prefold_x": 350., "wm_rearfold_x": 370., "wm_q_x": 325.,
    "ma_e3_base_angle_deg": 90.,
}
if (HERE / "geometry_parameters.json").exists():
    CONFIG.update(json.loads((HERE / "geometry_parameters.json").read_text(encoding="utf-8")))


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def prepare_snapshot():
    SOURCE.parent.mkdir(parents=True, exist_ok=True)
    if not SOURCE.exists():
        SOURCE.write_bytes(LIVE_SOURCE.read_bytes())


def n_silica():
    l2 = 0.397 ** 2
    return math.sqrt(1 + sum(b * l2 / (l2 - c*c) for b, c in (
        (0.6961663, 0.0684043), (0.4079426, 0.1162414), (0.8974794, 9.896161))))


def efl(nominal):
    return 0.46 * nominal / (n_silica() - 1)


def lens(q, f):
    return 1 / (1 / q - 1 / f)


def diameter(q):
    return 2 * math.sqrt(-WL / (math.pi * (1/q).imag))


def source_q(offset):
    return lens(FC + offset + 1j * math.pi * (MFD/2)**2 / WL, FC)


def source_distances(lay, start="fc_in"):
    graph = {}
    for b in lay.beams.values():
        a, c = lay.components[b.source], lay.components[b.target]
        graph.setdefault(a.sch_id, []).append((c.sch_id, math.hypot(c.x-a.x, c.y-a.y)))
    dist = {start: 0.}
    queue = [(0., start)]
    while queue:
        d, a = heapq.heappop(queue)
        if d != dist[a]:
            continue
        for c, delta in graph.get(a, []):
            new = d + delta
            if new < dist.get(c, float("inf")):
                dist[c] = new
                heapq.heappush(queue, (new, c))
    return dist


def solve_modes(total_paths, offsets):
    q0 = source_q(offsets)
    result = {}
    for k, total in total_paths.items():
        f = efl(150 if k in ("D", "P") else 75)
        a = np.zeros_like(offsets) + f
        for _ in range(24):
            a = -lens(q0 + total - a, f).real
        q = lens(q0 + total - a, f) + a
        result[k] = (2000 * np.sqrt(WL * q.imag / math.pi), a, q)
    return result


def optimize_source(total_paths):
    offsets = np.linspace(-.01, .01, 10001)
    for _ in range(2):
        modes = solve_modes(total_paths, offsets)
        errors = np.stack([np.abs(d/(100 if k in ("D", "P") else 50)-1) for k, (d, a, q) in modes.items()]).max(axis=0)
        j = int(errors.argmin())
        center = float(offsets[j])
        step = float(offsets[1] - offsets[0])
        offsets = np.linspace(center-step, center+step, 201)
    return center, solve_modes(total_paths, np.array(center))


def make_layout():
    prepare_snapshot()
    lay = Layout.load(SOURCE)
    lay.table.name = "397 nm | Fiber-fed compact Scheme B v6 | MFD 3.3 um | 36 x 24 in"
    lay.table.width, lay.table.height = W, H
    old_positions = {c.sch_id: [c.x, c.y] for c in lay.components.values()}
    lay.beams.clear()
    lay.schematic.links.clear()
    lay.points.clear()
    lay.lab_sheet.names.clear()
    old_feed = copy.deepcopy(lay.components.pop("c_eit_feed"))
    lay.schematic.elements.pop("eit_feed")

    def move(eid, x, y, label=None, part=None, notes=None, angle=None):
        c = lay.components["c_"+eid]
        c.x, c.y = float(x), float(y)
        if label is not None: c.label = label
        if part is not None: c.part_number = part
        if notes is not None: c.notes = notes
        if angle is not None:
            c.angle = angle
            c.auto_angle = False
        c.pinned = True
        return c

    def add(eid, typ, x, y, label, part, notes, angle=0):
        c = Component(id="c_"+eid, type=typ, x=x, y=y, angle=angle, label=label,
                      part_number=part, notes=notes, sch_id=eid, pinned=True)
        lay.components[c.id] = c
        return c

    sx = CONFIG["input_x"]
    gy = CONFIG["group_y"]
    dy = CONFIG["dp_bus_y"]
    laser = lay.components["c_laser"]
    laser.label = "DL pro + FiberDock / link A"
    laser.part_number = "TOPTICA DL pro 397 nm + existing FiberDock"
    laser.notes = "240 x 90 mm DL pro retained at the saved location, integrated isolator and existing FiberDock. Laser reference -240 MHz. Fiber link A connects to COL-IN; no straight free-space ray connects the two. Extra 35 mm docking allowance and cable exit remain provisional. Input cable PMC-AFC/AFC, user-reported MFD 3.3 um assumed at 397 nm. This is distinct from the six outgoing delivery fibers."
    laser.auto_angle = False
    add("fc_in", "fiber_cage", sx, CONFIG["input_y"], "COL-IN / link A", "Thorlabs PAF2A-5A + CP08FP",
        "Common input collimator, quantity one. Fiber link A from the laser's existing FiberDock. MFD=3.3 um at 397 nm assumed from user report; FC/APC receptacle compatibility with PMC-AFC/AFC must be confirmed. Clock one XY adjustment toward the right and the other vertically; left-side tool access is not allocated.", 270)
    add("dp_feed", "mirror_polaris_half", sx, dy, "M-DP", old_feed.part_number,
        "Folds the independent D/P group to the right. POLARIS-K05S1; temporary post support is retained.")
    add("wm_prefold", "mirror_polaris_half", CONFIG["wm_prefold_x"], CONFIG["wm_pick_y"], "F-WM1", old_feed.part_number,
        "Folds the weak unshifted wavemeter sample toward the rear WM steering section; separate from the two final steering mirrors.")
    move("wm_pick", sx, CONFIG["wm_pick_y"], notes="Weak unshifted sample after the input fiber and before the group HWP/PBS. Reflected left to the wavemeter; transmitted down to the group splitter.")
    move("group_h", sx, CONFIG["group_h_y"], notes="Sets D/P versus EIT group power. Does not change the upstream wavemeter sample.")
    move("group_p", sx, gy, notes="Group split: incident down, transmission down to M-DP, reflection left into the EIT bus. Separate D/P and EIT power buses.", angle=0)
    move("dump_A", 885, dy)
    move("dump_B", 50, gy)

    chains = [["fc_in", "wm_pick", "group_h", "group_p"],
              ["group_p", "dp_feed", "tap_h_D", "tap_p_D", "tap_h_P", "tap_p_P", "dump_A"],
              ["group_p", "tap_h_E3", "tap_p_E3", "tap_h_E2", "tap_p_E2", "tap_h_E1", "tap_p_E1", "dump_B"]]
    for k, x in COLS.items():
        is_dp = k in ("D", "P")
        nominal_cat = 100 if k == "D" else 75
        fcat = efl(nominal_cat)
        aom_y = CONFIG["dp_retro_y"] + 2*efl(100) if is_dp else CONFIG["eit_retro_y"] + 2*fcat
        retro_y = aom_y - 2*fcat
        cat_y = aom_y - fcat
        pbs_y = CONFIG["dp_pbs_y"] if is_dp else CONFIG["eit_pbs_y"]
        bus_y = dy if is_dp else gy
        move("tap_h_"+k, x-35 if is_dp else x+40, bus_y, notes="Independent branch share within its own power group; RSP05 1/2 inch waveplate mount, cell dimensions still conditional.")
        move("tap_p_"+k, x, bus_y, notes="Reflects this branch toward the front edge; transmits remaining light along its group bus.")
        move("h_"+k, x, CONFIG["dp_h_y"] if is_dp else CONFIG["eit_h_y"], notes="DP input HWP. EIT HWP uses the inherited narrow-base allowance; final vertical stack pending.")
        move("pbs_"+k, x, pbs_y, notes="Incident beam comes from the rear and transmits toward the AOM. The orthogonally polarized double-pass return reflects left to the output steering path.", angle=0)
        nominal_focus = 150 if is_dp else 75
        part = "LA4874-A" if is_dp else "LA4725-A"
        move("focus_"+k, x, aom_y+efl(nominal_focus), label=f"LF-{k} / {nominal_focus}", part=f"Thorlabs {part} + LMR1")
        a = move("aom_"+k, x, aom_y)
        rf = 115 if k == "D" else 120 if k == "P" else 180
        a.notes = f"Retained {a.part_number}. RF baseline {rf} MHz, +1/+1 double pass: -240 + 2*RF = {-240+2*rf} MHz before transition calibration. Waist diameter target approximately {100 if is_dp else 50} um, intensity 1/e^2. Exact optical interaction center, RF connector, heat sink and Bragg-angle geometry remain to be verified."
        if k == "D": a.notes += " Original ion targets retained: cooling 26 uW, readout 270 uW, maximum about 400 uW, original approximately 60 um ion waist. ELL15 rescue around 1 mW at -240 MHz remains an unvalidated same-fiber 0/0 branch."
        if k == "P": a.notes += " Original ion targets retained: pumping 20 uW, maximum about 200 uW, original approximately 60 um ion waist; PM delivery and downstream circular polarization optics retained as requirements."
        move("cat_"+k, x, cat_y, label=f"LC-{k} / {nominal_cat}",
             part=f"Thorlabs {'LA4380-A' if k == 'D' else 'LA4725-A'} + LMR1",
             notes=f"Cat eye {nominal_cat} mm class; estimated 397 nm EFL {fcat:.4f} mm. AOM-to-lens and lens-to-mirror distances both equal this EFL in the thin-lens model. Mechanical distances refer to principal planes, not mounting faces.")
        if k == "D":
            move("q_"+k, x, cat_y-34, notes="Retain QWP after the 100 mm class cat lens, preserving the original ELL15 spacing.")
            move("sel_"+k, x, cat_y-67, notes="Existing ELL15 rescue selector; retained 50 x 50 mm provisional package allowance. Exact mounting, RF-order separation and rescue mode matching remain unverified.")
            core = [f"aom_{k}", f"cat_{k}", f"q_{k}", f"sel_{k}", f"retro_{k}"]
        else:
            move("q_"+k, x, cat_y+35, notes="QWP relocated between AOM and cat-eye lens. The beam passes this plate on both legs; set axes to rotate the return polarization. Beam diameter and cell aperture require bench verification. Narrow BA1S support allowance is used.")
            move("sel_"+k, x, cat_y-36, notes="Order selector in the cat-lens-to-retro section. Real diffraction angle, separation, aperture diameter and stop positioning require AOM data and alignment.")
            core = [f"aom_{k}", f"q_{k}", f"cat_{k}", f"sel_{k}", f"retro_{k}"]
        move("retro_"+k, x, retro_y, notes="POLARIS-K05S1 retro mirror on PH1/TR1/BA1S planning support. Two-sided cat-eye distance is modelled; optical diffraction orders are not drawn to scale.")
        walk_left = CONFIG["d_walk_left_x"] if k == "D" else CONFIG["e3_walk_left_x"] if k == "E3" else x-60
        fiber_x = CONFIG["d_fiber_x"] if k == "D" else CONFIG["e3_fiber_x"] if k == "E3" else x+65
        walk_y = CONFIG["dp_walk_y"] if is_dp else CONFIG["e3_walk_y"] if k == "E3" else CONFIG["eit_walk_y"]
        fiber_y = 165.1 if is_dp else CONFIG["eit_fiber_y"]
        move("out_m_"+k, walk_left, pbs_y, notes="Return fold, separate from the dedicated two-mirror fiber walk.")
        move("ma_"+k, walk_left, walk_y, notes="First dedicated fiber steering mirror, POLARIS-K05S1. Mirror-to-mirror separation is checked in the v6 verification.")
        move("mb_"+k, fiber_x, walk_y, notes="Second dedicated fiber steering mirror, POLARIS-K05S1. Two waveplates follow before the coupler.")
        move("qf_"+k, fiber_x, walk_y-55)
        move("hf_"+k, fiber_x, walk_y-95)
        move("fc_"+k, fiber_x, fiber_y, notes="Outgoing fiber coupler, PAF2A-5A + CP08FP retained as a conditional choice. This is not the common input fiber. Match the return beam and the actual outgoing cable MFD at 397 nm. Input-fiber MFD 3.3 um is not assumed for this delivery cable. Front-edge EIT cable bends intentionally continue off board.")
        chains += [[f"tap_p_{k}", f"h_{k}", f"pbs_{k}", f"focus_{k}"] + core,
                   [f"pbs_{k}", f"out_m_{k}", f"ma_{k}", f"mb_{k}", f"qf_{k}", f"hf_{k}", f"fc_{k}"]]
    move("wm_fold", CONFIG["wm_rearfold_x"], 575, label="F-WM2", notes="Second WM folding mirror, before the independent MA/MB fiber steering pair.")
    move("mb_WM", 400, 450, notes="WM second dedicated steering mirror; 125 mm after MA, 175 mm before the fiber face.")
    move("qf_WM", CONFIG["wm_q_x"], 450)
    chains.append(["wm_pick", "wm_prefold", "wm_fold", "ma_WM", "mb_WM", "qf_WM", "hf_WM", "fc_WM"])

    for chain in chains:
        color = "#d97706" if chain[0] == "wm_pick" else "#2563eb" if any(e.endswith(("_D", "_P")) for e in chain) else "#059669" if any(e.endswith(("_E1", "_E2", "_E3")) for e in chain) else "#7c3aed"
        for a, b in zip(chain, chain[1:]):
            bid = f"k_{a}_{b}"
            desc = "DP return +2 RF; D rescue 0/0 is conditional" if a.startswith("pbs_") else "397 nm"
            lay.beams[bid] = Beam(bid, "c_"+a, "c_"+b, color, 397, desc)
            lay.schematic.links[bid] = SchLink(bid, a, b, color=color, wavelength_nm=397, label=desc)

    distances = source_distances(lay)
    paths = {k: distances["aom_"+k] for k in COLS}
    offset, modes = optimize_source(paths)
    q0 = complex(source_q(offset))
    optics = {}
    for k, (d, a, q_aom) in modes.items():
        a, d, q_aom = float(a), float(d), complex(q_aom)
        c = lay.components["c_focus_"+k]
        c.y = lay.components["c_aom_"+k].y + a
        q_in = q0 + paths[k] - a
        cat_f = efl(100 if k == "D" else 75)
        returned = lens(lens(q_aom + cat_f, cat_f) + 2*cat_f, cat_f) + cat_f
        optics[k] = {"nominal_focus_mm": 150 if k in ("D", "P") else 75,
                     "focus_efl_397_mm": efl(150 if k in ("D", "P") else 75),
                     "nominal_cat_mm": 100 if k == "D" else 75, "cat_efl_397_mm": cat_f,
                     "source_to_aom_mm": paths[k], "source_to_focus_mm": paths[k]-a,
                     "diameter_at_focus_lens_mm": diameter(q_in),
                     "wavefront_radius_at_focus_mm": 1/(1/q_in).real,
                     "focus_to_aom_mm": a, "aom_waist_diameter_um": d,
                     "aom_rayleigh_mm": q_aom.imag,
                     "aom_real_q_residual_mm": abs(q_aom.real),
                     "cat_roundtrip_q_error_mm": abs(returned-q_aom),
                     "core_length_mm": a+2*cat_f,
                     "target_deviation_percent": 100*(d/(100 if k in ("D", "P") else 50)-1)}
        c.notes = f"Compact focus: {c.part_number}. Estimated EFL at 397 nm {optics[k]['focus_efl_397_mm']:.4f} mm. Shared-source propagation gives input D={diameter(q_in):.4f} mm, then AOM waist D={d:.3f} um after {a:.4f} mm. These are thin-lens optical principal-plane distances, not mount-center assembly dimensions. Move the post longitudinally for bench adjustment; no translation stage is allocated."
    lay.components["c_fc_in"].notes += f" Nominal f=4.6 mm. Optimized output q={q0.real:.3f}+i{q0.imag:.3f} mm at the collimator principal plane; target free-space waist D={2000*math.sqrt(WL*q0.imag/math.pi):.2f} um, {(-q0.real):.2f} mm downstream. Model fiber-to-lens offset from nominal front focal plane is {offset*1000:.3f} um, not a mechanical dial setting. Set by measured beam propagation."

    for c in lay.components.values():
        if c.sch_id in NARROW_SUPPORTS:
            c.notes += f" V6 support: PH1 + TR1 + BA1S narrow base, long-axis direction {CONFIG['ma_e3_base_angle_deg']:.0f} degrees clockwise from board-right. This replaces the CF125C fork here; nominal post top 37.1 mm, mirror optical-axis height 49.8 mm. Confirm screw engagement and actual mounting holes."
        if c.sch_id.startswith("fc_") and c.sch_id != "fc_WM":
            c.notes += " Clock the horizontal XY adjuster toward board-right and the other XY adjuster vertically; front Z-adjustment clearance is reserved. No left-side horizontal tool corridor is assumed."
        lay.schematic.elements[c.sch_id] = SchElement(id=c.sch_id, kind=kind_of_type(c.type), x=c.x*2, y=c.y*2,
            angle=c.angle, label=c.label, notes=c.notes, part=c.type, part_number=c.part_number, auto_angle=c.auto_angle)
    changes = [{"id":c.sch_id,"from_mm":old_positions.get(c.sch_id),"to_mm":[c.x,c.y]} for c in lay.components.values() if old_positions.get(c.sch_id) != [c.x,c.y]]
    source = {"collimator":"PAF2A-5A", "nominal_efl_mm":FC, "mfd_um":MFD*1000,
              "q_at_collimator_mm":[q0.real,q0.imag], "model_fiber_lens_offset_um":offset*1000,
              "source_waist_diameter_mm":2*math.sqrt(WL*q0.imag/math.pi), "waist_after_collimator_mm":-q0.real,
              "actual_diameter_at_collimator_mm":diameter(q0), "max_aom_target_deviation_percent":max(abs(o["target_deviation_percent"]) for o in optics.values())}
    return lay, chains, optics, source, changes


def build():
    lay, chains, *_ = make_layout()
    return {c.sch_id:(kind_of_type(c.type),c.type,c.label,c.x,c.y,c.angle,c.notes) for c in lay.components.values()}, chains


def mechanical(lay, scene, chains):
    from PySide6.QtGui import QPainterPath
    from PySide6.QtCore import QPointF
    bodies, bases, service, support = v5.envelopes(lay)
    bodies["laser"] = v5.rect(lay.components["c_laser"], (-240,35,-45,45))
    for eid in NARROW_SUPPORTS:
        r=bases[eid]
        a=math.radians(CONFIG['ma_e3_base_angle_deg']); u=(math.cos(a),math.sin(a)); v=(-u[1],u[0])
        bases[eid]=(r[0],r[1],u,v,(-12.7,45.7,-12.7,12.7))
        support[eid]["model"]="PH1 + TR1 + BA1S"
        support[eid]["base_direction_screen_deg"]=CONFIG['ma_e3_base_angle_deg']
    # Right-side + vertical access, achieved by clocking the input FiberPort.
    # With angle 270, local +v (sideR) is physical left in the board view.
    for eid in ("fc_in", "fc_D", "fc_P", "fc_E1", "fc_E2", "fc_E3"):
        service.pop("sideR_"+eid, None)
    result = v5.body_checks(lay, bodies)
    def polygon(r):
        p=QPainterPath();pts=cc.corners(r);p.moveTo(*pts[0])
        for xy in pts[1:]:p.lineTo(*xy)
        p.closeSubpath();return p
    basepaths = {}
    for eid,r in bases.items():
        if eid in NARROW_SUPPORTS or eid.startswith(("q_","retro_","h_E","aom_")):
            basepaths[eid]=polygon(r)
        else:
            p=QPainterPath();p.addEllipse(QPointF(r[0],r[1]),16,16);basepaths[eid]=p
    ids=list(bases)
    result["pedestal_or_base_allowance_overlaps"] = [[a,b] for i,a in enumerate(ids) for b in ids[i+1:] if basepaths[a].intersects(basepaths[b])]
    result["base_allowances_off_board"] = [e for e,p in basepaths.items() if p.boundingRect().left()<0 or p.boundingRect().right()>W or p.boundingRect().top()<0 or p.boundingRect().bottom()>H]
    result["service_allowance_conflicts"] = [[name,e] for name,r in service.items() for e,b in bodies.items() if e!=name.split("_",1)[1] and cc.overlap(r,b,m=.5)]
    parts={c.sch_id:(kind_of_type(c.type),c.type,c.label,c.x,c.y,c.angle,c.notes) for c in lay.components.values()}
    result["repository_bare_mount_issues"] = cc.check(parts,chains,W,H)
    result["native_symbol_clashes"] = sorted(scene.clashes)
    forks={};domains={}
    for eid in support:
        if eid.startswith("retro_") or eid in NARROW_SUPPORTS:continue
        x,y=bases[eid][:2];candidates=[]
        for a in range(0,360,5):
            rad=math.radians(a);u=(math.cos(rad),math.sin(rad));v=(-u[1],u[0]);r=(x,y,u,v,(-16.5,47.5,-19,19))
            if any(not(0<=xx<=W and 0<=yy<=H) for xx,yy in cc.corners(r)):continue
            if cc.overlap(r,bodies["laser"]):continue
            rp=polygon(r)
            if not any(rp.intersects(b) for e,b in basepaths.items() if e!=eid):candidates.append((a,r))
        domains[eid]=candidates
    nodes=[0]
    def solve(remaining):
        nodes[0]+=1
        if not remaining:return True
        if nodes[0]>100000:return False
        legal={e:[(a,r) for a,r in domains[e] if not any(cc.overlap(r,q,m=.5) for q in forks.values())] for e in remaining}
        eid=min(remaining,key=lambda e:len(legal[e]))
        for a,r in legal[eid]:
            forks[eid]=r;support[eid]["fork_direction_screen_deg"]=a
            if solve([e for e in remaining if e!=eid]):return True
            del forks[eid]
        return False
    solved=solve(list(domains))
    result["fork_search"]={"solved":solved,"search_nodes":nodes[0],"support_count":len(domains),"zero_candidate_ids":[e for e,d in domains.items() if not d]}
    result["supports"]=support
    return result,bodies,bases,service,forks


def main():
    from PySide6.QtWidgets import QApplication
    from PySide6.QtGui import QFontDatabase
    from optolayout.scene import LayoutScene
    from optolayout.app import export_scene
    app=QApplication.instance() or QApplication([])
    QFontDatabase.addApplicationFont("C:/Windows/Fonts/arial.ttf")
    before={str(p.relative_to(ROOT)):sha(p) for p in (LIVE_SOURCE,BOM)}
    lay,chains,optics,source,changes=make_layout()
    scene=LayoutScene(lay);scene.sync_from_schematic();scene.orient_all();scene.check_clashes()
    scene.show_coords=False;scene.show_ratsnest=False;scene.layout_annotations();app.processEvents()
    for c in lay.components.values():
        lay.schematic.elements[c.sch_id].angle=c.angle
    lay.save(OUT)
    report,bodies,bases,service,forks=mechanical(lay,scene,chains)
    geometric_keys=('body_overlaps','beam_body_intersections','bodies_off_board',
        'pedestal_or_base_allowance_overlaps','base_allowances_off_board',
        'service_allowance_conflicts','repository_bare_mount_issues','native_symbol_clashes')
    assert not any(report[k] for k in geometric_keys), {k:report[k] for k in geometric_keys if report[k]}
    assert report['fork_search']['solved'], report['fork_search']
    previous=Layout.load(SOURCE)
    core_comparison={}
    for k,o in optics.items():
        cs=[previous.components['c_'+p+'_'+k] for p in ('focus','aom','cat','retro')]
        old_length=sum(math.hypot(a.x-b.x,a.y-b.y) for a,b in zip(cs,cs[1:]))
        core_comparison[k]={'v5_mm':old_length,'v6_mm':o['core_length_mm'],
                            'saved_mm':old_length-o['core_length_mm'],
                            'saved_percent':100*(1-o['core_length_mm']/old_length)}
    walks={}
    for k in list(COLS)+["WM"]:
        a,b,c=[lay.components["c_"+part+"_"+k] for part in ("ma","mb","fc")]
        walks[k]={"MA_MB_mm":math.hypot(a.x-b.x,a.y-b.y),"MB_FC_mm":math.hypot(b.x-c.x,b.y-c.y)}
        assert walks[k]["MA_MB_mm"]>=100 and 100<=walks[k]["MB_FC_mm"]<=300
    assert all(o["aom_real_q_residual_mm"]<1e-9 and o["cat_roundtrip_q_error_mm"]<1e-8 for o in optics.values())
    assert all(b.source in lay.components and b.target in lay.components for b in lay.beams.values())
    assert Counter(c.part_number for c in lay.components.values() if c.type=="aom")=={"Brimrose TEM-110-25-397":2,"Brimrose TEM-200-50-397":3}
    assert len([c for c in lay.components.values() if c.type=="fiber_cage"])==7
    assert Layout.load(OUT).to_dict()==lay.to_dict()
    after={str(p.relative_to(ROOT)):sha(p) for p in (LIVE_SOURCE,BOM)}
    assert before==after
    report.update({"date":"2026-11-10","version":6,"board_mm":[W,H],"source_snapshot_sha256":sha(SOURCE),
        "source_and_bom_unchanged":before==after,"protected_hashes":after,"configuration":CONFIG,
        "components":len(lay.components),"free_space_beam_segments":len(lay.beams),"outgoing_fiber_couplers":6,"common_input_collimators":1,
        "fiber_links":[{"from":"laser/FiberDock","to":"fc_in","id":"A","type":"flexible PM cable","drawn_as_free_space_beam":False}],
        "source_mode":source,"branch_modes":optics,"fiber_walks":walks,"native_round_trip":True,"position_changes":changes,
        "core_length_comparison":core_comparison,"geometry_checks_passed":True,
        "status":"draft, actual CAD and bench mode measurements remain required",
        "limits":["All-air thin-lens Gaussian model, M2=1, nominal input-collimator EFL and user-reported MFD assumed at 397 nm.",
                  "AOM crystal propagation, principal-plane offsets, exact RF plugs, heat sink and mechanical CAD are not finalized.",
                  "Input FiberPort needs right-side and vertical access; output EIT cable bends intentionally continue beyond the front edge.",
                  "ELL15 package, selector apertures, zero/first-order separation and rescue coupling into the same fiber remain conditional.",
                  "Pedestal and fork allowances do not certify the full 1-inch-grid mounting-hole map or 3D assembly.",
                  "PMC-AFC/AFC compatibility with the FC/APC receptacle remains to be confirmed.",
                  "Six output cables have independent MFD requirements; input MFD 3.3 um is not assigned to them."]})
    (HERE/"verification.json").write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding="utf-8")
    (HERE/"component_positions.json").write_text(json.dumps([{"id":c.sch_id,"part":c.part_number,"x_mm":c.x,"y_mm":c.y,"angle":c.angle} for c in lay.components.values()],ensure_ascii=False,indent=2),encoding="utf-8")
    export_scene(scene,str(HERE/"397nm_fiber_compact_native.png"),px_per_mm=2)
    export_scene(scene,str(HERE/"397nm_fiber_compact_native.svg"))
    from render_compact_review import write_review
    write_review(lay,bodies,bases,service,forks,report)
    print(json.dumps({k:v for k,v in report.items() if k not in ("supports","position_changes","limits","protected_hashes")},indent=2))


if __name__=="__main__":
    main()
