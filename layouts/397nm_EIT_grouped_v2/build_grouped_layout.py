"""397 nm v2, 2026-11-07: split Doppler+pumping and EIT BEFORE branch taps.

User retained: -240 MHz laser, 2x TEM-110-25-397 at 115/120 MHz and
3x TEM-200-50-397 near 180 MHz, 1200 x 900 table, laser on table, five
free-space outputs. Preserve the original D/P ion targets and ELL15 rescue.

New topology: common HWP-G/PBS-G -> A: D/P bus; B: separate EIT bus.
No light feeding EIT passes through a D/P tap. Within each group, use
successive HWP/PBS taps and terminate the remaining power in a local dump.

User accepted a provisional 1 mm 1/e2 input beam diameter. The lens estimate
treats that diameter as local to each LF and assumes a flat wavefront, M2=1.
Thorlabs choices: LA4102-A (200 mm class) x2 for D/P LF; LA4380-A
(100 mm class) x3 for EIT LF and x5 for cat's eyes. -A is 350-700 nm AR.
The manufacturer AOM beam diameters are provisionally interpreted as 1/e2.
Use Malitson fused-silica dispersion and catalog radii (92/46 mm) for the
397 nm EFL estimate. Coordinates use paraxial principal-plane separations,
not finalized mechanical faces. Cat's-eye spacing is f397 each side.

The existing program draws a DP chain only once; its return output starts
at the DP PBS. All real return diffraction/order-separation geometry remains
to be aligned. Generic mechanical proxies are retained; no fiber added.
v1 is read for stable component metadata and is never overwritten.
"""

from __future__ import annotations
import hashlib
import importlib.util
import json
import math
import os
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
OLD = HERE.parent / "397nm_EIT_draft"
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
os.environ.setdefault("QT_QPA_FONTDIR", "C:/Windows/Fonts")
spec = importlib.util.spec_from_file_location("draft_v1", OLD / "build_layout.py")
v1 = importlib.util.module_from_spec(spec)
spec.loader.exec_module(v1)
W, H = 1200.0, 900.0
CHANNELS = v1.CHANNELS
NM_MM = 397e-6
DIAMETER_MM = 1.0


def silica_n(wavelength_um=.397):
    terms = ((.6961663,.0684043),(.4079426,.1162414),(.8974794,9.896161))
    u = wavelength_um**2
    return math.sqrt(1 + sum(b*u/(u-c*c) for b,c in terms))


def lens_estimate(radius_mm, diameter_mm=DIAMETER_MM):
    f = radius_mm / (silica_n()-1)
    zr_in = math.pi*(diameter_mm/2)**2/NM_MM
    q_after = 1/(1/complex(0,zr_in)-1/f)
    waist_distance = -q_after.real
    zr_out = q_after.imag
    diameter_um = 2*math.sqrt(NM_MM*zr_out/math.pi)*1000
    return dict(efl397_mm=f, lens_to_waist_mm=waist_distance,
                waist_diameter_um=diameter_um, rayleigh_mm=zr_out,
                input_diameter_mm=diameter_mm)


F100 = lens_estimate(46.0)
F200 = lens_estimate(92.0)
F_CAT = F100["efl397_mm"]
PLACEMENT = {
    "D": dict(y=315.,bus=580.,h=550.,pbs=520.,lf=470.,out=640.,group="A",lens="LA4102-A",calc=F200),
    "P": dict(y=535.,bus=580.,h=550.,pbs=520.,lf=470.,out=640.,group="A",lens="LA4102-A",calc=F200),
    "E1":dict(y=315.,bus=1130.,h=1090.,pbs=1050.,lf=990.,out=1170.,group="B",lens="LA4380-A",calc=F100),
    "E2":dict(y=535.,bus=1130.,h=1090.,pbs=1050.,lf=990.,out=1170.,group="B",lens="LA4380-A",calc=F100),
    "E3":dict(y=755.,bus=1130.,h=1090.,pbs=1050.,lf=990.,out=1170.,group="B",lens="LA4380-A",calc=F100),
}


