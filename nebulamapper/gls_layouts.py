"""Fixture choreography informed by The Guide to the Group Lighting System.

Layout notes: https://docs.google.com/document/d/1NQzXNsQ0VhnCoUBhEb_Qx0gONsqaD8drOMWIXJk79vE/edit?tab=t.ujm2vv1dtf9i
Group identifiers: https://github.com/KivalEvan/BeatSaber-JSMap/blob/d676ad6a292385c86b069693e809132f60c72cce/src/extensions/renamer/group.ts
"""

from dataclasses import dataclass, field


@dataclass(frozen=True)
class Fixture:
    rotation: tuple[int, int] | None = None  # Axis and direction relative to the corresponding bank.
    translation: tuple[int, int] | None = None
    travel: float = 1.0
    rotation_wave: float = 0.0


@dataclass(frozen=True)
class Layout:
    colors: tuple[tuple[int, ...], ...]  # Back, ring, left, right, center.
    anchors: tuple[int, ...]
    banks: dict[str, tuple[tuple[int, ...], ...]]
    fixtures: dict[int, Fixture] = field(default_factory=dict)
    turns: tuple[tuple[int, ...], ...] = ()
    splits: tuple[int, ...] = ()


LAYOUTS = {
    "WeaveEnvironment": Layout(
        # Side-square groups 8–11 point across the chart at rest. Leave them dark
        # and use the distant, inner, and outer rows instead.
        colors=((2, 3), (0, 1), (4, 6), (5, 7), (14, 15)),
        anchors=(12, 13),
        banks={"build": ((0, 1, 2, 3), (4, 5, 6, 7)), "drop": ((14, 15), (2, 3)),
               "sweep": ((0, 1), (6, 7)), "open": ((4, 5), (14, 15))},
        fixtures={i: Fixture(rotation=(1, 1 if i % 2 == 0 else -1)) for i in (*range(8), 14, 15)},
    ),
    "TheSecondEnvironment": Layout(
        colors=((10, 11, 12, 13), (0, 1), (6, 8), (7, 9), (4, 5)),
        anchors=(2, 3),
        banks={"build": ((6, 7, 8, 9), (10, 11, 12, 13)), "drop": ((0,), (1,)),
               "sweep": ((4, 5), (10, 11, 12, 13)), "open": ((6, 7, 8, 9), (4, 5))},
        fixtures={0: Fixture(rotation=(0, 1)), 1: Fixture(rotation=(0, 1)),
                  4: Fixture(rotation=(1, 1)), 5: Fixture(rotation=(1, -1)),
                  **{i: Fixture(rotation=(0, -1 if i in (8, 9, 12, 13) else 1)) for i in range(6, 14)}},
        turns=((0,), (1,)),
    ),
    "PrismEnvironment": Layout(
        # Local brick colors are the light beams. Their globally controlled lasers
        # get their own accent bank. Choose local and global moves on separate cues.
        colors=((12, 13, 24, 25), (6, 7), (9, 14, 16), (11, 15, 17), (18, 19)),
        anchors=(0, 3, 5),
        banks={"build": ((6, 7), (16, 17)), "drop": ((20, 21),),
               "sweep": ((18, 19), (14, 15)), "open": ((12, 13), (24, 25))},
        fixtures={**{i: Fixture((2, 1), (2, 1), 3.0) for i in (6, 7)},
                  **{i: Fixture((2, 1)) for i in (20, 21)},
                  **{i: Fixture((1, 1 if i % 2 == 0 else -1), (2, 1), 3.0)
                     for i in (12, 13, 14, 15, 16, 17, 18, 19)},
                  24: Fixture(translation=(1, 1), travel=2.5), 25: Fixture(translation=(1, 1), travel=2.5)},
        turns=((20, 21),),
    ),
    "LatticeEnvironment": Layout(
        colors=((1, 8, 15, 22), (4, 11, 18, 25), (3, 5, 6, 17, 19, 20), (10, 12, 13, 24, 26, 27), (28,)),
        anchors=(29, 30),
        banks={"build": ((0, 21), (7, 14)), "drop": ((2, 23), (9, 16)),
               "sweep": ((1, 22), (8, 15)), "open": ((0, 7), (14, 21))},
        fixtures={**{i: Fixture(translation=(2, 1), travel=5.0) for i in (0, 7, 14, 21)},
                  **{i: Fixture((0, 1 if i in (2, 16) else -1)) for i in (2, 9, 16, 23)},
                  **{i: Fixture(rotation=(0, 1 if i in (1, 15) else -1)) for i in (1, 8, 15, 22)}},
        turns=((2, 23), (9, 16)),
        splits=(1, 22, 8, 15),
    ),
    "Dragons2Environment": Layout(
        colors=((4,), (1, 3), (9, 10), (11, 12), (7, 8)),
        anchors=(5, 6),
        banks={"build": ((0, 2), (3,)), "drop": ((3,), (0,)),
               "sweep": ((0, 9, 12), (3, 10, 11)), "open": ((0,), (3,))},
        fixtures={0: Fixture((2, 1), (2, 1), travel=24.0, rotation_wave=35.0),
                  3: Fixture((2, 1), (2, 1), travel=18.0, rotation_wave=24.0),
                  2: Fixture(translation=(1, -1), travel=6.0),
                  **{i: Fixture(rotation=(1, -1 if i in (9, 12) else 1)) for i in (9, 10, 11, 12)}},
        turns=((0,), (3,)),
    ),
    "QueenEnvironment": Layout(
        colors=((12,), (10,), (0,), (5,), (14, 17)),
        anchors=(15, 16),
        banks={"build": ((10,), (11,)), "drop": ((1, 6), (2, 7), (3, 8), (4, 9)),
               "sweep": ((10,), (11,)), "open": ((17,), (10,))},
        fixtures={10: Fixture((2, 1), (2, 1), 3.5), 11: Fixture((2, 1), (2, 1), 3.5),
                  17: Fixture(translation=(1, 1), travel=2.5),
                  **{i: Fixture(rotation=(2, 1 if i < 5 else -1)) for i in (1, 2, 3, 4, 6, 7, 8, 9)}},
        turns=((1, 6), (2, 7), (3, 8), (4, 9)),
    ),
    "MetallicaEnvironment": Layout(
        colors=((7, 8, 16, 17, 18, 19, 32), (3, 4, 5, 11, 33), (9, 12, 14, 22, 34),
                (10, 13, 15, 23, 35), (20,)),
        anchors=(0, 6),
        banks={"build": ((1, 2), (22, 23)), "drop": ((7, 8), (3, 4)),
               "sweep": ((9, 10), (12, 13)), "open": ((36, 37), (31,))},
        fixtures={**{i: Fixture(translation=(2, 1), travel=4.0) for i in (1, 2, 22, 23, 36, 37, 31)},
                  **{i: Fixture(rotation=(1, 1 if i in (7, 9, 3) else -1)) for i in (3, 4, 7, 8, 9, 10)},
                  12: Fixture(translation=(1, 1), travel=3.0), 13: Fixture(translation=(1, 1), travel=3.0)},
    ),
}
