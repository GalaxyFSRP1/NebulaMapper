import numpy as np
from scipy.signal import find_peaks

from .data import beat_to_sec, sec_to_beat
from . import showlang
from .environments import GLS_GROUPS
from .gls_layouts import LAYOUTS

BACK, RING, LEFT, RIGHT, CENTER = 0, 1, 2, 3, 4
SPIN, ZOOM, LEFT_SPEED, RIGHT_SPEED = 8, 9, 12, 13
OFF = 0
ON, FLASH, FADE = 0, 1, 2
BASE = {0: 5, 1: 1}
PHRASE = 16
BREAK = 4
RESPONSES = ("off", "balanced", "strong")
PALETTES = ("original", "swap", "red", "blue")
STYLES = ("balanced", "soft", "pulse")
GLS_STYLES = (*STYLES, "sweep", "wash", "chase")
GLS_SOURCES = ("hybrid", "audio", "notes")
DEFAULT_GLS_ENVIRONMENT = "WeaveEnvironment"
PACES = {"calm": 0.85, "balanced": 0.60, "energetic": 0.42}
DEFAULT_COLOR_HOLD = 2.8
DEFAULT_OUTRO_FADE = 0.75
MOTIONS = ("off", "gentle", "dynamic", "concert")
# These color tracks trigger literal flames rather than ordinary lights.
FLAME_GROUPS = {"PyroEnvironment": (12, 13), "MetallicaEnvironment": (27, 28, 38, 39)}


def audio_accents(logmel, fps, beat_times, end, response):
    """Find spaced bass and treble attacks in audio time, then map them to beats."""
    if response == "off" or len(logmel) < 3 or end <= 0:
        return []
    mel = logmel.astype(np.float32)
    bass, _, treble = np.array_split(mel, 3, axis=1)
    bands = np.stack([bass.mean(1), treble.mean(1)])
    lag = max(1, round(0.035 * fps))
    flux = np.maximum(bands - bands[:, np.maximum(0, np.arange(len(mel)) - lag)], 0)
    scale = np.maximum(np.percentile(flux, 90, axis=1), 1.0)
    strengths = flux / scale[:, None]
    combined = strengths.max(0)
    threshold, spacing = (1.8, 0.72) if response == "balanced" else (1.2, 0.50)
    peaks, _ = find_peaks(combined, height=threshold, prominence=0.6, distance=max(1, round(spacing * fps)))
    positions = sec_to_beat(peaks / fps, beat_times)
    return [(round(float(beat), 4), int(np.argmax(strengths[:, peak])))
            for beat, peak in zip(positions, peaks) if 0 <= beat < end]


def finish_show(events, accents, beat_times, palette):
    """Add fades in gaps in the existing lightshow and apply the selected colors."""
    result = list(events)
    if accents:
        groups = ((BACK, RING), (CENTER, LEFT, RIGHT))
        times = {}
        for group in (BACK, RING, LEFT, RIGHT, CENTER):
            beats = np.array(sorted(b for b, t, _ in result if t == group))
            times[group] = beat_to_sec(beats, beat_times)
        seconds = beat_to_sec(np.array([beat for beat, _ in accents]), beat_times)
        for (beat, band), sec in zip(accents, seconds):
            for group in groups[band]:
                existing = times[group]
                i = np.searchsorted(existing, sec - 0.13)
                if i == len(existing) or existing[i] > sec + 0.13:
                    result.append((beat, group, light(band, FADE)))
                    break
        result.sort(key=lambda e: (e[0], e[1]))
    if palette == "original":
        return result
    colors = {
        "swap": (5, 6, 7, 8, 1, 2, 3, 4),
        "red": (5, 6, 7, 8, 5, 6, 7, 8),
        "blue": (1, 2, 3, 4, 1, 2, 3, 4),
    }[palette]
    return [(b, t, colors[v - 1] if BACK <= t <= CENTER and 1 <= v <= 8 else v) for b, t, v in result]


def style_show(events, beat_times, style):
    if style == "balanced":
        return events
    seconds = beat_to_sec(np.asarray([b for b, _, _ in events]), beat_times)
    result, last = [], {}
    for (beat, group, value), sec in zip(events, seconds):
        if group > CENTER:
            if style == "pulse":
                result.append((beat, group, value))
            continue
        action, color = showlang.basic_action(value)
        if action not in (showlang.OFF, showlang.NONE):
            gap = 0.42 if style == "soft" else 0.20
            if sec - last.get(group, float("-inf")) < gap:
                continue
            last[group] = sec
            if style == "soft":
                value = showlang.basic_value(showlang.FADE, color)
            elif group in (BACK, RING, CENTER):
                value = showlang.basic_value(showlang.FADE, color)
        result.append((beat, group, value))
    return result


