"""Draw the full 397 nm AOM board and the projected mechanical HWP/PBS gap."""
import hashlib
import os
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
PREVIOUS = HERE.parent / "397nm_low_axis_440_e1_row"
os.environ.setdefault("MPLCONFIGDIR", str(HERE.parents[1]/".runtime-cache/matplotlib"))
sys.path.insert(0, str(PREVIOUS))
from draw_row import drawing, INK, MUTED
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
from matplotlib.patches import Rectangle

TAP = "H-TAP-E1"
PBS = "SHARED-E1"
WHEEL = TAP + " / WPHSM05-400"
SLIDER = PBS + " / sliding carrier"
AMBER = "#a45209"
BLUE = "#186983"


def bounds(manifest):
    return {r["name"]:r["world_bbox_mm"] for r in manifest["instances"]}


def published_shapes(parts):
    out = []
    for p in parts:
        color = p["color"]
        if p["name"] == WHEEL:
            color="#edbb6f"
        elif p["group"] == TAP:
            color="#d6944e"
        elif p["name"] == SLIDER:
            color="#91bcc8"
        elif p["group"] == PBS:
            color="#578c9a" if "cube" not in p["name"] else "#b5dae5"
        out.append(dict(p,color=color))
    return out


def inset(ax, plan, boxes, parts):
    ax.set(xlim=(280,387),ylim=(315,447),aspect="equal")
    ax.axis("off")
    ax.add_patch(Rectangle((281,316),105,130,fc="#f4f7f5",ec="#bbc9c3",lw=.75))
    drawing.draw_parts(ax,[p for p in parts if p["group"] in {"M-IN", TAP, PBS}])
    st=plan["stations"]
    x,y=st["M-IN"]["xy"]
    pbs_x,pbs_y=st[PBS]["xy"]
    hwp_y=st[TAP]["xy"][1]
    # Input and the two PBS outputs use their real ray directions.
    exit_xy=plan["sampler_trace"]["rear_surface_exit_xy_mm"]
    ax.plot([exit_xy[0],x,pbs_x,pbs_x],[exit_xy[1],y,pbs_y,319],c=drawing.PALETTE["power distribution"],lw=1.3,zorder=4)
    ax.plot([284,pbs_x],[pbs_y,pbs_y],c=drawing.DEFERRED,lw=1.1,ls=(0,(4,2)),zorder=4)
    ax.annotate("",(x,hwp_y+10),(x,hwp_y+15),arrowprops=dict(arrowstyle="-|>",color=drawing.PALETTE["power distribution"],lw=1.3),zorder=6)
    ax.text(382,y+2.4,"From pickoff",ha="right",va="bottom",fontsize=8,color=drawing.PALETTE["power distribution"])

    def callout(label, target, tip, color):
        ax.annotate(label,xy=target,xytext=tip,va="center",fontsize=9,weight="bold",color=color,
                    bbox=dict(fc="#f4f7f5",ec="none",pad=.5),
                    arrowprops=dict(arrowstyle="-",color=color,lw=.8,shrinkA=2,shrinkB=1),zorder=8)
    callout("Input fold",(317,y+4),(284,438),INK)
    callout("Input HWP",(317.5,hwp_y-9),(284,403),AMBER)
    callout("E1 PBS cube",(320,pbs_y),(284,354),BLUE)
    callout("PBS slider",(313.5,pbs_y-14),(284,322),BLUE)
    wheel,slider=boxes[WHEEL],boxes[SLIDER]
    top=wheel[1];bottom=slider[4];gx=348
    ax.plot([wheel[3],gx+1.4],[top,top],c=AMBER,lw=.78,zorder=6)
    ax.plot([slider[3],gx+1.4],[bottom,bottom],c=BLUE,lw=.78,zorder=6)
    ax.plot([gx,gx],[top,bottom],c=INK,lw=.78,zorder=6)
    for yy in (top,bottom):
        ax.plot([gx-.95,gx+.95],[yy-1.0,yy+1.0],color=INK,lw=.9,zorder=7)
    ax.text(gx+3.6,(top+bottom)/2,f"{top-bottom:.2f} mm",va="center",fontsize=9.3,weight="bold",color=INK,zorder=8)


