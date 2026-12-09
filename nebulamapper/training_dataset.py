"""Collect locally cached training examples from verified BeatSaver uploaders."""

import csv
import hashlib
import json
import re
import time
import zipfile
from urllib.error import HTTPError
from urllib.parse import urlsplit
from urllib.request import Request, urlopen

from . import beatmap, rating
from .environments import GLS_MOTION_GROUPS
from .gls_training import authored_motion

SEARCH = "https://api.beatsaver.com/search/text/"
HEADERS = {"User-Agent": "NebulaMapper-training/1.5 (https://github.com/GalaxyFSRP1/NebulaMapper)"}
MAX_MAP_BYTES = 64 * 1024 * 1024
RANK = ("ExpertPlus", "Expert", "Hard", "Normal", "Easy")


def fetch(url):
    for attempt in range(3):
        try:
            return urlopen(Request(url, headers=HEADERS), timeout=25)
        except HTTPError as error:
            if error.code != 429 or attempt == 2:
                raise
            delay = error.headers.get("Retry-After", "2")
            time.sleep(min(45, max(1, int(delay))) if delay.isdigit() else 2)


def collect(directory, count, pages, task="gls"):
    directory.mkdir(parents=True, exist_ok=True)
    rows, songs = [], set()
    seen = set()
    for page in range(pages):
        with fetch(f"{SEARCH}{page}?order=Rating&verified=true&pageSize=20") as response:
            maps = json.load(response)["docs"]
        if not maps:
            break
        for item in maps:
            uploader = item.get("uploader") or {}
            if item.get("automapper") or not uploader.get("verifiedMapper"):
                continue
            map_id = item.get("id", "")
            if not re.fullmatch(r"[0-9a-f]+", map_id) or map_id in seen:
                continue
            seen.add(map_id)
            versions = [v for v in item.get("versions", ()) if v.get("state") == "Published"]
            if not versions:
                continue
            version = versions[-1]
            if not any(d.get("characteristic") == "Standard"
                       and (task != "gls" or not d.get("environment") or d["environment"] in GLS_MOTION_GROUPS)
                       for d in version.get("diffs", ())):
                continue
            url = version.get("downloadURL", "")
            address = urlsplit(url)
            if address.scheme != "https" or address.hostname not in ("cdn.beatsaver.com", "r2cdn.beatsaver.com"):
                continue
            digest = version.get("hash", "").lower()
            if not re.fullmatch(r"[0-9a-f]{40}", digest):
                continue
            path = directory / f"{map_id}-{digest}.zip"
            try:
                if not path.exists():
                    with fetch(url) as response:
                        raw = response.read(MAX_MAP_BYTES + 1)
                    if len(raw) > MAX_MAP_BYTES:
                        continue
                    tmp = path.with_suffix(".part")
                    tmp.write_bytes(raw)
                    tmp.replace(path)
                    time.sleep(.15)
                with beatmap.open_map(path) as archive:
                    info = beatmap.read_info(archive)
                    song = " ".join(f"{info.song_author} {info.song_name}".casefold().split())
                    if not song or song in songs:
                        continue
                    standard = {d["difficulty"]: d for d in info.difficulties if d["characteristic"] == "Standard"}
                    difficulty = next((d for d in RANK if d in standard and
                                       (task != "gls" or authored_motion(archive, standard[d]))), None)
                    if difficulty is None:
                        continue
                    with archive.open(beatmap._member(archive, info.audio_file)) as audio:
                        sha = hashlib.sha256()
                        for chunk in iter(lambda: audio.read(1024 * 1024), b""):
                            sha.update(chunk)
                        audio_id = sha.hexdigest()
                    if audio_id in songs:
                        continue
                    stars = ""
                    if task in ("map", "rhythm"):
                        chart = beatmap.read_difficulty(archive, info, "Standard", difficulty)
                        if not len(chart.notes):
                            continue
                        estimated = rating.estimate(chart.notes, chart.njs)
                        if estimated is not None:
                            stars = round(max(0, min(16, estimated[0])), 2)
                        elif task == "rhythm":
                            continue
            except HTTPError as error:
                if error.code == 404:
                    continue
                raise
            except (OSError, ValueError, KeyError, IndexError, zipfile.BadZipFile) as error:
                print(f"Skipping {map_id}: {error}")
                continue
            songs.update((song, audio_id))
            rows.append(dict(zip=path.name, difficulty=difficulty, song=song, mapper=uploader["name"], stars=stars,
                             source=f"https://beatsaver.com/maps/{map_id}"))
            print(f"Collected {len(rows)}/{count}: {map_id} by {uploader['name']}", flush=True)
            if len(rows) == count:
                break
        if len(rows) == count:
            break
    if len(rows) != count:
        raise ValueError(f"Found {len(rows)} of {count} eligible {task} maps in {pages} pages; try more --search-pages")
    ordered = sorted(rows, key=lambda row: hashlib.sha256(row["song"].encode()).digest())
    for index, row in enumerate(ordered):
        row["split"] = "val" if index < max(1, round(count * .2)) else "train"
    manifest = directory / ("manifest.csv" if task == "gls" else f"{task}-manifest.csv")
    with manifest.open("w", newline="", encoding="utf-8") as output:
        writer = csv.DictWriter(output, fieldnames=("zip", "difficulty", "stars", "split", "song", "mapper", "source"))
        writer.writeheader()
        writer.writerows(ordered)
    return manifest
