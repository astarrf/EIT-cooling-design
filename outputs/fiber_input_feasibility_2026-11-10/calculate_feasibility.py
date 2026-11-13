"""397 nm fiber-input and shorter-double-pass feasibility, 2026-11-10.

Read-only with respect to the v5 layout and BOM. Generates calculations and
figures beside this file. All beam diameters are intensity 1/e^2 diameters.
The input fiber MFD of 3-4 um is a user-approved ESTIMATE, not a measurement.
"""
from __future__ import annotations

import hashlib
import heapq
import json
import math
import os
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
os.environ.setdefault("MPLCONFIGDIR", str(ROOT / ".runtime-cache/matplotlib"))

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

LAYOUT = ROOT / "layouts/397nm_schemeB_mechanical_v5/397nm_schemeB_Thorlabs_v5.json"
BOM = ROOT / "outputs/01a1aac9-cce6-7050-be04-70d37f5289dc/397nm_Scheme_B_v5_BOM_EN.xlsx"
OLD_ESTIMATES = ROOT / "layouts/397nm_EIT_grouped_v2/lens_estimates.json"
WL = 0.000397  # mm
MFDS = (3.0, 3.5, 4.0)  # um
CHANNELS = ("D", "P", "E3", "E2", "E1")


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def silica_index(wavelength_um=0.397):
    u = wavelength_um ** 2
    return math.sqrt(1 + sum(b * u / (u - c * c) for b, c in (
        (0.6961663, 0.0684043), (0.4079426, 0.1162414), (0.8974794, 9.896161))))


def efl(nominal_mm):
    # Catalog PCX curvature R = 0.46 * nominal EFL for these UVFS lenses.
    return 0.46 * nominal_mm / (silica_index() - 1)


def z_rayleigh(diameter_mm):
    return math.pi * (diameter_mm / 2) ** 2 / WL


def beam_diameter(q):
    return 2 * math.sqrt(-WL / (math.pi * (1 / q).imag))


def lens(q, focal_mm):
    return 1 / (1 / q - 1 / focal_mm)


def focus(q_before, focal_mm):
    q_after = lens(q_before, focal_mm)
    return {
        "waist_diameter_um": 2000 * math.sqrt(WL * q_after.imag / math.pi),
        "lens_to_waist_mm": -q_after.real,
        "waist_rayleigh_mm": q_after.imag,
        "diameter_at_lens_mm": beam_diameter(q_before),
        "curvature_at_lens_mm": None if abs((1 / q_before).real) < 1e-15 else 1 / (1 / q_before).real,
    }


def propagate_diameter(diameter_mm, length_mm):
    return diameter_mm * math.sqrt(1 + (length_mm / z_rayleigh(diameter_mm)) ** 2)


def geometry():
    data = json.loads(LAYOUT.read_text(encoding="utf-8"))
    components = {c["id"]: c for c in data["components"]}
    adjacency = {}
    for b in data["beams"]:
        a, c = (components[b[k]] for k in ("source", "target"))
        length = math.hypot(a["x"] - c["x"], a["y"] - c["y"])
        adjacency.setdefault(b["source"], []).append((b["target"], length))
    distances = {"c_laser": 0.0}
    heap = [(0.0, "c_laser")]
    while heap:
        distance, node = heapq.heappop(heap)
        if distance != distances[node]:
            continue
        for target, length in adjacency.get(node, []):
            total = distance + length
            if total < distances.get(target, float("inf")):
                distances[target] = total
                heapq.heappush(heap, (total, target))
    result = {}
    for channel in CHANNELS:
        p, a = [components[f"c_{kind}_{channel}"] for kind in ("focus", "aom")]
        result[channel] = {
            "source_to_focus_lens_mm": distances[f"c_focus_{channel}"],
            "focus_lens_to_aom_mm": math.hypot(p["x"] - a["x"], p["y"] - a["y"]),
        }
    return result


