"""Keep the Nicol 6 media review inside actual compiled scenes."""
import json
from pathlib import Path


PATCHES = json.loads("{\"drama_yt.py\":[[\"        room = ROOM.get(sc[\\\"bg\\\"], \\\"indoor\\\")\",\"        if type(sc.get(\\\"nicol_source_scene\\\")) is int:\\n            S[\\\"nicol_source_scene\\\"] = sc[\\\"nicol_source_scene\\\"]\\n        room = ROOM.get(sc[\\\"bg\\\"], \\\"indoor\\\")\"],[\"        Path(args.marks).write_text(json.dumps(dict(total=round(epc[\\\"total\\\"], 2), lines=marks), ensure_ascii=False), encoding=\\\"utf-8\\\")\",\"        scene_marks = [\\n            dict(si=S[\\\"nicol_source_scene\\\"], t0=round(S[\\\"t0\\\"], 3), t1=round(S[\\\"t1\\\"], 3))\\n            for S in epc[\\\"scenes\\\"] if \\\"nicol_source_scene\\\" in S\\n        ]\\n        Path(args.marks).write_text(json.dumps(dict(total=round(epc[\\\"total\\\"], 2), lines=marks, scenes=scene_marks), ensure_ascii=False), encoding=\\\"utf-8\\\")\"]],\"drama_auto_produce.py\":[[\"        scenes.append(scn)\",\"        scn[\\\"nicol_source_scene\\\"] = si\\n        scenes.append(scn)\"]],\"drama_auto_review.py\":[[\"    windows = scene_windows(ep, marks, duration)\",\"    windows = scene_windows(ep, marks, duration)\\n    if epid == \\\"ep06\\\":\\n        # Adjacent silent scenes have no spoken marks and cannot share a guessed\\n        # window. Keep the same vision gate but use real rendered shot boundaries.\\n        try:\\n            rows = marks[\\\"scenes\\\"]\\n            bounds = {row[\\\"si\\\"]: row for row in rows}\\n            if len(rows) != len(bounds) or set(bounds) != {w[0] for w in windows}:\\n                raise ValueError(\\\"incomplete compiled scene timeline\\\")\\n            exact = []\\n            previous = 0.0\\n            for si, _, _, sc, core in windows:\\n                row = bounds[si]\\n                t0, t1 = float(row[\\\"t0\\\"]), float(row[\\\"t1\\\"])\\n                if not 0.0 <= previous <= t0 < t1 <= duration + .2:\\n                    raise ValueError(\\\"invalid compiled scene bounds\\\")\\n                previous = t1\\n                exact.append((si, t0, min(t1, duration), sc, core if sc.get(\\\"lines\\\") and core is not None and t0 < core < t1 else None))\\n            windows = exact\\n        except (KeyError, TypeError, ValueError):\\n            report[\\\"status\\\"] = \\\"deferred\\\"\\n            report[\\\"detail\\\"] = \\\"Nicol 6 requires valid compiled scene timing before vision review\\\"\\n            return report\"]]}")


def patch(root):
    for name, changes in PATCHES.items():
        path = root / name
        src = path.read_text(encoding="utf-8")
        for old, new in changes:
            if src.count(old) != 1 or new in src:
                raise RuntimeError(f"Unexpected engine source in {name}")
            src = src.replace(old, new, 1)
        compile(src, str(path), "exec")
        path.write_text(src, encoding="utf-8")


if __name__ == "__main__":
    patch(Path("."))
