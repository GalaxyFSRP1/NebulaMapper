import io
import json
import subprocess

import soundfile

from .beatmap import TempoMap


def vorbis(audio):
    if audio.startswith(b"OggS") and b"vorbis" in audio[:64]:
        return audio
    return subprocess.run(["ffmpeg", "-v", "error", "-i", "pipe:0", "-vn", "-c:a", "libvorbis",
                           "-q:a", "6", "-f", "ogg", "pipe:1"],
                          input=audio, capture_output=True, check=True).stdout


def audio_data(audio, bpm, changes):
    info = soundfile.info(io.BytesIO(audio))
    duration = info.frames / info.samplerate
    tempo = TempoMap(bpm, changes)
    starts = [(0, 0.0)]
    for beat, sec in zip(tempo.beats[1:], tempo.secs[1:]):
        index = round(float(sec) * info.samplerate)
        if starts[-1][0] < index < info.frames:
            starts.append((index, float(beat)))
    starts.append((info.frames, float(tempo.to_beats(duration))))
    regions = [{"si": si, "ei": ei, "sb": sb, "eb": eb} for (si, sb), (ei, eb) in zip(starts, starts[1:])]
    return {"version": "4.0.0", "songChecksum": "", "songSampleCount": info.frames,
            "songFrequency": info.samplerate, "bpmData": regions, "lufsData": []}, duration


class Metadata:
    def __init__(self, target, name):
        self.values = target[name] = []
        self.indices = {}

    def index(self, **data):
        key = tuple(data.items())
        if key not in self.indices:
            self.indices[key] = len(self.values)
            self.values.append(data)
        return self.indices[key]


def gameplay(chart):
    result = {"version": "4.0.0", "spawnRotations": [], "spawnRotationsData": []}
    # Keep exact wall dimensions in the indexed v4 metadata.
    collections = (("colorNotes", ("x", "y", "c", "d", "a")), ("bombNotes", ("x", "y")),
                   ("obstacles", ("x", "y", "d", "w", "h")))
    for name, fields in collections:
        table = Metadata(result, name + "Data")
        result[name] = [{"b": obj["b"], "r": 0, "i": table.index(**{k: obj[k] for k in fields})}
                        for obj in chart[name]]
        if name == "colorNotes":
            notes = table

    arcs, chains = Metadata(result, "arcsData"), Metadata(result, "chainsData")
    result["arcs"] = [
        {"hb": a["b"], "tb": a["tb"], "hr": 0, "tr": 0,
         "hi": notes.index(x=a["x"], y=a["y"], c=a["c"], d=a["d"], a=0),
         "ti": notes.index(x=a["tx"], y=a["ty"], c=a["c"], d=a["tc"], a=0),
         "ai": arcs.index(m=a["mu"], tm=a["tmu"], a=a["m"])}
        for a in chart["sliders"]
    ]
    result["chains"] = [
        {"hb": c["b"], "tb": c["tb"], "hr": 0, "tr": 0,
         "i": notes.index(x=c["x"], y=c["y"], c=c["c"], d=c["d"], a=0),
         "ci": chains.index(tx=c["tx"], ty=c["ty"], c=c["sc"], s=c["s"])}
        for c in chart["burstSliders"]
    ]
    return result


