"""Color-capable GLS groups from BeatSaber-JSMap.

Source: https://github.com/KivalEvan/BeatSaber-JSMap/blob/d676ad6a292385c86b069693e809132f60c72cce/src/beatmap/misc/environment.ts

MIT License

Copyright (c) 2021 Kival Evan

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.
"""

GLS_GROUPS = {
    "WeaveEnvironment": (
        0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15,
    ),
    "PyroEnvironment": (
        0, 1, 8, 9, 2, 3, 4, 5, 6, 7, 10, 11, 12, 13,
    ),
    "EDMEnvironment": (
        1, 0, 2, 3, 6, 7, 10, 8, 9, 11, 4, 5,
    ),
    "TheSecondEnvironment": (
        6, 7, 8, 9, 10, 11, 12, 13, 0, 1, 2, 3, 4, 5,
    ),
    "LizzoEnvironment": (
        0, 10, 15, 16, 1, 2, 3, 4, 5, 19, 8, 9, 11, 12, 17, 18, 13, 14,
    ),
    "TheWeekndEnvironment": (
        10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 8, 9, 7, 4, 5, 6, 0, 1, 29, 30, 31, 32, 33,
        34, 35, 36, 22, 23, 37, 38,
    ),
    "RockMixtapeEnvironment": (
        2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 22, 23, 14, 16, 15, 28, 30, 17, 24, 26, 18,
        19, 0, 1, 31, 32, 33, 34,
    ),
    "Dragons2Environment": (
        1, 3, 9, 12, 10, 11, 4, 5, 6, 7, 8,
    ),
    "Panic2Environment": (
        0, 1, 4, 6, 7, 9, 10, 11, 12, 13, 14, 15, 16, 17, 21, 23, 20, 22,
    ),
    "QueenEnvironment": (
        10, 17, 12, 14, 15, 16, 0, 5,
    ),
    "LinkinPark2Environment": (
        4, 10, 5, 1, 3, 6, 7, 8, 9, 11, 13, 14, 15, 16,
    ),
    "TheRollingStonesEnvironment": (
        0, 1, 37, 12, 13, 28, 2, 3, 4, 5, 6, 7, 8, 9, 22, 23, 14, 15, 16, 17, 24, 18, 19,
        20, 21, 25, 10, 11, 35, 36, 44, 45, 40, 41, 30,
    ),
    "LatticeEnvironment": (
        3, 4, 5, 6, 1, 10, 11, 12, 13, 8, 17, 18, 19, 20, 15, 24, 25, 26, 27, 22, 28, 29,
        30,
    ),
    "DaftPunkEnvironment": (
        10, 2, 3, 11, 4, 5, 12, 6, 7, 13, 8, 9, 0, 1, 25, 18, 26, 23, 19, 24, 20, 21, 22,
        27, 14, 28, 29, 30, 31, 15, 32, 33, 34, 35, 16, 36, 37, 38, 39, 17, 40, 41, 42, 43,
    ),
    "HipHopEnvironment": (
        0, 1, 19, 40, 36, 37, 2, 5, 7, 9, 11, 38, 13, 39, 20, 23, 26, 29, 22, 25, 28, 31,
        17, 18, 34, 35, 33, 32,
    ),
    "ColliderEnvironment": (
        0, 2, 3, 4, 5, 7, 11, 13, 15, 17, 8, 12, 14, 16, 18, 6, 21, 22, 19, 20, 23,
    ),
    "BritneyEnvironment": (
        18, 19, 5, 7, 9, 15, 14, 11, 16, 17, 12, 10, 21,
    ),
    "Monstercat2Environment": (
        6, 8, 16, 17, 1, 3, 0, 11, 12, 13, 14, 15, 10, 19, 20, 21, 27, 24, 30,
    ),
    "MetallicaEnvironment": (
        22, 9, 12, 14, 34, 23, 10, 13, 15, 35, 3, 5, 4, 11, 33, 7, 8, 6, 24, 25, 0, 27, 38,
        28, 39, 16, 17, 18, 19, 20, 32, 29, 30,
    ),
    "GridEnvironment": (
        0, 32, 33, 1, 2, 8, 5, 6, 7, 3, 4, 9, 12, 13, 14, 15, 10, 11, 28, 29, 34, 44,
    ),
    "ColdplayEnvironment": (
        1, 2, 7, 8, 13, 14, 45, 46, 17, 0, 15, 16, 38, 41, 42, 49, 50,
    ),
    "ProdigyEnvironment": (
        0, 2, 4, 6, 7, 15, 17, 24, 25, 19, 20, 13, 14, 11, 12, 26, 27, 28,
    ),
    "HipHopMixtape2Environment": (
        2, 3, 4, 5, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 19, 20, 23, 24, 25, 28, 30, 32,
    ),
    "Halloween2026Environment": (
        2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 14, 15, 16, 17, 18, 19, 20, 21, 22, 23, 24, 25, 27,
        28, 29, 30, 34, 36, 37, 38, 41, 42,
    ),
    "PrismEnvironment": (
        0, 3, 5, 6, 7, 9, 11, 12, 13, 14, 15, 16, 17, 18, 19, 24, 25,
    ),
}

