"""Fine-tune released checkpoints on local, labeled examples."""

import argparse
import csv
import hashlib
import json
import math
import sys
from contextlib import nullcontext
from itertools import islice
from pathlib import Path

import numpy as np
import torch
from huggingface_hub import hf_hub_download
from safetensors.torch import save_file
from torch.nn import functional as F
from torch.utils.data import DataLoader

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from nebulamapper import beatmap, botplay, data, hub, labeler, pattern, player, rhythm, sample, tokens
from nebulamapper import __version__

REVISION = "v1.5"


class RhythmWindows:
    def __init__(self, manifest, vocab, beats):
        self.windows = {"train": [], "val": []}
        self.splits = {}
        with manifest.open(encoding="utf-8-sig", newline="") as source:
            rows = csv.DictReader(source)
            required = {"zip", "difficulty", "stars", "split", "song"}
            if not required.issubset(rows.fieldnames or []):
                raise ValueError("Manifest requires zip,difficulty,stars,split,song columns")
            for row in rows:
                self.add(row, manifest.parent, vocab, beats)

    def add(self, row, root, vocab, beats):
        split, song = row["split"].strip(), row["song"].strip().casefold()
        stars = float(row["stars"])
        if split not in self.windows or not song or not 0 <= stars <= 16:
            raise ValueError("Each row needs a train/val split, song ID, and stars from 0 to 16")
        path = root / row["zip"]
        with beatmap.open_map(path) as archive:
            info = beatmap.read_info(archive)
            diff = beatmap.read_difficulty(archive, info, "Standard", row["difficulty"])
            audio, rate = beatmap.read_audio(archive, info)
        for key in (("song", song), ("audio", hashlib.sha256(audio.tobytes()).digest())):
            if self.splits.setdefault(key, split) != split:
                raise ValueError(f"{path}: a song appears in both splits")
        if not len(diff.notes) or len(audio) < rate:
            raise ValueError(f"{path}: need notes and at least one second of audio")
        offset, _ = beatmap.grid_offset(diff.notes["beat"])
        count = max(1, math.ceil(float(diff.tempo.to_beats(len(audio) / rate)) - offset))
        grid = diff.tempo.to_seconds(np.arange(count + 2) + offset)
        mel, fps = sample.song_mel(audio, rate)
        frames = rhythm.song_frames(mel, fps, grid, 0.0, count)
        seconds = rhythm.beat_seconds(grid, 0.0, count)
        ticks = np.unique(rhythm.snap(np.rint((diff.notes["beat"] - offset) * tokens.TICKS)))
        ids = vocab.ids(tuple((ticks[(ticks >= left) & (ticks < left + tokens.TICKS)] - left).tolist())
                        for left in range(0, count * tokens.TICKS, tokens.TICKS))
        for start in range(0, count, beats):
            end = min(start + beats, count)
            prev = np.r_[vocab.bos, ids[start:end - 1]]
            self.windows[split].append((
                frames[start * rhythm.PER_BEAT:end * rhythm.PER_BEAT].astype(np.float32),
                seconds[start:end], np.float32(stars),
                rhythm.style_index(row.get("style")), prev, ids[start:end],
            ))