def run():
    before = {str(p.relative_to(ROOT)): digest(p) for p in (LAYOUT, BOM)}
    paths = geometry()
    collimators = []
    for model, fc in (("PAF2A-7A", 7.5), ("PAF2A-5A", 4.6)):
        for mfd in MFDS:
            diameter = 4 * WL * fc / (math.pi * mfd * 0.001)
            collimators.append({
                "model": model, "nominal_efl_mm": fc, "mfd_um": mfd,
                "output_waist_diameter_mm": diameter,
                "output_rayleigh_mm": z_rayleigh(diameter),
                "diameter_0p9m_after_waist_mm": propagate_diameter(diameter, 900),
                "maximum_downstream_waist_distance_mm_approx": z_rayleigh(diameter) / 2,
            })

    # These comparisons specify a locally flat wavefront at EACH focusing lens.
    # They are not predictions that one source collimator automatically supplies it.
    definitions = (
        ("baseline", 1.0, 200, 100, 100),
        ("shorter_cat_only", 1.0, 200, 100, 75),
        ("balanced", 0.75, 150, 75, 75),
        ("aggressive", 0.50, 100, 50, 50),
    )
    scenarios = []
    for name, diameter, fd, fe, fc in definitions:
        record = {"name": name, "local_input_diameter_mm": diameter,
                  "nominal_focus_dp_mm": fd, "nominal_focus_eit_mm": fe,
                  "nominal_cat_mm": fc, "cat_efl_397_mm": efl(fc)}
        for label, nominal in (("DP", fd), ("EIT", fe)):
            r = focus(complex(0, z_rayleigh(diameter)), efl(nominal))
            r["focus_efl_397_mm"] = efl(nominal)
            r["core_length_mm"] = r["lens_to_waist_mm"] + 2 * efl(fc)
            r["mirror_waist_diameter_mm"] = 4 * WL * efl(fc) / (math.pi * r["waist_diameter_um"] * 0.001)
            record[label] = r
        scenarios.append(record)
    for s in scenarios:
        for label in ("DP", "EIT"):
            s[label]["saved_mm"] = scenarios[0][label]["core_length_mm"] - s[label]["core_length_mm"]
            s[label]["saved_percent"] = 100 * s[label]["saved_mm"] / scenarios[0][label]["core_length_mm"]

    # Direct-replacement diagnostic: source collimator at the OLD laser exit,
    # source fiber a nominal focal length before the collimator. Its output q
    # has a waist about fc AFTER the lens. Retain old branch optical distances.
    # Evaluate actual waist location AND diameter at the current AOM plane.
    diagnostics = []
    for col in collimators:
        fc = col["nominal_efl_mm"]
        q_source = complex(-fc, col["output_rayleigh_mm"])
        for channel, g in paths.items():
            ff = efl(200 if channel in ("D", "P") else 100)
            q_at_lens = q_source + g["source_to_focus_lens_mm"]
            r = focus(q_at_lens, ff)
            r.update({"model": col["model"], "mfd_um": col["mfd_um"], "channel": channel})
            r["waist_shift_from_current_aom_mm"] = r["lens_to_waist_mm"] - g["focus_lens_to_aom_mm"]
            r["diameter_at_current_aom_um"] = 1000 * beam_diameter(lens(q_at_lens, ff) + g["focus_lens_to_aom_mm"])
            diagnostics.append(r)

    propagation = [{"launch_waist_diameter_mm": d, "rayleigh_mm": z_rayleigh(d),
                    "diameter_at_0p5m_mm": propagate_diameter(d, 500),
                    "diameter_at_0p9m_mm": propagate_diameter(d, 900),
                    "diameter_at_1m_mm": propagate_diameter(d, 1000)} for d in (1.0, 0.75, 0.5)]
    targets = [{"target_local_diameter_mm": d, "mfd_um": m,
                "required_collimator_efl_mm_if_directly_collimated": math.pi * d * (m * 0.001) / (4 * WL)}
               for d in (1.0, 0.75, 0.5) for m in MFDS]

    # Cross-check against the saved v2 Gaussian estimates used in the v5 geometry.
    old = json.loads(OLD_ESTIMATES.read_text(encoding="utf-8"))
    residuals = {}
    for name, label in (("LA4102_A", "DP"), ("LA4380_A", "EIT")):
        residuals[name] = {key: abs(scenarios[0][label][key] - old[name][key])
                           for key in ("waist_diameter_um", "lens_to_waist_mm")}
        assert max(residuals[name].values()) < 1e-9
    cat_errors = []
    for nominal in (50, 75, 100):
        f = efl(nominal)
        for diameter_um in (50, 100):
            q0 = complex(0, z_rayleigh(diameter_um / 1000))
            returned = lens(lens(q0 + f, f) + 2 * f, f) + f
            cat_errors.append(abs(returned - q0))
    assert max(cat_errors) < 1e-9
    after = {str(p.relative_to(ROOT)): digest(p) for p in (LAYOUT, BOM)}
    assert before == after

    result = {
        "date": "2026-11-10", "wavelength_nm": 397, "M_squared": 1.0,
        "diameter_convention": "intensity 1/e^2; waist radius w = diameter / 2",
        "mfd_assumption_um": [3, 4], "silica_n397": silica_index(),
        "fiberport_efl_status": "catalog nominal EFL used; exact 397 nm EFL and MFD are unmeasured",
        "aom_targets": "Inherited design targets: DP diameter 100 um; EIT diameter 50 um. Vendor diameter definition remains to be confirmed.",
        "paths_from_old_laser_exit": paths, "collimators": collimators,
        "local_mode_matched_scenarios": scenarios, "launch_propagation": propagation,
        "target_collimator_focal_lengths": targets, "direct_replacement_diagnostic": diagnostics,
        "diagnostic_geometry_assumption": "The collimator is placed at old laser output (300,540 mm); actual fiber-output position is not fixed. Distances are geometric all-air distances, neglecting PBS/waveplate/crystal propagation.",
        "mechanical_observation": {"current_cat_lens_to_qwp_mm": 34.0, "current_qwp_to_selector_mm": 33.0,
            "current_selector_to_retro_mm": efl(100) - 67,
            "current_cat_to_retro_mm": efl(100), "75mm_class_available_mm": efl(75),
            "75mm_class_shortfall_to_current_spacing_mm": efl(100) - efl(75)},
        "limitations": [
            "No updated mechanical layout, BOM, Git commit, or GitHub upload is produced.",
            "Core length is focusing-lens principal plane to retro mirror, excluding PBS/HWP clearances and fiber-output walks. It is not board area.",
            "A shorter cat's eye is optically possible independently of changing the incident beam diameter.",
            "Keeping the current QWP/selector/retro spacing requires about 98 mm. A 75 mm class cat's eye requires relocation or different mechanics; the Doppler ELL15 is especially limiting.",
            "The moderate and aggressive cases require the specified local diameter AND nearly flat wavefront at every focusing lens. One source collimator does not enforce both along unequal paths.",
            "Apertures, crystal refractive propagation, aberrations, M2, UV solarization, power budget, RF-dependent diffraction, and real rescue-order selection are not validated.",
            "Order separation in the ideal cat-eye back focal plane scales with f_cat; at fixed AOM waist, beam size there also scales with f_cat. Absolute hardware tolerances do not scale automatically.",
            "Input fiber polarization and connector must be verified. Non-PM input may cause PBS power split drift. Output-fiber mode matching must be recomputed separately."
        ],
        "verification": {"baseline_residuals": residuals, "cat_eye_round_trip_max_q_error_mm": max(cat_errors),
                         "protected_files_before": before, "protected_files_after": after, "protected_files_unchanged": before == after},
        "references": [
            {"title": "Thorlabs PAF2 user guide, Rev P (2024-08-05), manufacturer PDF hosted by Manuals+; PDF pp. 9 and 13", "url": "https://manuals.plus/m/c6ad7bec3b9f8907207a6ce4ee57530e41b71b79d10b31423cc3b553c9f51ba9_optim.pdf"},
            {"title": "Thorlabs FiberPort product family", "url": "https://www.thorlabs.com/fiberport-collimators-couplers"},
            {"title": "Donley et al., Double-pass acousto-optic modulator system, RSI 76, 063112 (2005)", "url": "https://tsapps.nist.gov/publication/get_pdf.cfm?pub_id=50095"},
            {"title": "Brimrose generic free-space AO modulator family, not a 397 nm custom-unit efficiency guarantee", "url": "https://www.brimrose.com/free-space-ao/acousto-optic-modulators"},
        ],
    }
    (HERE / "feasibility_calculations.json").write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    make_plot(result)
    make_report(result)
    print(json.dumps({"paths": paths, "collimators": collimators, "scenarios": scenarios,
                      "central_mfd_direct_replacement": [d for d in diagnostics if d["mfd_um"] == 3.5],
                      "propagation": propagation, "verification": result["verification"]}, indent=2))