GLS_SCENES = {
    "Weave": "WeaveEnvironment",
    "Pyro": "PyroEnvironment",
    "EDM": "EDMEnvironment",
    "The Second": "TheSecondEnvironment",
    "Lizzo": "LizzoEnvironment",
    "The Weeknd": "TheWeekndEnvironment",
    "Rock Mixtape": "RockMixtapeEnvironment",
    "Dragons 2.0": "Dragons2Environment",
    "Panic 2.0": "Panic2Environment",
    "Queen": "QueenEnvironment",
    "Linkin Park 2.0": "LinkinPark2Environment",
    "The Rolling Stones": "TheRollingStonesEnvironment",
    "Lattice": "LatticeEnvironment",
    "Daft Punk": "DaftPunkEnvironment",
    "Hip Hop Mixtape": "HipHopEnvironment",
    "Collider": "ColliderEnvironment",
    "Britney Spears": "BritneyEnvironment",
    "Monstercat 2.0": "Monstercat2Environment",
    "Metallica": "MetallicaEnvironment",
    "Grid": "GridEnvironment",
    "Coldplay": "ColdplayEnvironment",
    "Prodigy": "ProdigyEnvironment",
    "Hip Hop Mixtape 2": "HipHopMixtape2Environment",
    "Ghastly": "Halloween2026Environment",
    "Prism": "PrismEnvironment",
}