def smooth_basic_show(events, beat_times, pacing):
    gap = PACES[pacing]
    color_tracks = {group: [] for group in range(CENTER + 1)}
    motion, last_motion = [], {}
    for event in sorted(events):
        beat, group, value = event
        if group in color_tracks:
            color_tracks[group].append((beat, value))
        else:
            sec = beat_to_sec(np.array([beat]), beat_times)[0]
            if sec - last_motion.get(group, float("-inf")) >= 2 * gap:
                motion.append(event)
                last_motion[group] = sec

    result = motion
    for group, track in color_tracks.items():
        seconds = beat_to_sec(np.array([b for b, _ in track]), beat_times)
        last = float("-inf")
        for i, ((beat, value), sec) in enumerate(zip(track, seconds)):
            action, color = showlang.basic_action(value)
            if action == showlang.OFF:
                if i == len(track) - 1:
                    result.append((beat, group, value))
            elif action != showlang.NONE and sec - last >= gap:
                result.append((beat, group, showlang.basic_value(showlang.FADE, color)))
                last = sec
    return sorted(result)


def whole_group_filter(reverse=False):
    return {"f": 1, "p": 1, "t": 0, "r": int(reverse), "c": 1, "n": 0, "s": 0, "l": 0.0, "d": 0}


def group_color_boxes(events, beat_times, style, environment, intensity=1.0, pacing="calm", song_end=None,
                      layout_aware=True, contrast=None, palette="original", color_hold=DEFAULT_COLOR_HOLD,
                      outro_fade=DEFAULT_OUTRO_FADE, fixture_sweep=None, section_cues=(), sync="bloom"):
    """Use shared accent times, gentle attacks, and a dim level between accents."""
    if not intensity:
        return []
    layout = LAYOUTS.get(environment) if layout_aware else None
    if layout is not None:
        groups = layout.colors
    elif environment == DEFAULT_GLS_ENVIRONMENT:
        groups = ((0, 1, 2, 3), (12, 13, 14, 15), (4, 6, 8), (5, 7, 9), (10, 11))
    else:
        light_ids = [group for group in GLS_GROUPS[environment] if group not in FLAME_GROUPS.get(environment, ())]
        groups = [part.tolist() for part in np.array_split(light_ids, 5)]

    peak, floor, spread_seconds = {
        "balanced": (0.75, 0.22, 0.06),
        "soft": (0.50, 0.20, 0.08),
        "pulse": (0.90, 0.20, 0.03),
        "sweep": (0.75, 0.22, 0.17),
        "wash": (0.68, 0.38, 0.09),
        "chase": (0.82, 0.24, 0.16),
    }[style]
    if contrast is None:
        contrast = 0.4 if environment == "Dragons2Environment" else 1.0
    floor = peak + (floor - peak) * contrast
    peak, floor = round(peak * intensity, 3), round(floor * intensity, 3)
    base_colors = {"original": (0, 1), "swap": (1, 0), "red": (0, 0), "blue": (1, 1)}[palette]
    gap = PACES[pacing]
    sweep_seconds = min(spread_seconds if fixture_sweep is None else fixture_sweep, gap / 5)
    hits = sorted((b, t, v) for b, t, v in events if b >= 0 and 0 <= t < len(groups) and 1 <= v <= 12)
    section_hits = {}
    for start, stop, cue, _ in section_cues:
        if cue == "build" and stop - start >= 2 * gap:
            section_hits[start + (stop - start) * 0.35] = (BACK, LEFT, RIGHT)
        elif cue == "drop":
            section_hits[start] = tuple(range(len(groups)))
        elif cue == "open":
            section_hits[start] = (RING, CENTER)
    section_beats = {}
    if section_hits:
        reserved = np.array(sorted(section_hits))
        hit_seconds = beat_to_sec(np.array([b for b, _, _ in hits]), beat_times)
        indices = np.searchsorted(reserved, hit_seconds)
        left = reserved[np.maximum(indices - 1, 0)]
        right = reserved[np.minimum(indices, len(reserved) - 1)]
        keep = np.minimum(abs(hit_seconds - left), abs(hit_seconds - right)) >= gap
        hits = [hit for hit, keep_hit in zip(hits, keep) if keep_hit]
        for sec, beat in zip(reserved, sec_to_beat(reserved, beat_times)):
            beat = float(beat)
            tracks = section_hits[sec]
            section_beats[beat] = len(tracks) == len(groups)
            hits.extend((beat, track, light(base_colors[track % 2], FADE)) for track in tracks)
        hits.sort()
    seconds = beat_to_sec(np.array([b for b, _, _ in hits]), beat_times)
    ending = None
    if song_end is not None:
        end_sec = beat_to_sec(np.array([song_end]), beat_times)[0]
        fade_seconds = min(outro_fade, max(0, end_sec) * 0.4)
        fade_start = end_sec - fade_seconds
        ending = (float(sec_to_beat(np.array([fade_start]), beat_times)[0]), song_end)
        cutoff = int(np.searchsorted(seconds, fade_start - gap, side="right"))
        hits, seconds = hits[:cutoff], seconds[:cutoff]
    colors = {showlang.A: 0, showlang.B: 1, showlang.WHITE: 2}
    last_color = {}
    started = set()
    result = []
    last_chase_track = None
    i = 0
    while i < len(hits):
        beat, _, _ = hits[i]
        sec = seconds[i]
        active = {}
        j = int(np.searchsorted(seconds, sec + 0.16, side="right"))
        for _, track, value in hits[i:j]:
            active.setdefault(track, value)
        lead = min(0.15, gap * 0.25, max(0, sec - beat_times[0])) if sync == "attack" else 0.0
        event_beat = float(sec_to_beat(np.array([sec - lead]), beat_times)[0]) if lead else beat
        attack = lead if sync == "attack" else gap * 0.48
        release = lead + gap * 0.55 if sync == "attack" else gap * 0.79
        offsets = sec_to_beat(sec - lead + np.array([sweep_seconds, attack, release]), beat_times) - event_beat
        spread, rise, settle = (round(float(x), 5) for x in offsets)
        if style == "chase" and len(active) > 1 and beat not in section_beats:
            tracks = sorted(active)
            different = [track for track in tracks if track != last_chase_track]
            track = different[round(beat) % len(different)]
            active = {track: active[track]}
        if style == "chase":
            last_chase_track = next(iter(active))
        for track, value in active.items():
            _, color = showlang.basic_action(value)
            color = colors[color]
            old_color, changed = last_color.get(track, (color, sec))
            if color != old_color and sec - changed < color_hold:
                color = old_color
            last_color[track] = (color, sec if color != old_color else changed)
            for group in groups[track]:
                if track not in started and event_beat > 0:
                    result.append(_reference_light(group, color, floor))
                accent_level = min(intensity, peak * 1.22) if section_beats.get(beat) else peak
                frames = [
                    {"b": offset, "i": transition, "c": color, "s": level, "f": 0, "sb": 0, "sf": 0}
                    for offset, transition, level in (
                        (0, 0 if track not in started else 2, floor),
                        (rise, 1, accent_level), (settle, 1, floor),
                    )
                ]
                if sync == "attack" and not lead:
                    frames.pop(0)
                    frames[0]["i"] = 0
                result.append({"b": round(event_beat, 5), "g": group, "e": [{
                    "f": whole_group_filter((group + round(beat)) % 2),
                    "w": spread, "d": 1, "r": 0.0, "t": 1, "b": 0, "i": 0, "e": frames,
                }]})
            started.add(track)
        i = int(np.searchsorted(seconds, sec + gap, side="left"))
    if result:
        after_pulse = sec + gap
        if song_end is None:
            fade_start, end_sec = after_pulse, after_pulse + outro_fade
        start, stop = sec_to_beat(np.array([fade_start, end_sec]), beat_times)
        for track in sorted(started):
            color, _ = last_color[track]
            for group in groups[track]:
                result.append({"b": round(float(start), 5), "g": group, "e": [{
                    "f": whole_group_filter(), "w": 0.0, "d": 1, "r": 0.0, "t": 1, "b": 0, "i": 0,
                    "e": [{"b": 0, "i": 2, "c": color, "s": floor, "f": 0, "sb": 0, "sf": 0},
                          {"b": round(float(stop - start), 5), "i": 1, "c": color, "s": 0.0, "f": 0, "sb": 0, "sf": 0}],
                }]})
    for track, bank in enumerate(groups):
        if track not in started:
            for group in bank:
                result.append(_reference_light(group, base_colors[track % 2], floor, ending))
    if layout is not None:
        for i, group in enumerate(layout.anchors):
            result.append(_reference_light(group, base_colors[i % 2], round(0.18 * intensity, 3), ending))
    return sorted(result, key=lambda e: (e["b"], e["g"]))


