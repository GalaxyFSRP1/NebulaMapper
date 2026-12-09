import json
import re
import zipfile
from itertools import combinations
from pathlib import Path

import numpy as np

from . import export_v4


DIFF_RANK = {"Easy": 1, "Normal": 3, "Hard": 5, "Expert": 7, "ExpertPlus": 9}
NJS_STARS = [0.5, 1.5, 2.5, 3.5, 4.5, 5.5, 6.5, 7.5, 8.5, 9.5, 10.5, 11.5, 12.5, 13.5, 14.5]
NJS_MEDIAN = [10.5, 10, 12, 14, 15, 16, 16, 17, 18, 19, 20, 20.5, 20.1, 20.2, 20]


def typical_njs(stars):
    return round(float(np.interp(stars, NJS_STARS, NJS_MEDIAN)) * 2) / 2


REACTION_STARS = [2, 3.5, 4.5, 5.5, 6.5, 7.5, 8.5, 9.5, 10.5, 11.5, 13]
REACTION_MS = [1338, 1071, 893, 845, 754, 664, 596, 579, 526, 505, 476]


def spawn_offset(stars, njs, bpm, reaction_ms=None):
    if not np.isfinite(bpm) or bpm <= 0 or not np.isfinite(njs):
        raise ValueError("Reaction time requires a positive BPM and finite note jump speed.")
    beat = 60 / bpm
    half = 4.0
    while njs * beat * half > 17.999:
        half /= 2
    if reaction_ms is None:
        reaction_ms = float(np.interp(stars, REACTION_STARS, REACTION_MS))
    want = reaction_ms / 1000 / beat
    return round(max(want, 0.25) - half, 6)


def difficulty_for(stars):
    for name, top in (("Easy", 4.1), ("Normal", 5.0), ("Hard", 6.5), ("Expert", 9.0)):
        if stars < top:
            return name
    return "ExpertPlus"


def difficulty_names(stars):
    names = list(DIFF_RANK)
    order = sorted(range(len(stars)), key=lambda i: stars[i])
    want = [names.index(difficulty_for(stars[i])) for i in order]
    best = min(combinations(range(len(names)), len(stars)), key=lambda c: sum(abs(x - w) for x, w in zip(c, want)))
    out = [None] * len(stars)
    for i, k in zip(order, best):
        out[i] = names[k]
    return out


def safe_name(s: str) -> str:
    return re.sub(r'[\\/:*?"<>|]', "_", s).strip()


def v2_walls(walls):
    out = []
    for w in walls:
        full = w["layer"] == 0 and w["height"] >= 3
        line, width = int(w["line"]), int(w["width"])
        out.append({"_time": round(float(w["beat"]), 5), "_lineIndex": line, "_type": 0 if full else 1,
                    "_duration": round(float(w["duration"]), 5), "_width": width})
    return out


