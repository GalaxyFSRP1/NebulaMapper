"""Fit a small audio cue model using authored GLS movement events."""

import csv
import hashlib
import json

import numpy as np

from . import beatmap, gls_audio, sample
from .environments import GLS_MOTION_GROUPS


def _motion_events(chart):
    v4 = str(chart.get("version", "")).startswith("4")
    for kind, name in ((2, "Rotation"), (3, "Translation")):
        is_rotation = kind == 2
        metadata = chart.get(f"light{name}Events", [])
        boxes = chart.get(f"light{name}EventBoxes", [])
        groups = (g for g in chart.get("eventBoxGroups", []) if g["t"] == kind) if v4 else chart.get(
            f"light{name}EventBoxGroups", [])
        for group in groups:
            for box in group["e"]:
                axis = boxes[box["e"]].get("a", 0) if v4 else box.get("a", 0)
                previous = 0.0
                for ref in sorted(box["l"], key=lambda r: r.get("b", 0)):
                    event = metadata[ref["i"]] if v4 else ref
                    at = ref.get("b", 0)
                    start = group["b"] + (previous if at > previous else at)
                    if not event.get("p", 0):
                        if is_rotation and event.get("l", 0) > 0:
                            yield start, group["g"], axis, 2
                        elif abs(event.get("r" if is_rotation else "t", 0.0)) > 1e-4:
                            yield start, group["g"], axis, 0 if is_rotation else 1
                    previous = at


def authored_motion(archive, meta):
    raw = beatmap._json(archive, "Info.dat")
    env = raw.get("_environmentName")
    index = meta.get("environment_index", -1)
    if raw.get("environmentNames") and index >= 0:
        env = raw["environmentNames"][index]
    elif raw.get("_environmentNames") and index >= 0:
        env = raw["_environmentNames"][index]
    if env not in GLS_MOTION_GROUPS:
        return []
    chart = beatmap._json(archive, meta.get("lightshow_file") or meta["filename"])
    caps = {group: (rotation, translation) for group, rotation, translation in GLS_MOTION_GROUPS[env]}
    return [(beat, category) for beat, group, axis, category in _motion_events(chart)
            if group in caps and 0 <= axis < 3 and caps[group][int(category == 1)] & (1 << axis)]


def load_example(path, name):
    with beatmap.open_map(path) as archive:
        info = beatmap.read_info(archive)
        diff = beatmap.read_difficulty(archive, info, "Standard", name)
        meta = next(d for d in info.difficulties if d["characteristic"].lower() == "standard"
                    and d["difficulty"].lower() == name.lower())
        events = authored_motion(archive, meta)
        y, rate = beatmap.read_audio(archive, info)
    if not events or not len(y):
        raise ValueError(f"{path}: expected supported GLS movement and readable audio")
    mel, fps = sample.song_mel(y, rate)
    times, features = gls_audio.motion_features(mel, fps, len(y) / rate)
    labels = np.zeros((len(times), len(gls_audio.TARGETS)))
    for beat, category in events:
        i = round((float(diff.tempo.to_seconds(beat)) + info.song_offset) / gls_audio.STEP)
        if 0 <= i < len(labels):
            labels[i, category] = 1
    if not labels.any():
        raise ValueError(f"{path}: no supported GLS movement events in {name}")
    return features, labels, hashlib.sha256(y.tobytes()).digest()


def fit(manifest, output, backend="auto"):
    native_fit = getattr(sample.NATIVE, "fit_gls", None)
    if backend == "rust" and native_fit is None:
        raise ValueError("Build the Rust extension with python scripts/build_native.py first")
    splits = {"train": [], "val": []}
    identities = {}
    with manifest.open(encoding="utf-8-sig", newline="") as source:
        rows = csv.DictReader(source)
        if not {"zip", "difficulty", "split", "song"}.issubset(rows.fieldnames or ()):
            raise ValueError("GLS manifest requires zip,difficulty,split,song columns")
        for row in rows:
            split, song = (row["split"] or "").strip(), (row["song"] or "").strip().casefold()
            path, difficulty = (row["zip"] or "").strip(), (row["difficulty"] or "").strip()
            if split not in splits or not song or not path or not difficulty:
                raise ValueError("Each GLS example requires a ZIP, difficulty, song ID and train or val split")
            features, labels, digest = load_example(manifest.parent / path, difficulty)
            for key in (song, digest):
                if identities.setdefault(key, split) != split:
                    raise ValueError(f"{row['zip']}: song appears in both splits")
            splits[split].append((features, labels))
    if not all(splits.values()):
        raise ValueError("GLS training requires both train and val examples")
    x, y = (np.concatenate(items) for items in zip(*splits["train"]))
    vx, vy = (np.concatenate(items) for items in zip(*splits["val"]))
    mean, scale = x.mean(0), np.maximum(x.std(0), 1.0)
    design = np.column_stack((np.ones(len(x)), (x - mean) / scale))
    if native_fit is not None and backend != "numpy":
        weights = np.asarray(native_fit(design, y))
        print("GLS fitting backend: Rust")
    else:
        regularizer = np.eye(design.shape[1]) * len(x) * 0.01
        regularizer[0, 0] = 0
        weights = np.linalg.solve(design.T @ design + regularizer, design.T @ y)
        print("GLS fitting backend: NumPy")
    prior = y.mean(0)
    profile = {"version": gls_audio.VERSION, "targets": gls_audio.TARGETS, "mean": mean.tolist(),
               "scale": scale.tolist(), "weights": weights.tolist(), "prior": prior.tolist()}
    baseline = float(np.mean((vy - prior) ** 2))
    loss = float(np.mean((vy - gls_audio.profile_scores(profile, vx)) ** 2))
    print(f"GLS validation Brier loss: baseline {baseline:.6f}, trained {loss:.6f}")
    if loss < baseline:
        output.mkdir(parents=True)
        path = output / "gls-profile.json"
        path.write_text(json.dumps(profile, indent=2), encoding="utf-8")
        print(f"saved {path}")
    else:
        print("No GLS profile beat the baseline on the held-out songs.")