def lighting(chart):
    result = {"version": "4.0.0", "eventBoxGroups": [],
              "basicEventTypesWithKeywords": chart.get("basicEventTypesWithKeywords", {"d": []}),
              "useNormalEventsAsCompatibleEvents": chart["useNormalEventsAsCompatibleEvents"]}
    basic = Metadata(result, "basicEventsData")
    result["basicEvents"] = [{"b": e["b"], "i": basic.index(t=e["et"], i=e["i"], f=e["f"])}
                             for e in chart["basicBeatmapEvents"]]
    boost = Metadata(result, "colorBoostEventsData")
    result["colorBoostEvents"] = [{"b": e["b"], "i": boost.index(b=int(e["o"]))}
                                  for e in chart.get("colorBoostBeatmapEvents", ())]
    waypoints = Metadata(result, "waypointsData")
    result["waypoints"] = [{"b": e["b"], "i": waypoints.index(x=e["x"], y=e["y"], d=e["d"])}
                           for e in chart.get("waypoints", ())]
    filters = Metadata(result, "indexFilters")
    boxes = Metadata(result, "lightColorEventBoxes")
    events = Metadata(result, "lightColorEvents")
    for group in chart["lightColorEventBoxGroups"]:
        entries = []
        for box in group["e"]:
            refs = [{"b": e["b"], "i": events.index(p=int(e["i"] == 2), e=0 if e["i"] == 1 else -1,
                                                    c=e["c"], b=e["s"], f=e["f"], sb=e["sb"], sf=e["sf"])}
                    for e in box["e"]]
            entries.append({"f": filters.index(**box["f"]),
                            "e": boxes.index(w=box["w"], d=box["d"], s=box["r"], t=box["t"], b=box["b"], e=box["i"]),
                            "l": refs})
        result["eventBoxGroups"].append({"b": group["b"], "g": group["g"], "t": 1, "e": entries})
    for kind, group_key, box_key, event_key in (
        (2, "lightRotationEventBoxGroups", "lightRotationEventBoxes", "lightRotationEvents"),
        (3, "lightTranslationEventBoxGroups", "lightTranslationEventBoxes", "lightTranslationEvents"),
        (4, "vfxEventBoxGroups", "fxEventBoxes", "floatFxEvents"),
    ):
        boxes, events = Metadata(result, box_key), Metadata(result, event_key)
        for group in chart[group_key]:
            entries = []
            for box in group["e"]:
                params = dict(w=box["w"], d=box["d"], s=box["s"], t=box["t"], b=box["b"], e=box["i"])
                if kind != 4:
                    params.update(a=box["a"], f=box["r"])
                refs = []
                for item in box["l"]:
                    frame = chart["_fxEventsCollection"]["_fl"][item] if kind == 4 else item
                    if kind == 2:
                        values = dict(e=frame["e"], r=frame["r"], d=frame["o"], l=frame["l"])
                    elif kind == 3:
                        values = dict(e=frame["e"], t=frame["t"])
                    else:
                        values = dict(e=frame["i"], v=frame["v"])
                    refs.append({"b": frame["b"], "i": events.index(p=frame["p"], **values)})
                entries.append({"f": filters.index(**box["f"]), "e": boxes.index(**params), "l": refs})
            result["eventBoxGroups"].append({"b": group["b"], "g": group["g"], "t": kind, "e": entries})
    result["eventBoxGroups"].sort(key=lambda group: (group["b"], group["t"], group["g"]))
    return result


def pack_files(legacy_info, charts, audio, bpm, tempo_changes):
    timing, duration = audio_data(audio, bpm, tempo_changes)
    files = {"AudioData.dat": json.dumps(timing)}
    info = {
        "version": "4.0.1",
        "song": {"title": legacy_info["_songName"], "subTitle": "", "author": legacy_info["_songAuthorName"]},
        "audio": {"songFilename": "song.egg", "songDuration": duration, "audioDataFilename": "AudioData.dat",
                  "bpm": bpm, "lufs": 0.0, "previewStartTime": min(30.0, max(0.0, duration - 10.0)),
                  "previewDuration": min(duration, 10.0)},
        "songPreviewFilename": "song.egg",
        "coverImageFilename": legacy_info["_coverImageFilename"],
        "environmentNames": [legacy_info["_environmentName"]],
        "colorSchemes": [],
        "difficultyBeatmaps": [],
    }
    shows = {}
    for difficulty in legacy_info["_difficultyBeatmapSets"][0]["_difficultyBeatmaps"]:
        name = difficulty["_difficulty"]
        filename = f"{name}Standard.beatmap.dat"
        files[filename] = json.dumps(gameplay(charts[name]))
        show = json.dumps(lighting(charts[name]))
        if show not in shows:
            shows[show] = f"{name}Standard.lightshow.dat"
            files[shows[show]] = show
        info["difficultyBeatmaps"].append({
            "characteristic": "Standard", "difficulty": name,
            "beatmapAuthors": {"mappers": ["NebulaMapper"], "lighters": ["NebulaMapper"]},
            "environmentNameIdx": 0, "beatmapColorSchemeIdx": -1,
            "noteJumpMovementSpeed": difficulty["_noteJumpMovementSpeed"],
            "noteJumpStartBeatOffset": difficulty["_noteJumpStartBeatOffset"],
            "beatmapDataFilename": filename, "lightshowDataFilename": shows[show],
            "customData": difficulty["_customData"],
        })
    files["Info.dat"] = json.dumps(info, indent=1, ensure_ascii=False)
    return files
