from collections import Counter

import numpy as np

from .data import sec_to_beat
from .environments import GLS_GROUPS, GLS_MOTION_GROUPS
from .gls_layouts import LAYOUTS
from .lights import FLAME_GROUPS, whole_group_filter


def _motion_box(axis, group, duration, amount, rotation, pattern, turn_at=None):
    if turn_at is not None:
        frames = [{"b": b, "p": 0, "e": ease, "r": 0.0, "o": direction, "l": loops}
                  for b, ease, direction, loops in ((0.0, -1, 0, 0), (turn_at, 6, 1 if amount > 0 else 2, 1))]
    else:
        shapes = {
            "build": ((0.0, 0.0), (0.48, 0.25), (0.82, 1.0), (1.0, 0.0)),
            "drop": ((0.0, 0.0), (0.24, 1.0), (0.60, -0.16), (1.0, 0.0)),
            "open": ((0.0, 0.0), (0.46, 1.0), (0.72, 0.8), (1.0, 0.0)),
            "sweep": ((0.0, 0.0), (0.32, 0.65), (0.67, -1.0), (1.0, 0.0)),
        }
        frames = []
        for fraction, value in shapes[pattern]:
            frame = {"b": round(duration * fraction, 5), "p": 0, "e": 6 if fraction else -1}
            if rotation:
                frame.update(r=round(value * amount, 3) % 360, o=0, l=0)
            else:
                frame["t"] = round(value * amount, 3)
            frames.append(frame)
    return {"f": whole_group_filter(group % 2), "w": 0.0, "d": 1, "s": 0.0,
            "t": 1, "b": 0, "i": 0, "a": axis, "r": 0, "l": frames}