def _reference_light(group, color, brightness, ending=None):
    frames = [{"b": 0, "i": 0, "c": color, "s": brightness, "f": 0, "sb": 0, "sf": 0}]
    if ending is not None and ending[1] > 0:
        fade_start, song_end = ending
        frames.extend([{"b": round(fade_start, 5), "i": 2, "c": color, "s": brightness, "f": 0, "sb": 0, "sf": 0},
                       {"b": round(song_end, 5), "i": 1, "c": color, "s": 0.0, "f": 0, "sb": 0, "sf": 0}])
    return {"b": 0.0, "g": group, "e": [{
        "f": whole_group_filter(), "w": 0.0, "d": 1, "r": 0.0, "t": 1, "b": 0, "i": 0, "e": frames,
    }]}


def light(color, kind):
    return BASE[color] + kind


def phrase_levels(n_beats, beat_times, logmel, fps):
    frames = np.clip(np.round(np.asarray(beat_times[:n_beats + 1]) * fps).astype(int), 0, len(logmel) - 1)
    loud = logmel.astype(np.float32).mean(1)
    per_beat = np.array([loud[a:max(b, a + 1)].mean() for a, b in zip(frames[:-1], frames[1:])])
    n_phrases = int(np.ceil(n_beats / PHRASE))
    per_phrase = np.array([per_beat[i * PHRASE:(i + 1) * PHRASE].mean() for i in range(n_phrases)])
    lo, hi = np.percentile(per_phrase, [35, 70])
    return np.where(per_phrase >= hi, 2, np.where(per_phrase <= lo, 0, 1))


