"""Interactive options for the Windows training launcher."""

import subprocess
import sys
from datetime import datetime
from pathlib import Path


def choose(label, choices, default=1):
    print(f"\n{label}")
    for i, (name, _) in enumerate(choices, 1):
        print(f"  {i}. {name}")
    while True:
        value = input(f"Choice [{default}]: ").strip() or str(default)
        if value.isdecimal() and 1 <= int(value) <= len(choices):
            return choices[int(value) - 1][1]
        print("Choose one of the listed numbers.")


def positive(label, default, minimum=1):
    while True:
        value = input(f"{label} [{default}]: ").strip() or str(default)
        if value.isdecimal() and int(value) >= minimum:
            return str(int(value))
        print(f"Enter an integer of at least {minimum}.")


def path_option(label, default=""):
    value = input(f"{label}{f' [{default}]' if default else ''}: ").strip().strip('"')
    return value or default


def build_command():
    model = choose("Training type", (
        ("Map model", "map"), ("Rhythm model", "rhythm"), ("GLS motion (CPU)", "gls"),
        ("Replay player", "player"), ("Exit", None),
    ))
    if model is None:
        return None
    command = [sys.executable, "scripts/train.py", model]
    source = "file" if model == "player" else choose(
        "Data source", (("Collect verified BeatSaver maps", "beatsaver"), ("Use a local manifest", "file"))
    )
    if source == "beatsaver":
        command += ["--beatsaver-count", positive("Number of maps", 25, 2),
                    "--search-pages", positive("Maximum BeatSaver search pages", 80)]
        destination = path_option("Dataset folder", "out/beatsaver-training")
        command += ["--dataset-dir", destination]
    else:
        label = "Prepared replay directory" if model == "player" else "CSV manifest path"
        while True:
            path = path_option(label)
            if path and (Path(path).is_dir() if model == "player" else Path(path).is_file()):
                break
            print(f"That {'directory' if model == 'player' else 'file'} could not be found.")
        command += ["--data", path]
    if model == "gls":
        backend = choose("GLS fitting backend", (("Auto", "auto"), ("Rust", "rust"), ("NumPy", "numpy")))
        command += ["--backend", backend]
    else:
        device = choose("Training device", (("CUDA GPU", "cuda"), ("CPU", "cpu")))
        precision = "fp32"
        if device == "cuda":
            options = [("FP16 (including T4)", "fp16"), ("FP32", "fp32"), ("BF16", "bf16")]
            if model != "player":
                options.append(("FP8 (supported CUDA GPU and TorchAO)", "fp8"))
            precision = choose("Training precision", options)
        command += ["--device", device, "--precision", precision,
                    "--epochs", positive("Epochs", 3), "--batch-size", positive("Batch size", 1),
                    "--max-train-batches", positive("Maximum training batches per epoch", 50)]
        checkpoint = path_option("Starting checkpoint path (Enter for released model)")
        if checkpoint:
            command += ["--checkpoint", checkpoint]
    target = f"out/training/{model}-{datetime.now():%Y%m%d-%H%M%S}"
    return [*command, "--output", path_option("Output folder", target)]


def main():
    try:
        command = build_command()
        if command is None:
            return 0
        print(f"\n{subprocess.list2cmdline(command)}")
        if input("Start training? [Y/n]: ").strip().casefold() in ("", "y", "yes"):
            return subprocess.run(command, check=False).returncode
        print("Training canceled.")
        return 0
    except (EOFError, KeyboardInterrupt):
        print("\nTraining canceled.")
        return 0


if __name__ == "__main__":
    sys.exit(main())