def render(folder, plan, manifest, old, parts):
    current=bounds(manifest);before=bounds(old)
    st=plan["stations"]
    old_y=drawing.load(PREVIOUS/"station_plan.json")["stations"][TAP]["xy"][1]
    new_y=st[TAP]["xy"][1]
    gap=current[WHEEL][1]-current[SLIDER][4]
    old_gap=before[WHEEL][1]-before[SLIDER][4]
    assert gap>0 and old_gap<0
    parts=published_shapes(parts)
    fig=plt.figure(figsize=(13.9,8.1),facecolor="white")
    fig.text(.043,.941,"397 nm EIT   |   Input half-wave plate",color=INK,weight="bold",fontsize=24)
    fig.text(.045,.894,f"440 × 450 mm low-axis board   ·   Input HWP moves {new_y-old_y:g} mm toward the fold mirror",
             color=MUTED,fontsize=12)
    main=fig.add_axes([.018,.10,.595,.745])
    drawing.overview(main,plan,manifest,parts)
    main.add_patch(Rectangle((300,317),43,126,fc="none",ec="#aa7735",ls=(0,(4,2)),lw=.9,zorder=4))
    legend=[Line2D([],[],color=c,lw=1.8,ls=style,label=name) for name,c,style in (
        ("Input bus",drawing.PALETTE["power distribution"],"-"),("Wavemeter",drawing.PALETTE["wavemeter"],"-"),
        ("Double pass",drawing.PALETTE["double pass"],"-"),("Fiber output",drawing.PALETTE["science return"],"-"),
        ("Deferred E1",drawing.DEFERRED,"--"),("CFC front datum",drawing.GUIDE,"-."))]
    fig.legend(handles=legend,loc="center",bbox_to_anchor=(.31,.057),frameon=False,ncol=3,
               fontsize=8.6,handlelength=2.4,columnspacing=1.6)
    fig.add_artist(Line2D([.611,.611],[.064,.852],transform=fig.transFigure,color="#d3deda",lw=.85))
    fig.text(.635,.821,"Input fold → HWP → E1 PBS",fontsize=16,color=INK,weight="bold")
    inset(fig.add_axes([.639,.282,.306,.511]),plan,current,parts)
    fig.text(.637,.244,"Top-view edge clearance",color=INK,fontsize=14,weight="bold")
    text=(f"Previous HWP, Y = {old_y:g} mm\nUpdated HWP, Y = {new_y:g} mm\nPBS slider 2 mm toward HWP")
    fig.text(.638,.196,text,va="top",fontsize=9.8,color=MUTED,linespacing=1.65)
    fig.text(.964,.196,f"{-old_gap:.2f} mm overlap\n{gap:.2f} mm gap\n{gap-2:.2f} mm gap",ha="right",va="top",
             fontsize=9.8,color=INK,weight="bold",linespacing=1.65)
    fig.text(.637,.067,"Gap measured along Y between plan-view outlines.",fontsize=8.25,color=MUTED)
    for ext in ("svg","png"):
        fig.savefig(folder/("board_top."+ext),dpi=175,facecolor="white",metadata={
            "Title":"397 nm EIT | Input half-wave plate",
            "Description":"Top view and projection of the input HWP and PBS slider. STEP SHA256 "+manifest["step_readback"]["sha256"]})
    plt.close(fig)


def run():
    plt.rcParams.update({"svg.fonttype":"path","font.family":"DejaVu Sans"})
    plan=drawing.load(HERE/"station_plan.json")
    manifest=drawing.load(HERE/"cad_manifest.json")
    checked=drawing.load(HERE/"verification.json")
    old=drawing.load(PREVIOUS/"cad_manifest.json")
    assert hashlib.sha256((HERE/"station_plan.json").read_bytes()).hexdigest()==manifest["station_plan_sha256"]
    assert checked["step_sha256"]==manifest["step_readback"]["sha256"]
    parts=drawing.hardware(manifest,HERE/manifest["step_readback"]["file"])
    render(HERE,plan,manifest,old,parts)


if __name__ == "__main__":
    run()
