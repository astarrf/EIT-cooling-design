"""Bounded search for v6 support geometry; does not change the layout file."""
import json
import build_fiber_compact_layout as m
from PySide6.QtWidgets import QApplication
from optolayout.scene import LayoutScene

app = QApplication([])
keys = ('body_overlaps', 'beam_body_intersections', 'bodies_off_board',
        'pedestal_or_base_allowance_overlaps', 'base_allowances_off_board',
        'service_allowance_conflicts', 'repository_bare_mount_issues', 'native_symbol_clashes')
best = None
tested = 0
for wm_x in (340., 330., 350., 320., 370., 360.):
    m.CONFIG['wm_prefold_x'] = wm_x
    for walk_y in (230., 235., 225., 220., 240.):
        m.CONFIG['e3_walk_y'] = walk_y
        lay, chains, *_ = m.make_layout()
        scene = LayoutScene(lay)
        scene.sync_from_schematic()
        scene.orient_all()
        scene.check_clashes()
        for a in (90., 75., 105., 60., 120., 45., 135., 0., 180., 270.):
            m.CONFIG['ma_e3_base_angle_deg'] = a
            report, *_ = m.mechanical(lay, scene, chains)
            tested += 1
            score = sum(len(report[k]) for k in keys) + (0 if report['fork_search']['solved'] else 20)
            if best is None or score < best['score']:
                best = {'score': score, 'tested': tested, 'config': dict(m.CONFIG),
                        'issues': {k: report[k] for k in keys if report[k]}, 'fork_search': report['fork_search']}
                print(json.dumps(best), flush=True)
            if score == 0:
                (m.HERE / 'geometry_search_result.json').write_text(json.dumps(best, indent=2), encoding='utf-8')
                raise SystemExit(0)
        scene.clear()
print(json.dumps({'no_clear_solution': True, 'tested': tested, 'best': best}), flush=True)
