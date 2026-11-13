"""Select a 397 nm input collimator using the user-reported 3.3 um MFD.

This is an optical selection study, not a changed layout or purchase release.
All beam sizes are intensity 1/e^2 diameters; nominal collimator EFLs are used.
"""
from __future__ import annotations

import html
import importlib.util
import json
import math
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
spec = importlib.util.spec_from_file_location(
    "feasibility", ROOT / "outputs/fiber_input_feasibility_2026-11-10/calculate_feasibility.py"
)
m = importlib.util.module_from_spec(spec)
spec.loader.exec_module(m)
MFD_MM = 0.0033

SOURCES = [
    {"title": "S+K 60FC-SF-4-M6.2-01 official specification", "url": "https://www.sukhamburg.com/products/details/60FC-SF-4-M6_2-01"},
    {"title": "Thorlabs PAF2 official user guide, Rev P, hosted mirror; PDF page 9", "url": "https://manuals.plus/m/c6ad7bec3b9f8907207a6ce4ee57530e41b71b79d10b31423cc3b553c9f51ba9_optim.pdf"},
    {"title": "Thorlabs UV fused-silica lenses, 350-700 nm; curvature and model table", "url": "https://www.thorlabs.de/newgrouppage9.cfm?objectgroup_id=6508&pn=LA4148-A"},
    {"title": "TOPTICA official iChrome CLE sheet distinguishes FC/AFC and FC/APC; not a datasheet for the user's exact cable", "url": "https://www.toptica.com/downloads/pif/product-info_TOPTICA_iChrome-CLE_en.pdf"},
]


def bisect(fn, low, high):
    assert fn(low) * fn(high) < 0
    for _ in range(90):
        mid = (low + high) / 2
        if fn(low) * fn(mid) <= 0:
            high = mid
        else:
            low = mid
    return (low + high) / 2