def environment_motion(environment, beat_times, cues, seed, mode, spins=True, layout_aware=True,
                       strength_multiplier=1.0, spin_cooldown=None):
    result = {"rotation": [], "translation": [], "fx": [], "color": []}
    if mode == "off" or not strength_multiplier:
        return result

    concert = mode == "concert"
    dynamic = mode in ("dynamic", "concert")
    rng = np.random.default_rng(seed)
    lanes = GLS_MOTION_GROUPS[environment]
    lane_by_group = {lane[0]: lane for lane in lanes}
    layout = LAYOUTS.get(environment) if layout_aware else None
    order = rng.permutation(len(lanes))
    previous = {}
    bank_uses = Counter()
    initialized = set()
    last_effect = float("-inf")
    last_spin = float("-inf")
    last_spinner = None
    spin_direction = int(rng.choice((-1, 1)))
    previous_pattern = None
    for section, (start, stop, cue, strength) in enumerate(cues):
        b, end = sec_to_beat(np.array([start, stop]), beat_times)
        b, duration = float(b), round(float(end - b), 5)
        pattern = cue
        if cue == "sweep" and previous_pattern == "sweep":
            pattern = "open"
        previous_pattern = pattern
        channels = 2 if dynamic else 3
        if layout is None:
            selected = [lanes[i] for pos, i in enumerate(order) if pos % channels == section % channels]
            secondary = ([lanes[i] for pos, i in enumerate(order) if pos % channels != section % channels]
                         if concert else [])
        else:
            banks = layout.banks[pattern]
            bank = bank_uses[pattern] % len(banks)
            selected = [lane_by_group[i] for i in banks[bank]]
            secondary = [lane_by_group[i] for i in banks[(bank + 1) % len(banks)]] if concert else []
            bank_uses[pattern] += 1
        follow = {lane[0] for lane in secondary} - {lane[0] for lane in selected}
        selected.extend(lane for lane in secondary if lane[0] in follow)
        spin_groups = ()
        interval = spin_cooldown if spin_cooldown is not None else (7.0 if dynamic else 10.0)
        if spins and cue == "drop" and (dynamic or strength >= 0.70) and start - last_spin >= interval:
            # Guide layouts can nominate assembly pivots. Generic mode uses color fixtures.
            eligible = layout.turns if layout is not None else [
                (lane[0],) for lane in lanes if lane[1] and lane[0] in GLS_GROUPS[environment]
                and lane[0] not in FLAME_GROUPS.get(environment, ())]
            if eligible:
                pool = [bank for bank in eligible if bank != last_spinner] or eligible
                if layout is not None:
                    selected_ids = {lane[0] for lane in selected}
                    pool = [bank for bank in pool if set(bank) <= selected_ids] or pool
                spin_groups = last_spinner = pool[int(rng.integers(len(pool)))]
                last_spin = start
                spin_direction *= -1
                for i in spin_groups:
                    if lane_by_group[i] not in selected:
                        selected.append(lane_by_group[i])
        amount_factor = float(rng.uniform(0.82, 1) * (0.75 + 0.25 * strength))
        mirror = -1 if bank_uses[pattern] % 2 == 0 else 1
        for group, rotation, translation in selected:
            delay = 0.0
            if group in follow and group not in spin_groups:
                delayed = start + min(0.32, (stop - start) * 0.17)
                delay = float(sec_to_beat(np.array([delayed]), beat_times)[0]) - b
            for kind, mask in (("rotation", rotation), ("translation", translation)):
                axes = [axis for axis in range(3) if mask & (1 << axis)]
                if not axes:
                    continue
                fixture = layout.fixtures[group] if layout is not None else None
                direction = 1
                if fixture is None:
                    old_axis, old_sign = previous.get((group, kind), (-1, 0))
                    available_axes = [axis for axis in axes if axis != old_axis] or axes
                    axis = int(rng.choice(available_axes))
                    sign = -old_sign if old_sign else int(rng.choice((-1, 1)))
                else:
                    geometry = getattr(fixture, kind)
                    if geometry is None:
                        continue
                    axis, direction = geometry
                    sign = direction * mirror
                turn_at = None
                if kind == "rotation" and group in spin_groups:
                    sign = spin_direction * direction
                    end_turn = min(stop, start + (2.0 if dynamic else 2.8))
                    turn_at = round(float(sec_to_beat(np.array([end_turn]), beat_times)[0]) - b, 5)
                previous[group, kind] = axis, sign
                scale = (58.0 if dynamic else 34.0) if kind == "rotation" else (1.35 if dynamic else 0.75)
                if fixture is not None and kind == "translation":
                    scale *= fixture.travel
                amount = amount_factor * scale * strength_multiplier * (0.78 if delay else 1)
                if kind == "rotation":
                    amount = min(amount, 165.0)
                amount = round(amount * sign, 3)
                shape = "open" if delay and pattern == "sweep" else pattern
                box = _motion_box(axis, group, duration - delay, amount, kind == "rotation", shape, turn_at)
                channel = (kind, group, axis)
                if layout is not None and channel not in initialized and b > 0:
                    result[kind].append({"b": 0.0, "g": group, "e": [{**box, "l": box["l"][:1]}]})
                if kind == "rotation" and fixture is not None and fixture.rotation_wave and turn_at is None:
                    # The asymmetric ring poses are visible even when every segment has the same color.
                    box["s"] = round(fixture.rotation_wave * sign * strength_multiplier, 3)
                initialized.add(channel)
                result[kind].append({"b": round(b + delay, 5) if delay else b, "g": group, "e": [box]})

        # Special controls have environment-specific meanings, so keep these sparse and explicit.
        if dynamic and (cue == "drop" or (cue == "build" and layout and layout.splits)) and start - last_effect >= 12:
            if environment == "LatticeEnvironment":
                split_groups = layout.splits if layout else (1, 8, 15, 22)
                cube_controls = {0: 1, 7: 8, 14: 15, 21: 22, 2: 1, 9: 8, 16: 15, 23: 22}
                matching = [cube_controls[lane[0]] for lane in selected if lane[0] in cube_controls]
                group = matching[0] if matching else split_groups[section % len(split_groups)]
                result["fx"].append({"b": b, "g": group, "e": [{
                    "f": whole_group_filter(), "w": 0.0, "d": 1, "s": 0.0, "t": 1, "b": 0, "i": 0,
                    "l": [{"b": offset, "p": 0, "i": ease, "v": value}
                          for offset, ease, value in ((0.0, -1, 0.0),
                                                       (round(duration * (0.8 if cue == "build" else 0.4), 5), 6, 24.0),
                                                       (duration, 6, 0.0))],
                }]})
                last_effect = start
            elif environment == "PyroEnvironment" or (environment == "MetallicaEnvironment" and layout):
                length = float(sec_to_beat(np.array([start + 0.23]), beat_times)[0]) - b
                group = FLAME_GROUPS[environment][section % 2]  # The first two Metallica tracks are burst-only.
                result["color"].append({"b": b, "g": group, "e": [{
                    "f": whole_group_filter(), "w": 0.0, "d": 1, "r": 0.0, "t": 1, "b": 0, "i": 0,
                    "e": [{"b": offset, "i": 0, "c": 0, "s": value, "f": 0, "sb": 0, "sf": 0}
                          for offset, value in ((0.0, 1.0), (round(length, 5), 0.0))],
                }]})
                last_effect = start
    for kind, groups in result.items():
        merged = {}
        for group in groups:
            merged.setdefault((group["b"], group["g"]), []).extend(group["e"])
        result[kind] = [{"b": beat, "g": group, "e": merged[beat, group]} for beat, group in sorted(merged)]
    return result