def build():
    parts, _ = v1.build()
    parts.pop("bus_in")
    parts.pop("bus_dump")

    def update(eid, x=None, y=None, label=None, notes=None, pn=None):
        p = list(parts[eid])
        if x is not None: p[3] = float(x)
        if y is not None: p[4] = float(y)
        if label is not None: p[2] = label
        if notes is not None: p[6] = notes
        parts[eid] = tuple(p)
        if pn is not None: v1.PART_NUMBERS[eid] = pn

    def add(eid,kind,typ,label,x,y,notes,pn):
        parts[eid]=(kind,typ,label,float(x),float(y),0.,notes)
        v1.PART_NUMBERS[eid]=pn

    add("group_h","hwp",v1.HWP,"H-GROUP",520,100,
        "Master split adjustment: set total D/P versus EIT power. This HWP does not set the internal D/P or E1/E2/E3 ratios. Split is user-adjustable; no unmeasured 50:50 allocation is assumed.","397 nm HWP (TBD)")
    add("group_p","pbs",v1.PBS,"PBS-G",580,100,
        "FIRST split after beam shaping and wavemeter pickoff. Reflection DOWN -> group A: Doppler+pumping. Transmission RIGHT -> group B: EIT via M-EIT. Group B does not traverse any group-A splitter.","397 nm PBS (TBD)")
    add("eit_feed","mirror",v1.PM,"M-EIT",1130,100,
        "Turns the independent EIT feed down its own bus.","397 nm mirror / half-inch mount")
    add("dump_A","dump","dump","D/P dump",580,650,
        "Unused power after the D/P group only.","UV-compatible beam dump")
    add("dump_B","dump","dump","EIT dump",1130,865,
        "Unused power after the EIT group only.","UV-compatible beam dump")
    chains = [["laser","cyl1","cyl2","wm_pick","group_h","group_p"],
              ["wm_pick","wm_m","wm_out"],
              ["group_p","eit_feed"],
              ["group_p","tap_h_D","tap_p_D","tap_h_P","tap_p_P","dump_A"],
              ["eit_feed","tap_h_E1","tap_p_E1","tap_h_E2","tap_p_E2","tap_h_E3","tap_p_E3","dump_B"]]
    for ch in CHANNELS:
        k=ch["key"]; p=PLACEMENT[k]; y=p["y"]; c=p["calc"]
        xa=p["lf"]-c["lens_to_waist_mm"]
        xc=xa-F_CAT; xr=xc-F_CAT
        update(f"tap_h_{k}",x=p["bus"],y=y-40,label=f"H-T{k}",notes=f"Sets {k} share of remaining group-{p['group']} power only. Master group share is controlled separately by H-GROUP.")
        update(f"tap_p_{k}",x=p["bus"],y=y,label=f"{p['group']}-{k}",notes=f"Group {p['group']} tap for {ch['name']}: reflect left into its own DP; transmit remaining group power down. This tap never feeds the other group.")
        update(f"h_{k}",x=p["h"],y=y)
        update(f"pbs_{k}",x=p["pbs"],y=y)
        update(f"focus_{k}",x=p["lf"],y=y,label=f"LF-{k}",pn=f"Thorlabs {p['lens']}",notes=
               f"{p['lens']}, 1-inch UV fused-silica PCX, AR 350-700 nm. 397 nm EFL estimate {c['efl397_mm']:.2f} mm. Local LF input assumed 1/e2 diameter 1 mm, flat phase, M2=1: waist diameter {c['waist_diameter_um']:.1f} um at {c['lens_to_waist_mm']:.2f} mm from effective lens plane. Curved side toward the incoming collimated beam, plane side toward AOM focus. This orientation is an instruction, not encoded by the generic symmetric lens artwork. Axial/XY adjustment required. Actual branch lengths, q parameters and AOM crystal thickness are not yet modeled.")
        update(f"aom_{k}",x=xa,y=y)
        update(f"cat_{k}",x=xc,y=y,pn="Thorlabs LA4380-A",notes=
               f"LA4380-A cat's-eye lens, nominal 100 mm class, 1-inch UV fused silica, AR 350-700 nm. Estimated 397 nm EFL {F_CAT:.2f} mm. Start with AOM-to-LC and LC-to-retro each {F_CAT:.2f} mm between optical reference planes. Curved side toward the nominally collimated retro-mirror side and plane side toward AOM waist is the starting PCX orientation. Adjust translation using actual back/front focal distances. QWP and order selector retained. No 397 nm efficiency claim.")
        update(f"q_{k}",x=xc-30,y=y)
        update(f"sel_{k}",x=xc-65,y=y)
        update(f"retro_{k}",x=xr,y=y,notes=f"Retro mirror of {k}, optical starting distance {F_CAT:.2f} mm after LC. Both passes use this same cat's-eye assembly; real zero/first order offsets are not to scale.")
        update(f"out_m_{k}",x=p["pbs"],y=y+65)
        update(f"out_{k}",x=p["out"],y=y+65)
        chains.append([f"tap_p_{k}",f"h_{k}",f"pbs_{k}",f"focus_{k}",f"aom_{k}",f"cat_{k}",f"q_{k}",f"sel_{k}",f"retro_{k}"])
        chains.append([f"pbs_{k}",f"out_m_{k}",f"out_{k}"])
    return parts, chains


