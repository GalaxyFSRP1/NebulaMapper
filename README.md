<p align="center"><img src="assets/logo.svg" width="350" alt="NebulaMapper"></p>

<p align="center">Beat Saber maps from any song, and a model that plays them.</p>

<p align="center"><a href="https://colab.research.google.com/github/GalaxyFSRP1/NebulaMapper/blob/main/colab.ipynb"><img src="https://colab.research.google.com/assets/colab-badge.svg" alt="Open In Colab"></a> <a href="https://discord.gg/SYygptEBqW"><img src="https://img.shields.io/badge/Discord-join-5865F2?logo=discord&logoColor=white" alt="Discord"></a></p>

## Run it

Easiest: the Colab button above. Run both cells, open the link.

On your own machine (Python 3.10+ and ffmpeg):

```
git clone https://github.com/GalaxyFSRP1/NebulaMapper
cd NebulaMapper
pip install -e .
python scripts/webui.py
```

### Windows launchers

- Double-click `Run_NebulaMapper.bat` to start the Studio. In a terminal, `Run_NebulaMapper.bat --setup` installs dependencies into the selected Python environment, and `Run_NebulaMapper.bat --build-rust` builds the optional accelerator if Rust is installed.
- Double-click `Train_NebulaMapper.bat` to choose a trainer, dataset, precision or backend, and output directory. It shows the command before starting. For scripting, pass trainer arguments after the batch file name.
- Both launchers start from the project folder and use `.venv` when present. Otherwise they use `python` from PATH. Pass `--version` to either launcher to check the app version.

To build the optional Rust accelerator for sampling rules and GLS model fitting, install Rust and run `python scripts/build_native.py` from the project folder. Neural inference and map, rhythm, and player fine-tuning use PyTorch.

## Web UI

Switch to **Stars** to request up to 16★ with the v1.5 map model. The final rating can differ from the target.

**Map studio** divides setup into Track, Analysis, Notes, Lighting, and Export tabs. Map output keeps Generate, a live summary of your settings, and downloads in the same panel. **Replay lab** has its own inputs and replay downloads.