def v3_difficulty(notes, bombs, walls, arcs, tempo_changes, lights=(), chains=(), color_boxes=(), group_motion=None):
    r = lambda x: round(float(x), 5)
    group_motion = group_motion or {}
    fx_events, fx_groups = [], []
    for group in group_motion.get("fx", ()):
        boxes = []
        for box in group["e"]:
            lo = len(fx_events)
            fx_events.extend(box["l"])
            boxes.append({**box, "l": list(range(lo, len(fx_events)))})
        fx_groups.append({**group, "e": boxes})
    return {
        "version": "3.3.0",
        "bpmEvents": [{"b": r(b), "m": float(m)} for b, m in tempo_changes],
        "rotationEvents": [],
        "colorNotes": sorted(({"b": r(n["beat"]), "x": int(n["line"]), "y": int(n["layer"]), "c": int(n["color"]),
                               "d": int(n["cut_dir"]), "a": 0} for n in notes), key=lambda o: o["b"]),
        "bombNotes": sorted(({"b": r(b["beat"]), "x": int(b["line"]), "y": int(b["layer"])} for b in bombs),
                            key=lambda o: o["b"]),
        "obstacles": sorted(({"b": r(w["beat"]), "x": int(w["line"]), "y": int(w["layer"]), "d": r(w["duration"]),
                              "w": int(w["width"]), "h": int(w["height"])} for w in walls), key=lambda o: o["b"]),
        "sliders": sorted(({"c": int(a["color"]), "b": r(a["beat"]), "x": int(a["line"]), "y": int(a["layer"]),
                            "d": int(a["dir"]), "mu": float(a["mult"]), "tb": r(a["tail_beat"]), "tx": int(a["tail_line"]),
                            "ty": int(a["tail_layer"]), "tc": int(a["tail_dir"]), "tmu": float(a["tail_mult"]),
                            "m": int(a["mid"])} for a in arcs), key=lambda o: o["b"]),
        "burstSliders": sorted(({"c": int(c["color"]), "b": r(c["beat"]), "x": int(c["line"]), "y": int(c["layer"]),
                                 "d": int(c["dir"]), "tb": r(c["tail_beat"]), "tx": int(c["tail_line"]),
                                 "ty": int(c["tail_layer"]), "sc": int(c["slices"]), "s": float(c["squish"])}
                                for c in chains), key=lambda o: o["b"]),
        "waypoints": [],
        "basicBeatmapEvents": [{"b": r(b), "et": t, "i": v, "f": 1.0} for b, t, v in lights], "colorBoostBeatmapEvents": [],
        "lightColorEventBoxGroups": list(color_boxes),
        "lightRotationEventBoxGroups": group_motion.get("rotation", []),
        "lightTranslationEventBoxGroups": group_motion.get("translation", []),
        "vfxEventBoxGroups": fx_groups, "_fxEventsCollection": {"_fl": fx_events, "_il": []},
        "basicEventTypesWithKeywords": {"d": []},
        "useNormalEventsAsCompatibleEvents": not (color_boxes or any(group_motion.values())),
    }


def write_level(folder: Path, audio: bytes, notes, bpm: float, title: str, label: str,
                njs: float = 18.0, difficulty="ExpertPlus", tempo_changes=(), bombs=None, walls=None, arcs=None,
                description="Generated by a machine-learning model, not mapped by hand.", fmt="v2", lights=()):
    level = dict(difficulty=difficulty, notes=notes, label=label, njs=njs, bombs=bombs, walls=walls, arcs=arcs,
                 lights=lights)
    return write_pack(folder, audio, bpm, title, [level], tempo_changes, description, fmt)