def calculations():
    # q propagation independently verifies that an f/f plane-mirror cat's eye
    # refocuses the assumed Gaussian to the same waist on the return.
    def lens(q,f): return 1/(1/q-1/f)
    checks=[]
    for c in (F100,F200):
        q0=complex(0,c["rayleigh_mm"])
        q=lens(q0+F_CAT,F_CAT)+2*F_CAT
        q=lens(q,F_CAT)+F_CAT
        checks.append(abs(q-q0))
    assert max(checks)<1e-9
    return dict(assumptions={"wavelength_nm":397,"diameter_1e2_at_each_LF_mm":1.,"M2":1.,
                            "wavefront":"locally flat; not measured", "AOM_diameter_definition":"provisionally interpreted as 1/e2"},
                silica_n397=silica_n(),LA4380_A=F100,LA4102_A=F200,
                ideal_required_focal_length_mm={"AOM_diameter_100um":math.pi*.1/(4*NM_MM),"AOM_diameter_50um":math.pi*.05/(4*NM_MM)},
                cat_eye_round_trip_q_error_mm=checks,
                sensitivity=[dict(input_diameter_mm=d,LA4102_A=lens_estimate(92,d),LA4380_A=lens_estimate(46,d)) for d in (.8,1.,1.2)],
                lens_quantities={"LA4102-A":2,"LA4380-A":8},
                not_included=["existing cylindrical shaping lenses","future fiber coupling lenses","existing ion focusing lens"],
                limitations=["Local beam diameter/curvature and M2 are provisional; measure each LF input", "Thin-lens principal-plane model; no crystal plate, aberration, clipping, or diffraction-efficiency simulation", "Mechanical mount centers do not define true focal distances"],
                sources={"catalog":"https://www.thorlabs.de/newgrouppage9.cfm?objectgroup_id=6508&pn=LA4148-A",
                         "LA4380_A":"https://www.thorlabs.com/item/LA4380-A","LA4102_A":"https://www.thorlabs.com/item/LA4102-A",
                         "Gaussian_and_cat_eye":"https://tsapps.nist.gov/publication/get_pdf.cfm?pub_id=50095",
                         "silica_coefficients":"https://www.govinfo.gov/content/pkg/GOVPUB-C13-97fe67e685005a62e1b3637eea0f17aa/pdf/GOVPUB-C13-97fe67e685005a62e1b3637eea0f17aa.pdf"})