After generation, open **Map output → BeatSaver upload** to check the package, download the map ZIP, and open [BeatSaver's upload form](https://beatsaver.com/upload). Sign in to BeatSaver in your browser, attach the map ZIP, and disclose automated note generation. [BeatSaver's content policy](https://beatsaver.com/policy/tos) explains distribution rights and disclosure.

In **Difficulty** mode, use **Single**, **Practice**, or **Full set** to select a group of difficulties in one click. Turn on **Quick generation** in the Notes tab to try fewer candidates with v1.5. The results panel shows the seed and provides buttons to reuse it or open the generated map in the replay tab.

With v1.5, open **Lighting** to choose the lighting model or the faster rules engine. **Audio response** adds fades timed to bass and treble attacks, including between mapped notes. Choose Balanced, Strong, or Off, and use **Palette** to keep, swap, or unify the show’s red and blue colors. The CLI equivalents are `--lights`, `--light-response`, and `--light-palette`.

**Lighting style** offers Balanced, Soft, and Pulse. Select **Group lighting (GLS)** to unlock Sweep, Wash, Chase, a brightness control, and the 25 GLS environments in the bundled catalog. Each environment uses its own color-capable light groups. [BSMG lightshow format](https://bsmg.wiki/mapping/map-format/lightshow.html) · [Environment catalog source](https://github.com/KivalEvan/BeatSaber-JSMap/blob/d676ad6a292385c86b069693e809132f60c72cce/src/beatmap/misc/environment.ts)

Use **Analysis → Analyze track** for a spectrogram, an estimated BPM and beat track, and aligned bass, percussion, harmonic, and vocal-range energy lanes. The vocal-range lane includes instruments in the same frequency range. Choose a spectrum or energy view, zoom to a section by time, and toggle the estimated beat grid.

**Tight grid** timing snaps nearby rhythm-model hits to eighth-beat subdivisions before note placement without merging hits. Mapping reviews include grid distance and audio-accent matching. **Peak on the hit** schedules GLS fades early so peak brightness lands on the accent; **Fade up from the hit** preserves the later bloom.

**Note generation** offers Flow for gentler turn sampling and Variety for shorter repeated runs. **Motif reuse** controls how strongly similar passages borrow earlier note positions and directions. It can match short eight-beat motifs as well as longer repeated sections and tolerates slight timing differences (`--copy`). **Off-grid timing penalty** discourages off-grid notes where the audio has no clear accent (`--off-grid`). Increase candidates per window and enable **Favor strong audio hits** to rank candidates by audio alignment. The CLI exposes these controls as `--note-style`, `--candidates`, and `--music-fit`.

**GLS color accents** can follow audio, generated notes, or both (`--gls-source`). Wash keeps a brighter baseline with softer contrast. Chase picks one bank when several would pulse together and avoids selecting the last bank if another is available.

**Light pacing** defaults to Calm. It spaces out accents, and GLS lights fade up and back to a dim level between hits. **Environment motion** detects builds and drops in the audio and varies the shapes, axes, and groups it moves. Gentle reserves full turns for stronger drops. Dynamic uses stronger movement and can add supported effects such as Lattice cube splits and Pyro fire. **Concert** (also used by Showcase) gives fixture banks staggered entrances, adds motion in steady sections, and coordinates build and drop lighting when audio accents are enabled. Its CLI option is `--gls-motion concert`. Turn off **Full turns on drops** to keep the other motion. The downloadable **lighting cues** report lists the environment, export format, per-difficulty color and motion group counts, detected motion cues, and full turns. It is available even with motion disabled. V3 and v4 both export movement.

**Fixture choreography** uses guide-based layouts by default for Weave, The Second, Prism, Lattice, Dragons 2.0, Queen, and Metallica. These layouts route cues to fixture banks, leave some lights steady as reference points, and limit turns to selected fixtures. Weave's side-square lights stay dark in this mode. Other environments use generic routing. Choose **Generic** to compare the two approaches, or use `--gls-layout generic` on the CLI. The [GLS guide's detailed environment tab](https://docs.google.com/document/d/1NQzXNsQ0VhnCoUBhEb_Qx0gONsqaD8drOMWIXJk79vE/edit?tab=t.ujm2vv1dtf9i) explains the fixture layout and axes.

**GLS tuning** includes Smooth, Balanced, Showcase, and Color only presets. Color only keeps audio-reactive lighting and turns off fixture movement and effects. Fine-tune accent contrast, color hold time, motion strength, time between full turns, and which rotation, translation, and effects tracks are included. Dragons 2.0 uses lower contrast by default and sends Z-axis travel and rotation waves to the ring groups, including on steady sections. Use **Showcase** for larger motion. Set **Color hold** from 0 to 16 seconds or use `--gls-color-hold SECONDS` on the CLI. **Outro fade** controls the fade to black for the GLS color banks (0.25 to 8 seconds, shortened for short clips). Its CLI flag is `--gls-outro-fade`. **Fixture sweep** can synchronize lights within each group or stagger them by up to 170 ms, depending on pacing (`--gls-fixture-sweep`).

**Reaction time** in Export defaults to 500 ms for all v1.5 difficulties, with a 490–510 ms control (`--reaction-ms`). It changes how far ahead notes spawn. Timing reports show the calculated reaction time separately from hit alignment.

Choose **Export → Format → v4** to write separate gameplay, lightshow, and audio timing files. V4 reuses a lightshow file across difficulties when their lighting is identical. **Wall style** defaults to Layered in v4 and Model walls in earlier formats. Layered alternates raised panels, low barriers, and tall side walls, while Sidestep uses wider walls on either side. Both designed styles require v3 or v4 and leave space around notes, bombs, and arcs. Set a target wall density in Notes, or use `--wall-style` and `--walls` on the CLI. Mapping reviews report the wall count and geometry variety.

V3 still supports GLS and may be a better choice for older viewers. [BSMG map formats](https://bsmg.wiki/mapping/map-format/)

**Mapping review** downloads a JSON report with potential vision blocks, awkward swings, object overlaps, and crouch-wall patterns for each difficulty. Generation removes bombs and walls that occupy a note’s cell when the note is due. **Prefer cleaner candidates** factors the review into map selection when the generator tries multiple candidates. Playtest flagged patterns in context, especially on Easy and Normal, where parity guidance differs. [Basic mapping](https://bsmg.wiki/mapping/basic-mapping.html) · [Intermediate mapping](https://bsmg.wiki/mapping/intermediate-mapping.html) · [Downmapping](https://bsmg.wiki/mapping/downmapping.html)

```sh
python scripts/generate.py --audio song.mp3 --stars 10 --format v4 --lights gls --environment PrismEnvironment --light-style sweep --gls-intensity 0.8
```

## Replays

Tick "Also make replays" and the player model plays each difficulty. The `.bsor` replay lands next
to the map; open both in a web replay viewer to watch it. Without the web page:

```
python scripts/generate.py --audio song.mp3 --stars 10 --replay
python scripts/play.py --map "out/song 10star.zip" --diff ExpertPlus
```

## Models

The [upstream v1.5 model family](https://huggingface.co/cata121/bsgen-1.0) models:
- rhythm model: 47M parameters, picks when the notes come
- map model: 65M parameters, ~2 hours of training, fills them in
- lighting model: 11M parameters, the lightshow
- player model: 38M parameters, ~1 hour on one H100

Older map models are still in the menu under Expert.

## Fine-tune the v1.5 map, rhythm, and replay models

The trainer downloads the starting weights from the [v1.5 Hugging Face branch](https://huggingface.co/cata121/bsgen-1.0/tree/v1.5). It scores the starting model and each epoch on held-out data, then saves the weights and JSON sidecar for the best epoch if its validation loss improves. Use a fresh output directory for each run.

For a local Standard-map manifest, `map` learns note placement, directions and supported objects from the chart, and `rhythm` learns its hit timing. The map trainer accepts blank star labels. The rhythm trainer needs a numerical star label. For automatic collection, both use the BeatSaver rating order and verified-uploader filters. Star labels in the generated manifest come from NebulaMapper's estimator.

```powershell
python scripts/train.py map --beatsaver-count 25 --precision fp16 --max-train-batches 50 --output out/tuned-map
python scripts/train.py rhythm --beatsaver-count 25 --precision fp16 --max-train-batches 50 --output out/tuned-rhythm
python scripts/generate.py --audio song.mp3 --stars 8 --ckpt out/tuned-map/map.safetensors
```

Use `--precision fp16` for a Tesla T4 and `--precision fp32 --device cpu` for a CPU run. Map and rhythm also support `--precision fp8` with a compatible PyTorch/TorchAO installation and NVIDIA CUDA compute capability 8.9 or newer. FP8 accelerates eligible feed-forward layers, with other operations using mixed precision and checkpoint weights kept in the usual format. See [TorchAO training documentation](https://docs.pytorch.org/ao/stable/workflows/training.html).

For rhythm training, make a UTF-8 CSV of Standard map ZIPs with known star ratings. Keep every version and difficulty of a song in the same split. ZIP paths are relative to the CSV. An optional `style` column accepts `acc`, `tech`, `midspeed`, or `speed`.

```csv
zip,difficulty,stars,split,song
maps/first.zip,ExpertPlus,9.5,train,first-song
maps/second.zip,Expert,7,val,second-song
```

```sh
python scripts/train.py rhythm --data charts.csv --output out/tuned-rhythm
python scripts/generate.py --audio song.mp3 --stars 10 --rhythm out/tuned-rhythm/rhythm.safetensors
```

For replay training, use a prepared `MotionData` directory containing `replays.npy`, `maps.npy`, `objects.npy`, and `motion.f16`. The v1.5 player requires a replay `accuracy` fraction between zero and one. Assign the replay `val` flags by song before training.

```sh
python scripts/train.py player --data prepared-replays --output out/tuned-player
python scripts/play.py --map song.zip --ckpt out/tuned-player/player.safetensors
```

For the web UI, set the `NEBULAMAPPER_FINETUNED` environment variable to a directory containing one or more map, rhythm, or player checkpoint pairs before launching. The app downloads the released version of any model absent from that directory unless a local default is already installed.

## Train GLS motion cues

To collect a local dataset from verified BeatSaver uploaders and fit GLS in Rust, run this from PowerShell or Command Prompt after building the native extension:

```powershell
python scripts/train.py gls --beatsaver-count 25 --search-pages 80 --backend rust --output out/gls-verified
```

The collector visits maps in BeatSaver rating order, skips auto-mapped uploads, and selects one Standard difficulty with supported motion per song. The requested count is accepted ZIPs. Cached downloads and their source/mapper manifest go in `out/beatsaver-training` by default. The export is still gated on held-out loss. Keep the downloaded ZIPs local.

For audio mapping, **Export → Tempo detection** offers the timing model, automatic CPU fallback, and a CPU pulse detector for a constant beat grid (`--tempo-engine pulse`). A manual BPM and first-beat offset override detection.

Use authored Standard maps with native GLS motion in v3 or v4 ZIPs. The trainer learns when fixtures rotate, translate, or make full turns from the song audio. Keep all versions and difficulties of a song in the same split, and include songs with turns if you want the profile to learn that cue. ZIP paths are relative to the CSV.

```csv
zip,difficulty,split,song
maps/first.zip,ExpertPlus,train,first-song
maps/second.zip,Expert,val,second-song
```

```sh
python scripts/train.py gls --data gls-maps.csv --output out/tuned-gls
python scripts/generate.py --audio song.mp3 --stars 10 --lights gls --gls-motion dynamic --gls-profile out/tuned-gls/gls-profile.json
```

Training runs on the CPU and saves the profile when its held-out Brier loss beats a constant-frequency baseline. The profile helps choose motion cues, while environment-specific rules build the event boxes. Set `NEBULAMAPPER_GLS_PROFILE` before starting the web app to use a saved profile there.

## Changelog

See [CHANGELOG.md](CHANGELOG.md).

## Star it

If NebulaMapper made you a map you liked, a star on this repo helps a lot ⭐

## License

NebulaMapper's source code is licensed under [GNU AGPL v3 or later](LICENSE). The [copyright notice](COPYRIGHT.md) explains attribution, third-party notices, and how to report suspected violations.