def write_pack(folder: Path, audio: bytes, bpm: float, title: str, levels, tempo_changes=(),
               description="Generated by a machine-learning model, not mapped by hand.", fmt="v2", cover=None, artist="",
               environment="DefaultEnvironment"):
    folder = Path(folder)
    if audio:
        audio = export_v4.vorbis(audio)
    folder.mkdir(parents=True, exist_ok=True)
    (folder / "song.egg").write_bytes(audio)
    levels = sorted(levels, key=lambda lv: DIFF_RANK[lv["difficulty"]])
    names = [lv["difficulty"] for lv in levels]
    assert len(set(names)) == len(names), f"each difficulty once: {names}"
    info = {
        "_version": "2.1.0", "_songName": title, "_songSubName": "", "_songAuthorName": artist,
        "_levelAuthorName": "NebulaMapper (AI-generated)", "_beatsPerMinute": bpm, "_shuffle": 0, "_shufflePeriod": 0.5,
        "_previewStartTime": 30, "_previewDuration": 10, "_songFilename": "song.egg",
        "_coverImageFilename": "cover.jpg" if cover else "", "_environmentName": environment, "_songTimeOffset": 0,
        "_environmentNames": [environment],
        "_difficultyBeatmapSets": [{
            "_beatmapCharacteristicName": "Standard",
            "_difficultyBeatmaps": [{
                "_difficulty": lv["difficulty"], "_difficultyRank": DIFF_RANK[lv["difficulty"]],
                "_beatmapFilename": f"{lv['difficulty']}Standard.dat",
                "_environmentNameIdx": 0,
                "_noteJumpMovementSpeed": lv["njs"],
                "_noteJumpStartBeatOffset": lv["jump_offset"] if "jump_offset" in lv else (
                    spawn_offset(lv["stars"], lv["njs"], bpm) if lv.get("stars") else 0),
                "_customData": {"_difficultyLabel": lv["label"], "_information": [description]},
            } for lv in levels],
        }],
    }
    charts = {}
    for lv in levels:
        charts[lv["difficulty"]] = _difficulty(lv["notes"], lv.get("bombs"), lv.get("walls"), lv.get("arcs"),
                                               tempo_changes, lv.get("lights", ()), "v3" if fmt == "v4" else fmt,
                                               lv.get("chains"), lv.get("color_boxes", ()), lv.get("group_motion"))
    if fmt == "v4":
        contents = export_v4.pack_files(info, charts, audio, bpm, tempo_changes)
    else:
        contents = {"Info.dat": json.dumps(info, indent=1)}
        contents.update({f"{name}Standard.dat": json.dumps(chart) for name, chart in charts.items()})
    for name, body in contents.items():
        (folder / name).write_text(body, encoding="utf-8")
    files = list(contents)
    if cover:
        (folder / "cover.jpg").write_bytes(cover)
        files.append("cover.jpg")
    with zipfile.ZipFile(folder.parent / (folder.name + ".zip"), "w", zipfile.ZIP_DEFLATED) as z:
        for f in files + ["song.egg"]:
            z.write(folder / f, f)
    return folder


def _difficulty(notes, bombs, walls, arcs, tempo_changes, lights, fmt, chains=None, color_boxes=(), group_motion=None):
    bombs = bombs if bombs is not None else []
    walls = walls if walls is not None else []
    arcs = arcs if arcs is not None else []
    chains = chains if chains is not None else []
    if fmt == "v3" or len(chains) or color_boxes or (group_motion and any(group_motion.values())):
        diff = v3_difficulty(notes, bombs, walls, arcs, tempo_changes, lights, chains, color_boxes, group_motion)
    else:
        objs = [{"_time": round(float(n["beat"]), 5), "_lineIndex": int(n["line"]), "_lineLayer": int(n["layer"]),
                 "_type": int(n["color"]), "_cutDirection": int(n["cut_dir"])} for n in notes]
        objs += [{"_time": round(float(b["beat"]), 5), "_lineIndex": int(b["line"]), "_lineLayer": int(b["layer"]),
                  "_type": 3, "_cutDirection": 0} for b in bombs]
        sliders = [{"_colorType": int(a["color"]), "_headTime": round(float(a["beat"]), 5),
                    "_headLineIndex": int(a["line"]), "_headLineLayer": int(a["layer"]),
                    "_headControlPointLengthMultiplier": float(a["mult"]), "_headCutDirection": int(a["dir"]),
                    "_tailTime": round(float(a["tail_beat"]), 5), "_tailLineIndex": int(a["tail_line"]),
                    "_tailLineLayer": int(a["tail_layer"]), "_tailControlPointLengthMultiplier": float(a["tail_mult"]),
                    "_tailCutDirection": int(a["tail_dir"]), "_sliderMidAnchorMode": int(a["mid"])} for a in arcs]
        diff = {
            "_version": "2.6.0",
            "_notes": sorted(objs, key=lambda o: o["_time"]),
            "_obstacles": sorted(v2_walls(walls), key=lambda o: o["_time"]),
            "_sliders": sorted(sliders, key=lambda o: o["_headTime"]), "_waypoints": [],
            "_events": sorted([{"_time": float(b), "_type": 100, "_value": 0, "_floatValue": float(m)}
                               for b, m in tempo_changes]
                              + [{"_time": b, "_type": t, "_value": v, "_floatValue": 1.0} for b, t, v in lights],
                              key=lambda o: o["_time"]),
        }
    return diff