def render_and_verify(parts,chains):
    from PySide6.QtCore import Qt
    from PySide6.QtGui import QColor,QFont,QPen,QBrush
    from PySide6.QtWidgets import QApplication,QGraphicsTextItem,QGraphicsRectItem
    from optolayout.scene import LayoutScene
    from optolayout.schematic import SchematicScene
    from optolayout.model import Layout
    from optolayout.app import export_scene
    from optolayout.symbols import SYMBOLS
    from tools import check_clearance as cc
    app=QApplication.instance() or QApplication([])
    lay=v1.make_layout(parts,chains)
    lay.table.name="397 nm | A: Doppler+pumping | B: EIT | grouped v2"
    scene=LayoutScene(lay); scene.sync_from_schematic(); scene.show_coords=False
    scene.show_ratsnest=False; scene.layout_annotations(); app.processEvents()
    output=HERE/"397nm_grouped_5DP_v2.json"
    lay.save(output)
    assert Layout.load(output).to_dict()==lay.to_dict()
    models=Counter(c.part_number for c in lay.components.values() if c.type=="aom")
    assert models=={"Brimrose TEM-110-25-397":2,"Brimrose TEM-200-50-397":3}
    lenses=Counter(c.part_number for c in lay.components.values() if c.part_number.startswith("Thorlabs LA"))
    assert lenses=={"Thorlabs LA4102-A":2,"Thorlabs LA4380-A":8}
    assert not any(c.type.startswith("fiber") for c in lay.components.values())
    adj={}
    for chain in chains:
        for a,b in zip(chain,chain[1:]): adj.setdefault(a,set()).add(b)
    def reach(start):
        visited=set(); todo=[start]
        while todo:
            x=todo.pop()
            if x not in visited: visited.add(x);todo.extend(adj.get(x,()))
        return visited
    assert adj["group_p"]=={"tap_h_D","eit_feed"}
    group_A=reach("tap_h_D"); group_B=reach("eit_feed")
    assert group_A.isdisjoint(group_B)
    assert {i for i in group_A if i.startswith("aom_")}=={"aom_D","aom_P"}
    assert {i for i in group_B if i.startswith("aom_")}=={"aom_E1","aom_E2","aom_E3"}
    simple=cc.check(parts,chains,W,H)
    rects={}
    for cid,c in lay.components.items():
        if not SYMBOLS[c.type].physical: continue
        a=math.radians(c.angle);ux=(math.cos(a),-math.sin(a));uy=(-ux[1],ux[0])
        r=SYMBOLS[c.type].bounds;fp=(r.left(),r.right(),r.top(),r.bottom())
        if cid=="c_laser": fp=(-230,30,-75,75)
        elif c.type=="aom": fp=(-25,25,-45,45)
        elif cid=="c_sel_D": fp=(-25,25,-25,25)
        rects[cid]=(c.x,c.y,ux,uy,fp)
    envelope=[];ids=list(rects)
    for i,a in enumerate(ids):
        for b in ids[i+1:]:
            if cc.overlap(rects[a],rects[b]): envelope.append(["envelopes touch",a,b])
    for b in lay.beams.values():
        p,q=lay.components[b.source],lay.components[b.target]
        for cid,r in rects.items():
            if cid not in (b.source,b.target) and cc.seg_hits(r,(p.x,p.y),(q.x,q.y)):
                envelope.append(["beam through envelope",b.id,cid])
    for cid,r in rects.items():
        if any(not(0<=x<=W and 0<=y<=H) for x,y in cc.corners(r)):
            envelope.append(["off board",cid])
    calcs=calculations()
    (HERE/"lens_estimates.json").write_text(json.dumps(calcs,indent=2),encoding="utf-8")
    report=dict(date="2026-11-07",topology="master HWP/PBS -> disjoint D/P and EIT group buses",
                group_A_AOMs=["D","P"],group_B_AOMs=["E1","E2","E3"],branch_independence_check="passed",
                table_mm=[W,H],components=len(lay.components),beam_segments=len(lay.beams),aom_models=dict(models),lens_quantities=dict(lenses),
                repository_clearance_issues=simple,app_overlap_components=sorted(scene.clashes),conservative_envelope_issues=envelope,
                serialization_round_trip="passed",ideal_Gaussian_cat_eye_round_trip="passed",
                original_v1_sha256=hashlib.sha256((OLD/"397nm_5DP_110_200_v1.json").read_bytes()).hexdigest(),
                limitations=calcs["limitations"]+["Mechanical parts use generic models; actual dimensions to verify"])
    (HERE/"verification.json").write_text(json.dumps(report,indent=2),encoding="utf-8")
    export_scene(scene,str(HERE/"397nm_grouped_native.png"),px_per_mm=2)
    export_scene(scene,str(HERE/"397nm_grouped_native.svg"))

    def box(x,y,w,h,fill,stroke):
        it=QGraphicsRectItem(x,y,w,h);it.setBrush(QBrush(QColor(fill)))
        it.setPen(QPen(QColor(stroke),.6,Qt.DashLine));it.setZValue(-.2);scene.addItem(it)
    def txt(x,y,w,s,size=9,color="#334155",bold=False):
        it=QGraphicsTextItem();font=QFont("Segoe UI");font.setPixelSize(size);font.setBold(bold)
        it.setFont(font);it.setDefaultTextColor(QColor(color));it.setTextWidth(w)
        it.setPlainText(s);it.setPos(x,y);it.setZValue(20);scene.addItem(it)
    box(25,205,625,465,"#f8fbff","#93b4e0")
    box(675,205,510,665,"#f7fcfa","#8fc5ae")
    txt(670,22,500,"397 nm / GROUPED DISTRIBUTION",17,"#0f172a",True)
    txt(670,52,490,"Laser -240 MHz | 2 x 110 MHz AOM + 3 x 200 MHz AOM",10)
    txt(610,120,480,"PBS-G sets D/P : EIT total power. Internal group ratios are separate.",9)
    txt(40,210,485,"GROUP A  /  DOPPLER + PUMPING",13,"#1d4ed8",True)
    txt(690,210,465,"GROUP B  /  EIT",13,"#047857",True)
    for k,p in PLACEMENT.items():
        x=40 if p["group"]=="A" else 690
        color="#1d4ed8" if p["group"]=="A" else "#047857"
        name=next(c["name"] for c in CHANNELS if c["key"]==k)
        txt(x,p["y"]-70,470,f"{k}  {name}",11,color,True)
        txt(x,p["y"]+92,460,f"LF: {p['lens']} | LC: LA4380-A | AOM spot ~{p['calc']['waist_diameter_um']:.0f} um diameter",8)
    box(25,685,625,170,"#fafbfc","#94a3b8")
    txt(38,696,590,"PRESERVED ION TARGETS",11,"#0f172a",True)
    txt(38,718,590,"Doppler: 26 uW cooling / 270 uW readout / max ~400 uW\nPumping: ~20 uW / max ~200 uW / circular at ions\nBoth ion waists: ~60 um (original definition)\nELL15 rescue through D output: ~1 mW at ions, -240 MHz",10)
    txt(38,794,590,"Lens estimate: local 1 mm 1/e2 beam, flat wavefront, M2=1.\n2 x LA4102-A + 8 x LA4380-A. Existing shaping / ion lenses excluded.",9)
    txt(25,875,1020,"Five free-space outputs; coupling deferred. Order separation and mechanical focal planes remain provisional.",8)
    export_scene(scene,str(HERE/"397nm_grouped_review.png"),px_per_mm=2)
    export_scene(scene,str(HERE/"397nm_grouped_review.svg"))
    sch=SchematicScene(scene.undo);sch.set_layout(lay)
    export_scene(sch,str(HERE/"397nm_grouped_schematic.png"),px_per_mm=1)
    export_scene(sch,str(HERE/"397nm_grouped_schematic.svg"))
    print(json.dumps(report,indent=2))
    print(json.dumps({"LA4380-A":F100,"LA4102-A":F200},indent=2))
    if simple or scene.clashes or envelope: raise SystemExit("Resolve geometry issues")


if __name__=="__main__":
    render_and_verify(*build())
