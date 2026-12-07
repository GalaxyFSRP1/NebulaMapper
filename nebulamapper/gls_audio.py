"""Audio features and cue selection shared by GLS generation and training."""

import json
from pathlib import Path

import numpy as np
from scipy.ndimage import gaussian_filter1d
from scipy.signal import find_peaks

STEP = 0.5
TARGETS = ("rotation", "translation", "spin")
VERSION = 1
FEATURE_COUNT = 13


def motion_features(logmel, fps, duration):
    times = np.arange(0.0, duration, STEP)
    centers = (np.arange(len(logmel)) + 0.5) / fps
    loudness = []
    for band in np.array_split(np.asarray(logmel, dtype=np.float64), 3, axis=1):
        energy = np.mean(10 ** (band / 10), axis=1)
        loudness.append(10 * np.log10(gaussian_filter1d(energy, max(1, fps * 0.17)) + 1e-9))

    def at(query):
        return np.column_stack([np.interp(query, centers, band) for band in loudness])

    now = at(times)
    return times, np.column_stack((now - np.percentile(now, 65, axis=0), now - at(times - 1.5),
                                   at(times + 1.0) - now, now - at(times - 0.5),
                                   now.max(axis=1)))


def profile_scores(profile, features):
    mean, scale, weights = (np.asarray(profile[key], dtype=float) for key in ("mean", "scale", "weights"))
    return np.clip(np.column_stack((np.ones(len(features)), (features - mean) / scale)) @ weights, 0, 1)


def load_profile(path):
    profile = json.loads(Path(path).read_text(encoding="utf-8"))
    shapes = {"mean": (FEATURE_COUNT,), "scale": (FEATURE_COUNT,),
              "weights": (FEATURE_COUNT + 1, len(TARGETS)), "prior": (len(TARGETS),)}
    if (not isinstance(profile, dict) or profile.get("version") != VERSION
            or profile.get("targets") != list(TARGETS)):
        raise ValueError("Unsupported GLS profile format")
    for key, shape in shapes.items():
        values = np.asarray(profile.get(key), dtype=float)
        if values.shape != shape or not np.isfinite(values).all() or (key == "scale" and np.any(values <= 0)):
            raise ValueError(f"Invalid GLS profile {key}")
    return profile


def motion_cues(times, features, duration, dynamic, profile=None, concert=False):
    if not len(times) or duration < 1.6:
        return []
    active = (features[:, -1] > -38) & (features[:, :3].mean(1) > -16)
    scores = np.zeros((len(times), 3))
    if profile is not None:
        scores = profile_scores(profile, features) - np.asarray(profile["prior"], dtype=float)
    increase = features[:, 9:12]
    strength = np.maximum(increase[:, 0], increase.mean(1))
    drop_score = np.where(active, strength + 5 * scores[:, 2], 0)
    peaks, props = find_peaks(np.r_[0, drop_score, 0], height=5.0, prominence=3.5,
                              distance=round((5.5 if dynamic else 7.0) / STEP))
    candidates = []
    for index, height in zip(peaks - 1, props["peak_heights"]):
        sec = float(times[index])
        if sec < STEP or sec + 1.8 > duration:
            continue
        power = min(1.0, float(height) / 12)
        candidates.append((3, sec, min(duration, sec + (2.8 if dynamic else 3.2)), "drop", power))
        earlier = (times >= sec - 3.5) & (times <= sec - 0.5)
        rising = np.flatnonzero(earlier & active & (features[:, 3:6].mean(1) > 0.9))
        if len(rising) and sec - times[rising[0]] >= 1.4:
            candidates.append((2, float(times[rising[0]]), sec, "build", power))

    lift = np.where(active, features[:, 3:6].mean(1) + features[:, 6:9].mean(1) + 3 * scores[:, 1], 0)
    starts, _ = find_peaks(lift, height=4.0, prominence=2.5, distance=round(6.0 / STEP))
    for index in starts:
        if features[index, 6:9].mean() > 0.6:
            begin = max(0, float(times[index]) - 0.5)
            candidates.append((1, begin, min(duration, begin + 2.7), "build", 0.65))

    span = 5.0 if dynamic else 6.5
    for left in np.arange(0, duration, span):
        options = np.flatnonzero((times >= left) & (times < left + span) & active)
        if not len(options):
            continue
        strength = features[options, :3].mean(1).clip(-6, 6) / 6 + scores[options, :2].max(1)
        index = options[int(np.argmax(strength))]
        # Keep time for the motion to finish even when the local peak is near the last frame.
        sec = min(float(times[index]), duration - 1.6)
        if index and not active[index - 1] and sec >= 2.0:
            candidates.append((1, sec, min(duration, sec + 2.3), "open", 0.55))
        else:
            candidates.append((0, sec, min(duration, sec + 3.4), "sweep", 0.45))

    chosen = []
    for _, start, stop, kind, strength in sorted(candidates, key=lambda cue: (-cue[0], cue[1])):
        if stop - start >= 1.4 and all(stop <= a or start >= b for a, b, _, _ in chosen):
            chosen.append((start, stop, kind, strength))
    if concert or not chosen:
        fills = []
        cursor = 0.0
        for start, stop, _, _ in [*sorted(chosen), (duration, duration, "", 0)]:
            while start - cursor >= 1.6:
                end = min(start, cursor + (2.8 if concert else 3.6))
                frames = (times >= cursor) & (times < end)
                if frames.any() and np.median(features[frames, -1]) > -48:
                    kind = "sweep" if len(fills) % 2 == 0 else "open"
                    fills.append((cursor, end, kind, 0.55))
                cursor = end
            cursor = stop
        chosen.extend(fills)
    return sorted(chosen)