# Each tuple contains (group ID, rotation axis mask, translation axis mask).
# The mask bits represent X, Y, and Z, in that order.
GLS_MOTION_GROUPS = {
    "WeaveEnvironment": (
        (0, 3, 0), (1, 3, 0), (2, 3, 0), (3, 3, 0), (4, 3, 0), (5, 3, 0),
        (6, 3, 0), (7, 3, 0), (8, 3, 0), (9, 3, 0), (10, 3, 0), (11, 3, 0),
        (12, 3, 0), (13, 3, 0), (14, 3, 0), (15, 3, 0),
    ),
    "PyroEnvironment": (
        (0, 3, 0), (1, 3, 0), (8, 3, 0), (9, 3, 0), (2, 3, 0), (3, 3, 0),
        (4, 3, 0), (5, 3, 0), (6, 3, 0), (7, 3, 0), (10, 3, 0), (11, 3, 0),
        (12, 3, 0), (13, 3, 0),
    ),
    "EDMEnvironment": (
        (1, 3, 0), (0, 3, 0), (2, 3, 0), (3, 3, 0), (6, 3, 0), (7, 3, 0),
        (10, 3, 0), (8, 3, 0), (9, 3, 0), (11, 3, 0), (4, 3, 0), (5, 3, 0),
        (12, 3, 0), (13, 3, 0), (14, 3, 0), (15, 3, 0), (16, 3, 0), (17, 3, 0),
    ),
    "TheSecondEnvironment": (
        (6, 3, 0), (7, 3, 0), (8, 3, 0), (9, 3, 0), (10, 3, 0), (11, 3, 0),
        (12, 3, 0), (13, 3, 0), (0, 3, 0), (1, 3, 0), (4, 3, 0), (5, 3, 0),
    ),
    "LizzoEnvironment": (
        (10, 3, 0), (15, 3, 0), (16, 3, 0), (19, 3, 0), (8, 3, 0), (9, 3, 0),
        (6, 3, 0), (7, 3, 0), (17, 3, 0), (18, 3, 0),
    ),
    "TheWeekndEnvironment": (
        (8, 2, 2), (9, 3, 0), (4, 0, 4), (5, 1, 3), (6, 1, 3), (0, 0, 2),
        (1, 0, 2), (2, 0, 2), (3, 0, 2), (29, 5, 2), (30, 5, 2), (31, 5, 2),
        (32, 5, 2), (33, 5, 2), (34, 5, 2), (35, 5, 2), (36, 5, 2), (20, 0, 3),
        (21, 0, 3), (40, 0, 2),
    ),
    "RockMixtapeEnvironment": (
        (22, 6, 1), (23, 6, 1), (29, 0, 2), (14, 0, 2), (17, 0, 4), (25, 4, 3),
        (27, 4, 3), (20, 5, 0), (21, 5, 0), (37, 0, 4), (0, 3, 5), (1, 3, 5),
        (31, 2, 2), (32, 2, 2), (33, 2, 2), (34, 2, 2), (35, 5, 7), (36, 5, 7),
    ),
    "Dragons2Environment": (
        (0, 4, 4), (3, 4, 4), (9, 3, 0), (12, 3, 0), (10, 3, 0), (11, 3, 0),
        (4, 3, 0), (2, 0, 2),
    ),
    "Panic2Environment": (
        (0, 6, 2), (1, 6, 2), (2, 4, 4), (3, 4, 4), (4, 6, 2), (5, 4, 4),
        (6, 6, 0), (7, 6, 0), (8, 4, 4), (9, 6, 3), (10, 6, 3), (11, 6, 3),
        (12, 6, 3), (18, 0, 4), (19, 0, 4),
    ),
    "QueenEnvironment": (
        (10, 4, 6), (17, 0, 6), (12, 3, 0), (11, 4, 4), (14, 1, 0), (13, 2, 0),
        (15, 0, 6), (16, 0, 6), (0, 1, 6), (5, 1, 6), (1, 4, 0), (2, 4, 0),
        (3, 4, 0), (4, 4, 0), (6, 4, 0), (7, 4, 0), (8, 4, 0), (9, 4, 0),
    ),
    "LinkinPark2Environment": (
        (4, 4, 7), (5, 0, 6), (12, 4, 0), (1, 3, 4), (3, 3, 4), (0, 4, 4),
        (2, 4, 4), (6, 7, 7), (7, 7, 7), (17, 4, 0), (18, 4, 0), (11, 0, 7),
    ),
    "TheRollingStonesEnvironment": (
        (0, 3, 4), (1, 3, 4), (26, 2, 7), (31, 4, 0), (32, 4, 0), (12, 3, 4),
        (13, 3, 4), (27, 6, 7), (33, 4, 0), (34, 4, 0), (28, 2, 0), (29, 6, 7),
        (2, 2, 7), (3, 2, 7), (4, 2, 7), (5, 2, 7), (6, 2, 7), (7, 2, 7),
        (8, 2, 7), (9, 2, 7), (14, 5, 7), (15, 5, 7), (16, 5, 7), (17, 5, 7),
        (24, 1, 7), (18, 5, 7), (19, 5, 7), (20, 5, 7), (21, 5, 7), (25, 1, 7),
        (10, 0, 3), (11, 0, 3), (39, 0, 2), (30, 6, 6), (38, 0, 7),
    ),
    "LatticeEnvironment": (
        (4, 4, 0), (6, 4, 0), (1, 5, 0), (0, 0, 7), (2, 5, 2), (11, 4, 0),
        (13, 4, 0), (8, 5, 0), (7, 0, 7), (9, 5, 2), (18, 4, 0), (20, 4, 0),
        (15, 5, 0), (14, 0, 7), (16, 5, 2), (25, 4, 0), (27, 4, 0), (22, 5, 0),
        (21, 0, 7), (23, 5, 2), (28, 2, 5), (30, 0, 7),
    ),
    "DaftPunkEnvironment": (
        (2, 5, 0), (3, 5, 0), (4, 5, 0), (5, 5, 0), (6, 5, 0), (7, 5, 0),
        (8, 5, 0), (9, 5, 0), (0, 0, 4), (1, 0, 4), (25, 0, 3), (18, 0, 3),
        (26, 0, 3), (23, 7, 7), (24, 7, 7), (14, 7, 7), (44, 6, 0), (15, 7, 7),
        (45, 6, 0), (16, 7, 7), (46, 6, 0), (17, 7, 7), (47, 6, 0),
    ),
    "HipHopEnvironment": (
        (0, 0, 7), (1, 0, 7), (41, 0, 2), (2, 7, 7), (5, 7, 7), (6, 3, 7),
        (8, 3, 7), (10, 6, 7), (12, 6, 7), (20, 5, 7), (21, 1, 4), (23, 5, 7),
        (24, 1, 4), (26, 5, 7), (27, 1, 4), (29, 5, 7), (30, 1, 4), (22, 7, 7),
        (25, 7, 7), (28, 7, 7), (31, 7, 7), (15, 0, 2), (14, 0, 2), (16, 0, 2),
        (17, 0, 7), (18, 0, 7), (34, 0, 7), (35, 0, 1),
    ),
    "ColliderEnvironment": (
        (0, 7, 7), (1, 7, 7), (2, 7, 7), (3, 7, 7), (4, 7, 7), (5, 7, 7),
        (7, 7, 7), (9, 7, 7), (11, 7, 7), (13, 7, 7), (15, 7, 7), (17, 7, 7),
        (8, 7, 7), (10, 7, 7), (12, 7, 7), (14, 7, 7), (16, 7, 7), (18, 7, 7),
        (6, 7, 7), (21, 7, 7), (22, 7, 7), (23, 7, 7),
    ),
    "BritneyEnvironment": (
        (18, 4, 4), (19, 4, 4), (0, 7, 7), (1, 7, 7), (2, 7, 7), (3, 7, 7),
        (5, 7, 7), (7, 7, 7), (6, 7, 7), (9, 7, 7), (8, 7, 7), (15, 7, 7),
        (14, 7, 7), (11, 7, 0), (10, 7, 7),
    ),
    "Monstercat2Environment": (
        (5, 7, 7), (7, 7, 7), (1, 7, 7), (2, 5, 7), (3, 7, 7), (4, 5, 7),
        (0, 7, 7), (14, 7, 7), (15, 7, 7), (10, 3, 4), (9, 7, 7), (19, 7, 7),
        (20, 7, 7), (22, 7, 7), (23, 7, 7), (28, 7, 7), (29, 7, 7), (25, 7, 7),
        (26, 7, 7), (31, 7, 7), (32, 7, 7),
    ),
    "MetallicaEnvironment": (
        (22, 7, 7), (1, 7, 7), (40, 7, 7), (9, 7, 7), (12, 3, 2), (23, 7, 7),
        (2, 7, 7), (41, 7, 7), (10, 7, 7), (13, 3, 2), (3, 7, 7), (5, 7, 7),
        (4, 7, 7), (11, 7, 7), (7, 7, 7), (8, 7, 7), (24, 7, 7), (25, 7, 7),
        (0, 7, 7), (20, 0, 7), (21, 0, 7), (26, 7, 7), (36, 7, 7), (37, 7, 7),
        (31, 0, 7), (29, 7, 7), (30, 7, 7),
    ),
    "GridEnvironment": (
        (0, 7, 7), (32, 7, 7), (41, 7, 7), (33, 7, 7), (42, 7, 7), (1, 7, 7),
        (2, 7, 7), (5, 7, 7), (6, 7, 7), (3, 7, 7), (4, 7, 7), (12, 7, 7),
        (13, 7, 7), (14, 7, 7), (15, 7, 7), (10, 7, 7), (46, 7, 7), (11, 7, 7),
        (47, 7, 7), (34, 7, 7), (44, 2, 7),
    ),
    "ColdplayEnvironment": (
        (1, 0, 7), (30, 7, 7), (2, 0, 7), (31, 7, 7), (6, 0, 7), (5, 0, 7),
        (7, 7, 7), (8, 7, 7), (13, 7, 7), (32, 7, 7), (14, 7, 7), (33, 7, 7),
        (45, 7, 7), (47, 7, 7), (46, 7, 7), (48, 7, 7), (17, 7, 7), (0, 7, 7),
        (49, 7, 7),
    ),
    "ProdigyEnvironment": (
        (0, 7, 7), (2, 7, 7), (3, 7, 7), (4, 7, 7), (5, 7, 7), (6, 7, 0),
        (7, 7, 0), (15, 7, 7), (16, 7, 7), (17, 7, 7), (18, 7, 7), (8, 7, 7),
        (9, 7, 7), (19, 7, 7), (20, 7, 7), (13, 7, 7), (14, 7, 7), (10, 7, 7),
        (11, 7, 7), (12, 3, 0), (21, 7, 7), (22, 7, 7), (26, 7, 7), (27, 7, 7),
        (23, 7, 7),
    ),
    "HipHopMixtape2Environment": (
        (0, 4, 0), (1, 4, 0), (4, 0, 6), (5, 0, 7), (6, 7, 7), (7, 7, 7),
        (8, 7, 7), (9, 7, 7), (10, 7, 7), (11, 7, 7), (12, 7, 7), (13, 7, 7),
        (14, 7, 7), (15, 7, 7), (16, 7, 7), (17, 7, 7), (18, 7, 7), (19, 7, 7),
        (20, 7, 7), (23, 7, 7), (24, 7, 7), (26, 7, 7), (27, 7, 7), (28, 7, 7),
        (29, 7, 7), (30, 7, 7), (31, 7, 7),
    ),
    "Halloween2026Environment": (
        (0, 7, 7), (1, 7, 7), (12, 0, 7), (13, 0, 7), (16, 7, 7), (17, 7, 7),
        (18, 7, 7), (19, 7, 7), (20, 7, 7), (21, 7, 7), (22, 7, 7), (23, 7, 7),
        (26, 0, 7), (29, 7, 7), (30, 7, 7), (31, 7, 7), (32, 7, 7), (33, 7, 7),
        (34, 7, 7), (35, 7, 7), (36, 7, 7), (37, 0, 7), (38, 0, 7), (39, 0, 7),
    ),
    "PrismEnvironment": (
        (0, 7, 7), (6, 7, 7), (7, 7, 7), (8, 7, 7), (10, 7, 7), (12, 7, 7),
        (13, 7, 7), (14, 7, 7), (15, 7, 7), (16, 7, 7), (17, 7, 7), (18, 7, 7),
        (19, 7, 7), (20, 7, 7), (21, 7, 7), (22, 7, 7), (23, 7, 7), (24, 7, 7),
        (25, 7, 7),
    ),
}