def calculate():
    protected = (m.LAYOUT, m.BOM)
    before = {str(p.relative_to(ROOT)): m.digest(p) for p in protected}
    paths = m.geometry()
    zr_fiber = m.z_rayleigh(MFD_MM)
    candidates = []
    max_source_q_error = 0
    max_focus_residual = 0
    for model, fc, use in (
        ("60FC-SF-4-M6.2-01", 6.2, "Preferred optical match retaining 200/100 mm class focusing lenses; non-Thorlabs alternative"),
        ("PAF2A-7A", 7.5, "Thorlabs larger-beam alternative; not a direct 1 mm replacement"),
        ("PAF2A-5A", 4.6, "Thorlabs compact-redesign candidate, paired with 150/75 mm class focusing lenses"),
    ):
        q_source = m.lens(complex(fc, zr_fiber), fc)
        d_source = 4 * m.WL * fc / (math.pi * MFD_MM)
        analytical_q = complex(-fc, fc * fc / zr_fiber)
        max_source_q_error = max(max_source_q_error, abs(q_source - analytical_q))
        branches = []
        for channel, geom in paths.items():
            nominal_f = 200 if channel in ("D", "P") else 100
            f = m.efl(nominal_f)
            q_in = q_source + geom["source_to_focus_lens_mm"]
            old_a = geom["focus_lens_to_aom_mm"]
            focused = m.focus(q_in, f)
            total_source_aom = geom["source_to_focus_lens_mm"] + old_a

            # Move only the focusing lens upstream/downstream on the same beam
            # line. The AOM and source planes remain fixed in this 1-D model.
            def real_q_at_aom(a):
                return (m.lens(q_source + total_source_aom - a, f) + a).real

            new_a = bisect(real_q_at_aom, 0.7 * f, 1.3 * f)
            q_aom_adjusted = m.lens(q_source + total_source_aom - new_a, f) + new_a
            max_focus_residual = max(max_focus_residual, abs(q_aom_adjusted.real))
            branches.append({
                "channel": channel, "nominal_focus_mm": nominal_f,
                "source_to_focus_lens_mm": geom["source_to_focus_lens_mm"],
                "current_lens_to_aom_mm": old_a,
                "waist_diameter_with_existing_lens_position_um": focused["waist_diameter_um"],
                "waist_shift_downstream_of_existing_aom_mm": focused["lens_to_waist_mm"] - old_a,
                "diameter_at_existing_aom_um": m.beam_diameter(m.lens(q_in, f) + old_a) * 1000,
                "adjusted_lens_to_aom_mm": new_a,
                "move_lens_upstream_mm": new_a - old_a,
                "adjusted_waist_at_aom_diameter_um": m.beam_diameter(q_aom_adjusted) * 1000,
            })
        candidates.append({
            "model": model, "nominal_efl_mm": fc, "use": use,
            "near_output_waist_diameter_mm": d_source,
            "output_rayleigh_mm": q_source.imag, "waist_after_collimator_mm": -q_source.real,
            "branch_diagnostic_old_source_location": branches,
        })

    local_scenarios = []
    for label, d, f_dp, f_eit, f_cat in (
        ("Current baseline", 1.0, 200, 100, 100),
        ("Compact Thorlabs, 75 mm cats", candidates[2]["near_output_waist_diameter_mm"], 150, 75, 75),
        ("Compact Thorlabs, 100 mm cats", candidates[2]["near_output_waist_diameter_mm"], 150, 75, 100),
    ):
        row = {"case": label, "local_diameter_mm": d, "nominal_cat_mm": f_cat}
        for kind, nominal_f in (("DP", f_dp), ("EIT", f_eit)):
            mode = m.focus(complex(0, m.z_rayleigh(d)), m.efl(nominal_f))
            mode["nominal_focus_mm"] = nominal_f
            mode["core_length_mm"] = mode["lens_to_waist_mm"] + 2 * m.efl(f_cat)
            row[kind] = mode
        local_scenarios.append(row)
    for row in local_scenarios:
        for kind in ("DP", "EIT"):
            base = local_scenarios[0][kind]["core_length_mm"]
            row[kind]["saved_percent"] = 100 * (base - row[kind]["core_length_mm"]) / base

    after = {str(p.relative_to(ROOT)): m.digest(p) for p in protected}
    assert before == after
    assert max_source_q_error < 1e-7
    assert max_focus_residual < 1e-9
    result = {
        "date": "2026-11-10", "wavelength_nm": 397, "M_squared": 1,
        "fiber_model_user_reported": "PMC-AFC/AFC", "mfd_um_user_reported": 3.3,
        "mfd_wavelength_status": "Assumed to apply at 397 nm; exact cable-specific wavelength specification not independently verified",
        "diameter_convention": "intensity 1/e^2; radius is half the quoted diameter",
        "ideal_collimator_efl_for_1mm_mm": math.pi * MFD_MM / (4 * m.WL),
        "recommendation": "For the least optical change, 60FC-SF-4-M6.2-01 is the best-matched evaluated candidate. It is outside the previous Thorlabs brand preference and is offered as an alternative, not substituted into the approved BOM. For an all-Thorlabs compact redesign, use PAF2A-5A with LA4874-A and LA4725-A as the design starting combination.",
        "connector_status": "Not confirmed. The exact PMC-AFC/AFC cable datasheet was not located. TOPTICA lists FC/AFC separately from FC/APC in other product sheets; those sheets do not prove either compatibility or incompatibility for this cable. Confirm key width, ferrule seating/length, 8-degree polish orientation, and PM-axis orientation with the supplier before ordering.",
        "candidates": candidates,
        "compact_local_mode_matched_scenarios": local_scenarios,
        "compact_models": {"input_collimator": "PAF2A-5A, quantity 1", "dp_focus": "LA4874-A, quantity 2", "eit_focus": "LA4725-A, quantity 3", "cat_eye": "Retain LA4380-A initially; LA4725-A is the 75 mm class alternative after mechanical redesign"},
        "assumptions_and_limits": [
            "Collimator catalog EFL is treated as its 397 nm EFL for estimates. Exact wavelength-dependent EFL and actual output q must be verified.",
            "The collimator principal plane is placed at the saved old laser output position. The new fiber-output location is not yet fixed.",
            "Thin-lens Gaussian propagation uses saved 2-D geometric path lengths and all-air propagation. PBS, waveplate, and AOM crystal refractive propagation, aberrations and mechanical principal-plane offsets are neglected.",
            "The small lens shifts are 1-D optical starting values, not a mechanical clearance approval.",
            "Compact rows assume the stated diameter and flat wavefront locally at every focusing lens. A single common collimator does not establish those conditions along all five unequal paths.",
            "The source beam for PAF2A-5A has a Rayleigh range near 0.98 m. The current 0.45-0.88 m distribution paths require a new propagation review for a compact layout.",
            "75 mm class cats require relocation of the QWP/selector hardware. Retain the Doppler 100 mm cat until ELL15 clearance is redesigned.",
            "AOM target diameters 100/50 um are inherited design targets, not newly confirmed vendor acceptance tolerances or measured diffraction-efficiency optima.",
            "This study concerns the common input fiber only. The six outgoing-fiber couplers require their own MFD and mode-matching specifications.",
        ],
        "verification": {"source_q_closed_form_max_error_mm": max_source_q_error,
                         "waist_recenter_max_real_q_residual_mm": max_focus_residual,
                         "layout_and_bom_unchanged": before == after,
                         "protected_hashes_before": before, "protected_hashes_after": after},
        "sources": SOURCES,
    }
    (HERE / "collimator_selection_mfd3p3.json").write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return result


