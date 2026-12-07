"""Beat-aligned obstacle patterns for maps with exact wall geometry."""

import numpy as np

from .beatmap import WALL_DTYPE


STYLES = ("auto", "model", "sidestep", "layered")


def arrange(notes, bombs, arcs, tempo, offset, start_sec, end_beat, style, rate, seed):
    """Place one side at a time and leave clearance around occupied cells."""
    rng = np.random.default_rng(seed)
    side = int(rng.integers(2))
    spacing = max(2.0, 60 / (rate or 12))
    first = float(tempo.to_beats(start_sec)) - offset
    starts = offset + np.arange(2 * np.ceil(first / 2), end_beat - offset, 2)
    note_seconds = tempo.to_seconds(notes["beat"])
    bomb_seconds = tempo.to_seconds(bombs["beat"])
    arc_start, arc_end = tempo.to_seconds(arcs["beat"]), tempo.to_seconds(arcs["tail_beat"])
    song_end = float(tempo.to_seconds(end_beat))
    next_time = start_sec
    result = []
    for beat, start in zip(starts, tempo.to_seconds(starts)):
        if start < next_time:
            continue
        if style == "layered":
            width, layer, height, duration = ((1, 1, 2, 0.45), (2, 0, 2, 0.65), (1, 0, 4, 0.55))[len(result) % 3]
        else:
            width, layer, height, duration = (2, 0, 5, 0.55)
        stop = start + duration
        left, right = start - 0.18, stop + 0.18
        if stop > song_end or np.any((arc_start < right) & (arc_end > left)):
            continue
        nearby = [
            objects[(seconds >= left) & (seconds <= right)]
            for objects, seconds in ((notes, note_seconds), (bombs, bomb_seconds))
        ]
        for bank in (side, 1 - side):
            line = 4 - width if bank else 0
            if any(np.any((items["line"] >= line) & (items["line"] < line + width)
                          & (items["layer"] >= layer) & (items["layer"] < layer + height))
                   for items in nearby):
                continue
            result.append((beat, start, float(tempo.to_beats(stop)) - beat, line, layer, width, height))
            side = 1 - bank
            next_time = start + spacing
            break
    return np.array(result, dtype=WALL_DTYPE)