def make_plot(result):
    plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 10, "axes.spines.top": False, "axes.spines.right": False})
    fig, axes = plt.subplots(1, 2, figsize=(13.8, 5.6), layout="constrained")
    fig.suptitle("397 nm fiber input: Gaussian feasibility and DP length", fontsize=16, weight="bold")
    ax = axes[0]
    distance = np.linspace(0, 1.05, 240)
    for diameter, color in ((1.0, "#355C9B"), (0.75, "#138A72"), (0.5, "#C2643D")):
        zr = z_rayleigh(diameter) / 1000
        ax.plot(distance, diameter * np.sqrt(1 + (distance / zr) ** 2), lw=2.5, color=color,
                label=f"Launch waist D = {diameter:.2f} mm; zR = {zr:.2f} m")
    paths = list(result["paths_from_old_laser_exit"].values())
    low = min(p["source_to_focus_lens_mm"] for p in paths) / 1000
    high = max(p["source_to_focus_lens_mm"] for p in paths) / 1000
    ax.axvspan(low, high, color="#D7E1EB", alpha=0.4)
    ax.text((low + high) / 2, 0.56, "Current source-to-lens range\n0.45-0.88 m", ha="center", color="#3D5068", fontsize=9)
    ax.set(xlabel="Distance from launch waist (m)", ylabel="Beam diameter D, intensity 1/e2 (mm)",
           title="A smaller launch beam diverges faster", xlim=(0, 1.05), ylim=(0.45, 1.27))
    ax.grid(alpha=0.17)
    ax.legend(loc="upper left", fontsize=9)
    ax = axes[1]
    labels = ["Current", "Cat 75 only", "Balanced", "Aggressive"]
    y = np.arange(4)
    for offset, key, color in ((-0.18, "DP", "#355C9B"), (0.18, "EIT", "#138A72")):
        vals = [s[key]["core_length_mm"] for s in result["local_mode_matched_scenarios"]]
        ax.barh(y + offset, vals, height=0.32, color=color, label="Doppler / Pumping" if key == "DP" else "EIT")
        for yi, value in zip(y + offset, vals):
            ax.text(value + 4, yi, f"{value:.0f}", va="center", fontsize=9)
    ax.set(yticks=y, yticklabels=labels, xlabel="Focusing lens to retro mirror (mm)", xlim=(0, 445),
           title="Core length with local mode matching")
    ax.invert_yaxis()
    ax.legend(loc="lower right", fontsize=9)
    ax.grid(axis="x", alpha=0.17)
    fig.supxlabel("Assumptions: M2 = 1; local input D = 1.00 / 1.00 / 0.75 / 0.50 mm.\nShorter cat-eye cases require new mechanical spacing; board-area savings are not established.", fontsize=9)
    fig.savefig(HERE / "fiber_input_feasibility.png", dpi=200, facecolor="white")
    fig.savefig(HERE / "fiber_input_feasibility.svg", facecolor="white")
    plt.close(fig)