def make_report(r):
    esc = html.escape
    candidates = "".join(f"<tr><td>{esc(c['model'])}</td><td>{c['nominal_efl_mm']:.1f}</td><td>{c['near_output_waist_diameter_mm']:.3f}</td><td>{esc(c['use'])}</td></tr>" for c in r["candidates"])
    branch_rows = "".join(f"<tr><td>{b['channel']}</td><td>{b['source_to_focus_lens_mm']:.1f}</td><td>{b['diameter_at_existing_aom_um']:.1f}</td><td>{b['adjusted_waist_at_aom_diameter_um']:.1f}</td><td>{b['move_lens_upstream_mm']:+.2f}</td></tr>" for b in r["candidates"][0]["branch_diagnostic_old_source_location"])
    compact_rows = "".join(f"<tr><td>{esc(c['case'])}</td><td>{c['local_diameter_mm']:.3f}</td><td>{c['DP']['nominal_focus_mm']} / {c['EIT']['nominal_focus_mm']}</td><td>{c['DP']['waist_diameter_um']:.1f} / {c['EIT']['waist_diameter_um']:.1f}</td><td>{c['DP']['core_length_mm']:.1f} / {c['EIT']['core_length_mm']:.1f}</td></tr>" for c in r["compact_local_mode_matched_scenarios"])
    limits = "".join(f"<li>{esc(x)}</li>" for x in r["assumptions_and_limits"])
    refs = "".join(f"<li><a href='{esc(x['url'], quote=True)}'>{esc(x['title'])}</a></li>" for x in SOURCES)
    report = f"""<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>397 nm collimator selection — MFD 3.3 µm</title>
<style>body{{max-width:1120px;margin:40px auto;padding:0 24px;font:16px/1.65 system-ui,sans-serif;color:#213247;background:#fafbfd}}h1{{font-size:30px}}h2{{font-size:21px;margin-top:30px}}table{{border-collapse:collapse;width:100%;font-size:14px;background:white}}th,td{{padding:10px;border:1px solid #ccd7e2;text-align:left}}th{{background:#eaf0f6}}.decision{{padding:18px 22px;background:#e9f5ef;border-left:5px solid #248166}}.condition{{padding:16px 20px;background:#fff4df;border-left:5px solid #bc7f2b}}a{{color:#235e9d}}code{{background:#edf1f5;padding:2px 5px}}.small{{font-size:14px;color:#52647a}}</style></head><body>
<h1>397 nm collimator selection — MFD 3.3 µm</h1>
<p class="small">2026-11-10 · Scheme B v5 geometry · User-reported fiber: PMC-AFC/AFC · All beam sizes are intensity 1/e² diameters.</p>
<div class="decision"><b>Preferred optical match for the current focusing lenses:</b> Schäfter + Kirchhoff <b>60FC-SF-4-M6.2-01</b>. Its nominal 6.2 mm EFL produces approximately <b>0.950 mm</b> output diameter with a 3.3 µm mode at 397 nm. This is a non-Thorlabs alternative to the user's earlier brand preference. For an all-Thorlabs compact redesign, use <b>PAF2A-5A + LA4874-A / LA4725-A</b> as a starting combination.</div>
<p>The ideal collimator EFL for a 1.00 mm output is <b>{r['ideal_collimator_efl_for_1mm_mm']:.3f} mm</b>, from <code>D = 4 λ f / (π MFD)</code>. Thus the previous 7.5 mm candidate is a 1.15 mm source, not a direct 1.00 mm replacement.</p>
<h2>Candidate comparison</h2><table><tr><th>Model</th><th>Nominal EFL (mm)</th><th>Calculated output D (mm)</th><th>Design use</th></tr>{candidates}</table>
<p>The S+K candidate has a 350–700 nm AR coating, FC-APC receptacle, fine-thread axial focus adjustment, 2.5 mm clear aperture, and Ø12 mm × (35.9 ± 1) mm housing. Its stated NA is 0.2; the ideal Gaussian mode here has a 1/e² angular scale of about 0.077 rad. An appropriate separate mount/adapter is required; this component is not mechanically substituted into the saved layout.</p>
<div class="condition"><b>Connector remains conditional.</b> {esc(r['connector_status'])} The user-supplied MFD is assumed to apply at 397 nm.</div>
<h2>Current-layout propagation: 6.2 mm collimator</h2>
<p>The following diagnostic retains the saved source and AOM positions. It compares the diameter at the existing AOM plane with a small upstream shift of each focusing lens to place the new waist at that AOM plane. The AOM targets are approximately 100 µm for D/P and 50 µm for EIT. These are optical estimates, not experimentally verified tolerances.</p>
<table><tr><th>Branch</th><th>Source→old focus lens (mm)</th><th>D at unchanged AOM (µm)</th><th>Waist D after focus shift (µm)</th><th>Move focus lens upstream (mm)</th></tr>{branch_rows}</table>
<p>A shared collimator still does not make all five branch modes identical. The predicted differences are small enough to make the 6.2 mm model the best-matched evaluated starting point; final alignment should use measured beam size and waist position, followed by diffraction-efficiency optimization.</p>
<h2>All-Thorlabs compact alternative</h2>
<p>Use <b>PAF2A-5A ×1</b> for the common input, <b>LA4874-A ×2</b> (150 mm class) for D/P focusing, and <b>LA4725-A ×3</b> (75 mm class) for EIT focusing. The calculated source diameter is 0.705 mm. The table below assumes that same diameter and a flat wavefront locally at each focusing lens; these conditions require a new distribution-path design. The 397 nm focusing EFLs are estimated using the saved fused-silica index and catalogue curvatures.</p>
<table><tr><th>Case</th><th>Local D (mm)</th><th>Focus class D/P / EIT (mm)</th><th>Waist D/P / EIT (µm)</th><th>Core length D/P / EIT (mm)</th></tr>{compact_rows}</table>
<p>With 75 mm class cats, the optical core is about 25% shorter. Core length is focusing-lens principal plane → AOM → cat lens → retro mirror; it is not board area. Keeping the 100 mm cat on Doppler while shortening its focusing section gives about a 13% reduction and avoids assuming that the current ELL15 arrangement fits a 75 mm cat.</p>
<h2>Limits and verification</h2><ul>{limits}</ul>
<p>The source q calculation was cross-checked against its closed form, and the numerical lens shifts put the calculated waists at the AOM planes. Saved v5 layout and priced English BOM hashes are unchanged. No new mechanical layout or GitHub upload is included in this selection study.</p>
<p><a href="collimator_selection_mfd3p3.json">Full numerical results</a></p><h2>Sources checked</h2><ul>{refs}</ul></body></html>"""
    (HERE / "397nm_collimator_selection_mfd3p3.html").write_text(report, encoding="utf-8")


if __name__ == "__main__":
    result = calculate()
    make_report(result)
    print(json.dumps({"ideal_efl_mm": result["ideal_collimator_efl_for_1mm_mm"],
                      "preferred_branches": result["candidates"][0]["branch_diagnostic_old_source_location"],
                      "verification": result["verification"]}, indent=2))