class MapWindows:
    def __init__(self, manifest, model, stride):
        self.windows = {"train": [], "val": []}
        identities = {}
        with manifest.open(encoding="utf-8-sig", newline="") as source:
            rows = csv.DictReader(source)
            if not {"zip", "difficulty", "split", "song"}.issubset(rows.fieldnames or ()):
                raise ValueError("Map manifest requires zip,difficulty,split,song columns")
            for row in rows:
                path = manifest.parent / row["zip"]
                split, song = row["split"].strip(), row["song"].strip().casefold()
                if split not in self.windows or not song:
                    raise ValueError("Each map needs a song ID and train or val split")
                with beatmap.open_map(path) as archive:
                    info = beatmap.read_info(archive)
                    diff = beatmap.read_difficulty(archive, info, "Standard", row["difficulty"])
                    audio, rate = beatmap.read_audio(archive, info)
                for key in (song, hashlib.sha256(audio.tobytes()).digest()):
                    if identities.setdefault(key, split) != split:
                        raise ValueError(f"{path}: a song appears in both splits")
                if not len(diff.notes) or len(audio) < rate:
                    raise ValueError(f"{path}: need notes and at least one second of audio")
                self.add(row, model, diff, audio, rate, info.song_offset, stride, split)

    def add(self, row, model, chart, audio, rate, song_offset, stride, split):
        notes = chart.notes
        notes = notes[(notes["line"] >= 0) & (notes["line"] < 4) &
                      (notes["layer"] >= 0) & (notes["layer"] < 3) & (notes["cut_dir"] <= 8) & (notes["cut_dir"] >= 0)]
        if not len(notes):
            return
        offset, _ = beatmap.grid_offset(notes["beat"])
        owner, swings, beats = labeler.to_swings(notes, labeler.parity_rule(notes), offset)
        ev = tokens.events(notes, owner, swings, beats, offset, chart.bombs, chart.walls, chart.arcs)
        if not model.swings:
            ev = ev[ev["kind"] != tokens.SWING]
        stars = float(row["stars"]) if row.get("stars") else None
        if stars is not None and not 0 <= stars <= 16:
            raise ValueError("Map stars must be between 0 and 16")
        cond = data.row_cond(dict(stars=stars, style=row.get("style") or None, mapper=row.get("mapper", ""),
                                  njs=chart.njs, nps=len(notes) / (len(audio) / rate),
                                  walls=len(chart.walls), bombs=len(chart.bombs), arcs=len(chart.arcs)), model.mappers)
        if model.plan:
            cond["wnps"] = None
        if model.amounts:
            cond["amounts"] = None
        if not model.controls:
            cond = stars
        mel, fps = sample.song_mel(audio, rate)
        last = int(np.ceil((notes["beat"].max() - offset)))
        beat_times = chart.tempo.to_seconds(np.arange(max(last + 2, 2), dtype=float)) + song_offset
        ov, bar = data.song_overview(mel, fps, beat_times, offset)
        hits = np.unique(np.rint((notes["beat"] - offset) * tokens.TICKS).astype(np.int64))
        for start in range(int(hits.min()) // tokens.TICKS, last + 1, stride):
            b = start - tokens.CONTEXT
            tick = b * tokens.TICKS
            encoded = tokens.encode(ev, tick, cond)
            if len(encoded) > len(model.dec_pos) or not np.any((hits >= start * tokens.TICKS) &
                                                               (hits < (start + tokens.WINDOW) * tokens.TICKS)):
                continue
            frames = (data.beat_mel(mel, fps, beat_times, b + offset,
                                    n=(tokens.CONTEXT + tokens.WINDOW + data.AHEAD) * model.per_beat,
                                    per_beat=model.per_beat), ov, data.overview_rel(bar, b))
            if model.memory:
                past = ev[ev["tick"] < start * tokens.TICKS]
                past_notes = past["tick"][past["kind"] == tokens.NOTE]
                first = int(past_notes.min()) // tokens.TICKS if len(past_notes) else None
                frames += data.memory_input(past, first, b, mel, fps, beat_times, offset, model.per_beat)
            if model.hits:
                frames += (data.hit_roll(hits, tick),)
            if model.pattern:
                frames += (pattern.roll(0, None, tick, data.HIT_SLOTS, data.SLOT_TICKS),)
            if model.tempo:
                frames += (data.tempo_roll(beat_times, offset, tick),)
            self.windows[split].append((frames, np.asarray(encoded), data.loss_mask(encoded, tick)))


def map_collate(rows):
    audio, encoded, masks = zip(*rows)
    audio = tuple(torch.from_numpy(np.stack(items)) for items in zip(*audio))
    pad = torch.nn.utils.rnn.pad_sequence
    tk = pad([torch.from_numpy(x) for x in encoded], batch_first=True, padding_value=tokens.VOCAB.PAD)
    mask = pad([torch.from_numpy(x) for x in masks], batch_first=True)
    return audio, tk, mask


def map_loss(model, batch, device, generator):
    audio, tk, mask = batch
    tk, mask = tk.to(device), mask.to(device)
    target = tk[:, 1:].masked_fill(mask[:, 1:] == 0, -100)
    return F.cross_entropy(model(tuple(x.to(device) for x in audio), tk[:, :-1]).transpose(1, 2), target)


def rhythm_collate(rows):
    frames, seconds, stars, style, prev, targets = zip(*rows)
    pad = torch.nn.utils.rnn.pad_sequence

    def padded(arrays, value=0):
        return pad([torch.from_numpy(x) for x in arrays], batch_first=True, padding_value=value)

    frames, seconds = padded(frames), padded(seconds)
    targets, prev = padded(targets, -100), padded(prev)
    return (frames, seconds, torch.tensor(stars), torch.tensor(style), prev, targets)


def rhythm_loss(model, batch, device, generator):
    frames, seconds, stars, style, prev, targets = (v.to(device) for v in batch)
    logits = model(frames, seconds, stars, style, prev, pad=(targets == -100))
    return F.cross_entropy(logits.transpose(1, 2), targets)


def player_loss(model, batch, device, generator):
    batch = {key: value.to(device) for key, value in batch.items()}
    return model.loss(batch, generator)


def checkpoint(kind, local):
    if local is not None:
        return local
    for ext in ("json", "safetensors"):
        path = hf_hub_download(hub.REPO, f"{kind}.{ext}", revision=REVISION)
    return Path(path)


def precision_context(args):
    dtype = {"fp16": torch.float16, "bf16": torch.bfloat16, "fp8": torch.bfloat16}.get(args.precision)
    return torch.autocast("cuda", dtype=dtype) if dtype else nullcontext()


def prepare_precision(args):
    if args.precision == "fp32":
        return None
    device = torch.device(args.device)
    if device.type != "cuda" or not torch.cuda.is_available():
        raise ValueError("Mixed-precision training requires CUDA. Use --precision fp32 on CPU.")
    major, minor = torch.cuda.get_device_capability(device)
    if args.precision == "fp8":
        if (major, minor) < (8, 9):
            raise ValueError("FP8 requires CUDA compute capability 8.9 or newer. Use --precision fp16 on a Tesla T4.")
        try:
            from torchao.float8 import Float8LinearConfig, convert_to_float8_training
        except ImportError as error:
            raise ValueError("Install a torchao version compatible with your PyTorch build for FP8.") from error

        def enable(model):
            def eligible(layer, name):
                return (isinstance(layer, torch.nn.Linear) and
                        name.endswith((".linear1", ".linear2", ".ff.0", ".ff.2")) and
                        layer.in_features % 16 == 0 and layer.out_features % 16 == 0)

            if not any(eligible(layer, name) for name, layer in model.named_modules()):
                raise ValueError("This checkpoint has no FP8-compatible feed-forward layers.")
            convert_to_float8_training(model, module_filter_fn=eligible, config=Float8LinearConfig(pad_inner_dim=True))

        return enable
    if args.precision == "bf16" and major < 8:
        raise ValueError("Use --precision fp16 on this CUDA device.")
    return None


def validate(model, loader, loss, args):
    model.eval()
    generator = torch.Generator(device=args.device).manual_seed(args.seed)
    with torch.no_grad(), precision_context(args):
        value = sum(loss(model, batch, args.device, generator).item() for batch in loader) / len(loader)
    if not math.isfinite(value):
        raise ValueError("Validation produced a non-finite loss")
    return value


def train(args, enable_fp8):
    torch.manual_seed(args.seed)
    path = checkpoint(args.model, args.checkpoint)
    if path.suffix != ".safetensors":
        raise ValueError("Expected a .safetensors checkpoint with a matching .json sidecar")
    metadata = path.with_suffix(".json").read_text(encoding="utf-8")
    if args.model == "map":
        model = sample.load_model(path, dev=args.device, training=True)
        windows = MapWindows(args.data, model, min(tokens.WINDOW, args.window_beats)).windows
        training, validation = windows["train"], windows["val"]
        loss, collate = map_loss, map_collate
    elif args.model == "rhythm":
        model = rhythm.load(path, dev=args.device)
        windows = RhythmWindows(args.data, model.vocab, args.window_beats).windows
        training, validation = windows["train"], windows["val"]
        loss, collate = rhythm_loss, rhythm_collate
    else:
        model = botplay.load_player(path, dev=args.device)
        accuracy = model.config["conds"] == 3
        training = player.MotionData(args.data, size=args.steps_per_epoch * args.batch_size, accuracy=accuracy)
        validation = player.MotionData(args.data, val=True, size=args.validation_samples, accuracy=accuracy)
        if not len(training.reps) or not len(validation.reps):
            raise ValueError("Replay data needs usable training and validation recordings")
        if np.intersect1d(training.reps["map"], validation.reps["map"]).size:
            raise ValueError("A map appears in both replay splits")
        loss, collate = player_loss, None
    if not len(training) or not len(validation):
        raise ValueError("Need at least one training window and one validation window")
    train_loader = DataLoader(training, batch_size=args.batch_size, shuffle=args.model != "player", collate_fn=collate)
    val_loader = DataLoader(validation, batch_size=args.batch_size, collate_fn=collate)
    if enable_fp8:
        enable_fp8(model)
    if args.precision != "fp32":
        torch.backends.mha.set_fastpath_enabled(False)
    optimizer = torch.optim.AdamW(model.parameters(), lr=args.lr)
    scaler = torch.amp.GradScaler("cuda", enabled=args.precision == "fp16")
    baseline = best = validate(model, val_loader, loss, args)
    print(f"{args.model} fine-tuning: {args.precision}, {len(training)} training and {len(validation)} validation examples")
    print(f"baseline validation loss: {baseline:.6f}", flush=True)
    for epoch in range(1, args.epochs + 1):
        model.train()
        for batch in islice(train_loader, args.max_train_batches):
            optimizer.zero_grad(set_to_none=True)
            with precision_context(args):
                value = loss(model, batch, args.device, None)
            if not torch.isfinite(value).item():
                raise ValueError("Training produced a non-finite loss.")
            scaler.scale(value).backward()
            scaler.unscale_(optimizer)
            torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0, error_if_nonfinite=not scaler.is_enabled())
            scaler.step(optimizer)
            scaler.update()
        score = validate(model, val_loader, loss, args)
        print(f"epoch {epoch}: validation loss {score:.6f}", flush=True)
        if score < best:
            if best == baseline:
                args.output.mkdir(parents=True)
            best = score
            target = args.output / f"{args.model}.safetensors"
            temp = target.with_suffix(".tmp")
            save_file({key: value.detach().to("cpu", copy=True).contiguous()
                       for key, value in model.state_dict().items()}, temp)
            target.with_suffix(".json").write_text(metadata, encoding="utf-8")
            temp.replace(target)
            print(f"saved {target}", flush=True)
    if best == baseline:
        print("No checkpoint beat the starting validation loss.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--version", action="version", version=f"NebulaMapper {__version__}")
    parser.add_argument("model", choices=["map", "rhythm", "player", "gls"])
    data = parser.add_mutually_exclusive_group(required=True)
    data.add_argument("--data", type=Path, help="map/rhythm/GLS CSV manifest or prepared replay directory")
    data.add_argument("--beatsaver-count", type=int, help="collect this many verified-mapper maps and train")
    parser.add_argument("--dataset-dir", type=Path, default=Path("out/beatsaver-training"))
    parser.add_argument("--search-pages", type=int, default=30)
    parser.add_argument("--backend", choices=("auto", "rust", "numpy"), default="auto", help="GLS fitting backend")
    parser.add_argument("--output", type=Path, required=True, help="new directory for the best checkpoint")
    parser.add_argument("--checkpoint", type=Path, help="optional local starting weights, defaults to Hugging Face v1.5")
    parser.add_argument("--device", default="cuda" if torch.cuda.is_available() else "cpu")
    parser.add_argument("--precision", choices=("fp32", "fp16", "bf16", "fp8"), default="fp32")
    parser.add_argument("--epochs", type=int, default=3)
    parser.add_argument("--batch-size", type=int, default=1)
    parser.add_argument("--lr", type=float, default=1e-5)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--window-beats", type=int, default=128,
                        help="rhythm window size; map window stride up to 32 beats")
    parser.add_argument("--max-train-batches", type=int, help="cap optimizer steps per epoch")
    parser.add_argument("--steps-per-epoch", type=int, default=200, help="player optimization steps per epoch")
    parser.add_argument("--validation-samples", type=int, default=64, help="player validation windows")
    args = parser.parse_args()
    if not (1 <= args.window_beats <= rhythm.MAX_BEATS and
            min(args.epochs, args.batch_size, args.steps_per_epoch, args.validation_samples) > 0 and
            (args.max_train_batches is None or args.max_train_batches > 0) and
            math.isfinite(args.lr) and args.lr > 0):
        parser.error("expected positive training settings and a supported window size")
    if args.output.exists():
        parser.error("--output must be a new directory")
    if args.beatsaver_count is not None and (args.model == "player" or args.beatsaver_count < 2 or args.search_pages < 1):
        parser.error("--beatsaver-count requires map, rhythm or GLS, at least two maps, and positive --search-pages")
    if args.backend != "auto" and args.model != "gls":
        parser.error("--backend applies to GLS training")
    if args.precision != "fp32" and (args.model == "gls" or args.precision == "fp8" and args.model == "player"):
        parser.error("FP8 applies to map and rhythm training. GLS uses its dedicated fitting backend.")
    try:
        if args.model == "gls":
            if args.checkpoint:
                parser.error("GLS fits a new motion profile from the manifest")
            from nebulamapper.gls_training import fit
            if args.backend == "rust" and not hasattr(sample.NATIVE, "fit_gls"):
                parser.error("Build the Rust extension with python scripts/build_native.py first")
            if args.beatsaver_count is not None:
                from nebulamapper.training_dataset import collect
                args.data = collect(args.dataset_dir, args.beatsaver_count, args.search_pages, args.model)
            fit(args.data, args.output, args.backend)
        else:
            enable_fp8 = prepare_precision(args)
            if args.beatsaver_count is not None:
                from nebulamapper.training_dataset import collect
                args.data = collect(args.dataset_dir, args.beatsaver_count, args.search_pages, args.model)
            train(args, enable_fp8)
    except (OSError, ValueError, RuntimeError) as error:
        parser.exit(1, f"training failed: {error}\n")


if __name__ == "__main__":
    main()