def make_report(r):
    colrows = "".join(f"<tr><td>{c['model']}</td><td>{c['nominal_efl_mm']:.1f}</td><td>{c['mfd_um']:.1f}</td><td>{c['output_waist_diameter_mm']:.3f}</td><td>{c['output_rayleigh_mm']/1000:.3f}</td></tr>" for c in r["collimators"])
    scenario_rows = "".join(f"<tr><td>{s['name']}</td><td>{s['local_input_diameter_mm']:.2f}</td><td>{s['nominal_focus_dp_mm']} / {s['nominal_focus_eit_mm']} / {s['nominal_cat_mm']}</td><td>{s['DP']['waist_diameter_um']:.1f} / {s['EIT']['waist_diameter_um']:.1f}</td><td>{s['DP']['core_length_mm']:.1f} / {s['EIT']['core_length_mm']:.1f}</td><td>{s['DP']['saved_percent']:.1f}% / {s['EIT']['saved_percent']:.1f}%</td></tr>" for s in r["local_mode_matched_scenarios"])
    diagrows = "".join(f"<tr><td>{d['model']}</td><td>{d['channel']}</td><td>{r['paths_from_old_laser_exit'][d['channel']]['source_to_focus_lens_mm']:.1f}</td><td>{d['diameter_at_lens_mm']:.3f}</td><td>{d['waist_diameter_um']:.1f}</td><td>{d['waist_shift_from_current_aom_mm']:+.1f}</td><td>{d['diameter_at_current_aom_um']:.1f}</td></tr>" for d in r["direct_replacement_diagnostic"] if d['mfd_um'] == 3.5)
    refs = "".join(f"<li><a href='{x['url']}'>{x['title']}</a></li>" for x in r["references"])
    limits = "".join(f"<li>{s}</li>" for s in r["limitations"])
    html = f"""<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>397 nm fiber input and compact double-pass feasibility</title>
<style>body{{max-width:1180px;margin:42px auto;padding:0 26px;font:16px/1.65 system-ui,sans-serif;color:#203047;background:#fafbfd}}h1{{font-size:30px;line-height:1.25}}h2{{font-size:21px;margin-top:34px}}table{{border-collapse:collapse;width:100%;font-size:14px;background:white}}th,td{{padding:9px 10px;border:1px solid #ccd6e0;text-align:left}}th{{background:#eaf0f6}}.callout{{border-left:5px solid #138a72;background:#eaf7f2;padding:16px 20px}}.condition{{border-left:5px solid #bf7931;background:#fff4df;padding:14px 20px}}img{{width:100%;height:auto}}code{{background:#edf1f5;padding:2px 5px}}a{{color:#265ca3}}.small{{font-size:14px;color:#52647a}}@media print{{body{{margin:12px;font-size:11px}}h2{{break-after:avoid}}table,img{{break-inside:avoid}}}}</style>
<h1>397 nm fiber input and compact double-pass feasibility</h1>
<p class="small">2026-11-10 · Based on Scheme B v5 · Input fiber MFD provisionally 3-4 µm · All quoted beam sizes are intensity 1/e² diameters, not radii.</p>
<div class="callout"><b>Result:</b> Fiber delivery is compatible with the design. A 7.5 mm adjustable FiberPort is the lower-change candidate for the current 1 mm beam scale. A 4.6 mm adjustable FiberPort is a candidate for a smaller-beam redesign. The balanced design can reduce the lens-to-retro core by about 25%, provided each branch is mode matched and its mechanical spacing is redesigned.</div>
<p>The proposed topology is: laser → existing fiber launch/docking unit → fiber → adjustable collimator → group splitter → independent double passes. No frequency offsets change through the passive fiber. No updated assembly layout or purchasing decision is implied by these calculations.</p>
<h2>1. Design inputs and formulas</h2>
<p>The saved v5 design uses LA4102-A (200 mm class) for Doppler/Pumping focusing and LA4380-A (100 mm class) for EIT focusing and all five cat-eye lenses. Its Gaussian estimate assumes a local 1.00 mm diameter and flat wavefront at every focusing lens, with M² = 1. The inherited AOM target diameters are about 100 µm for Doppler/Pumping and 50 µm for EIT; their 1/e² interpretation still requires vendor confirmation.</p>
<p><code>Dcoll ≈ 4 λ fcoll / (π MFD)</code><br><code>dAOM ≈ 4 λ ff / (π Dlocal)</code><br><code>zR = π (D/2)² / λ</code><br><code>q → q + L; q → 1 / (1/q − 1/f)</code></p>
<p>UV fused-silica focal lengths are estimated from the same Sellmeier model and curvature scaling as the saved project: n(397 nm) = {r['silica_n397']:.8f}. Thus nominal 50/75/100/150/200 mm correspond to approximately {efl(50):.2f}/{efl(75):.2f}/{efl(100):.2f}/{efl(150):.2f}/{efl(200):.2f} mm. Mechanical distances are not measured from a mount center or lens surface.</p>
<h2>2. Collimator candidates</h2>
<p>PAF2A-7A and PAF2A-5A are adjustable FC/APC aspheric FiberPorts with 350-700 nm AR coating. Connector compatibility is conditional on the actual input fiber termination. Both must be adjusted at 397 nm. The manufacturer's tabulated 1.23/0.75 mm outputs use 450 nm and a specified 3.5 µm MFD fiber; they are not fixed output diameters at 397 nm. Here nominal EFL is used; exact 397 nm EFL remains to be calibrated.</p>
<table><thead><tr><th>Candidate</th><th>Nominal EFL (mm)</th><th>MFD (µm)</th><th>Calculated output waist D (mm)</th><th>Rayleigh range (m)</th></tr></thead><tbody>{colrows}</tbody></table>
<p>For a direct 1.00 mm collimated diameter, the ideal EFL is 5.94-7.91 mm over MFD 3-4 µm. For 0.75 mm, it is 4.45-5.94 mm. A fixed 4.6 or 7.5 mm EFL therefore cannot guarantee the target across the full unknown MFD range. Axial collimator adjustment changes wavefront curvature and waist position; it is not an independent zoom control. Measure the output mode, then select lens powers or add an appropriate mode-matching telescope if needed.</p>
<h2>3. Optical length comparison</h2>
<div class="condition">The table specifies the local diameter and a nearly flat wavefront at each focusing lens. It does not assume that choosing one common collimator automatically satisfies these conditions. Core length means focusing lens → AOM → cat lens → retro mirror, excluding input PBS/HWP spacing and output fiber walks.</div>
<table><thead><tr><th>Case</th><th>Local D (mm)</th><th>Nominal fDP / fEIT / fcat (mm)</th><th>AOM waist dDP / dEIT (µm)</th><th>Core length DP / EIT (mm)</th><th>Length saved DP / EIT</th></tr></thead><tbody>{scenario_rows}</tbody></table>
<p>Shortening only the cat-eye lens from 100 to 75 mm class saves about 48.9 mm in every branch without requiring a smaller AOM waist or smaller input beam. The balanced case additionally reduces the focusing-lens distance. An ideal cat-eye with both spacings equal to f has round-trip ray matrix −I, so its mode-return property is retained when f is reduced. This does not establish diffraction efficiency or mechanical fit.</p>
<img src="fiber_input_feasibility.png" alt="Gaussian beam propagation and optical-core length comparison">
<h2>4. Long distribution paths matter</h2>
<p>The current layout has 445.8-876.9 mm from the old laser output to the focusing lenses. The following diagnostic puts the new collimator at that old output point and retains the old lens positions, using MFD = 3.5 µm. It is a sensitivity calculation, not a proposed layout. Optical elements other than the focusing lens are treated as zero-power elements in air.</p>
<table><thead><tr><th>Collimator</th><th>Branch</th><th>Source→lens (mm)</th><th>D at lens (mm)</th><th>New waist diameter (µm)</th><th>Waist shift from existing AOM (mm)</th><th>Diameter at existing AOM (µm)</th></tr></thead><tbody>{diagrows}</tbody></table>
<p>A smaller launch beam has a shorter Rayleigh range. A 0.50 mm waist grows to {propagate_diameter(.5,900):.3f} mm after 0.90 m, while a 0.75 mm waist grows to {propagate_diameter(.75,900):.3f} mm. Moving the collimator closer to the distribution optics, choosing the waist position, or providing group/branch mode matching may be needed. The fiber gives freedom to relocate the source, but its final exit position is not yet specified.</p>
<h2>5. Mechanical implications and recommendation</h2>
<p>The present cat-lens→QWP→selector→retro spacings are 34.0 + 33.0 + 30.8 ≈ 97.8 mm. A 75 mm class UVFS lens offers only 73.3 mm from lens to mirror, leaving a 24.4 mm shortfall relative to that arrangement. The QWP could be moved to the AOM side of the cat lens, or thinner selection hardware could be used, subject to a fresh clearance and polarization review. The Doppler ELL15 rescue selector is a particular constraint.</p>
<p><b>Recommended next design direction:</b> retain the 100/50 µm AOM waist targets. Use PAF2A-7A as the current-layout candidate; consider PAF2A-5A only with a deliberate smaller-beam propagation design. Investigate a 0.75 mm local beam with 150/75 mm focusing lenses. Evaluate 75 mm cat-eye lenses on branches where mechanics permit; initially retain the 100 mm cat-eye on Doppler if the existing ELL15 arrangement is retained. That conservative Doppler variant saves about 49.5 mm (13%) in its core. Do not assume the entire board can shrink by the same percentage.</p>
<p>In an ideal cat-eye, absolute first-order separation and beam diameter at the back focal plane both scale with fcat at fixed AOM waist. Their normalized separation is therefore not intrinsically worse; the real selector aperture, return mirror alignment, and stage clearances still need checking. A smaller AOM waist itself would change divergence and interaction length, so it is not the preferred compacting mechanism here.</p>
<h2>6. Verification and remaining limits</h2><p>The baseline calculation reproduces the saved project estimates to numerical precision. The 50/75/100 mm cat-eye round-trip q checks pass. SHA-256 checks confirm that the v5 layout and priced English BOM are unchanged. The calculation script and full numerical data are included alongside this report.</p>
<ul>{limits}</ul><h2>References</h2><ul>{refs}</ul></html>"""
    (HERE / "397nm_fiber_input_feasibility.html").write_text(html, encoding="utf-8")


if __name__ == "__main__":
    run()