def lightshow(notes, beat_times, logmel, fps, seed=0):
    rng = np.random.default_rng(seed)
    notes = notes[np.argsort(notes["beat"], kind="stable")]
    if not len(notes):
        return []
    beats = notes["beat"].astype(np.float64)
    end = float(beats[-1])
    levels = phrase_levels(min(int(np.ceil(end)) + 1, len(beat_times) - 1), beat_times, logmel, fps)
    level = lambda b: int(levels[min(int(b // PHRASE), len(levels) - 1)])
    ev = []

    changed = np.r_[True, levels[1:] != levels[:-1]]
    leads = (int(rng.integers(2)) + np.cumsum(changed)) % 2

    for p, lv in enumerate(levels):
        s = p * PHRASE
        if s > end:
            break
        if changed[p]:
            ev.append((s, ZOOM, 0))
            if lv >= 1:
                ev += [(s, g, light(int(leads[p]), FLASH)) for g in (BACK, RING, CENTER)]
        for k in range(0, PHRASE, 4 if lv else PHRASE):
            speed = (1, 3, 6)[lv] + int(rng.integers(3))
            ev += [(s + k, LEFT_SPEED, speed), (s + k, RIGHT_SPEED, max(speed + int(rng.integers(-1, 2)), 0))]
        step = {0: 4, 1: 2, 2: 1}[lv]
        ev += [(s + k, SPIN, 0) for k in range(0, PHRASE, step) if s + k <= end]

    moments, colors = np.unique(np.round(beats, 4), return_inverse=True)
    sides = [set(notes["color"][colors == i].tolist()) for i in range(len(moments))]
    for i, (b, side) in enumerate(zip(moments, sides)):
        lv = level(b)
        lead = int(leads[min(int(b // PHRASE), len(levels) - 1)])
        last = i + 1 == len(moments)
        gap_next = 1.0 if last else moments[i + 1] - b
        whole = abs(b - round(b)) < 1e-3
        half = abs(2 * b - round(2 * b)) < 1e-3
        bar = whole and round(b) % 4 == 0
        kind = ON if (lv == 2 and gap_next <= 0.5) else FADE
        for c in (0, 1):
            group = LEFT if c == 0 else RIGHT
            if c in side:
                ev.append((b, group, light(c, kind)))
            elif kind == ON:
                ev.append((b, group, OFF))
        if half and (lv >= 1 or whole):
            c = lead if whole else 1 - lead
            ev.append((b, CENTER, light(c, FLASH if bar and lv == 2 else kind)))
        if whole or (half and lv == 2):
            ev.append((b, RING, light(lead if whole else 1 - lead, FADE)))
        if whole and lv >= 1:
            ev.append((b, BACK, light(lead, FLASH if bar and lv == 2 else FADE)))
        elif half and lv == 2:
            ev.append((b, BACK, OFF))
        if gap_next >= BREAK:
            ev += [(b + 1, g, OFF) for g in (LEFT, RIGHT, CENTER, BACK)]
            ev += [(float(k), RING, light(lead, FADE)) for k in np.arange(np.ceil(b) + 2, b + gap_next - 0.5, 2)]

    ev += [(end + 1, g, OFF) for g in (BACK, RING, LEFT, RIGHT, CENTER)]
    ev.sort(key=lambda e: (e[0], e[1]))
    return [(round(float(b), 4), int(t), int(v)) for b, t, v in ev]
