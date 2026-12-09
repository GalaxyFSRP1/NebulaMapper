import argparse
import contextlib
import functools
import html
import io
import json
import math
import os
import queue
import re
import secrets
import subprocess
import threading
import time
import uuid
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

os.environ.setdefault("GRADIO_ANALYTICS_ENABLED", "False")
os.environ.setdefault("HF_HUB_DISABLE_PROGRESS_BARS", "1")
os.environ.setdefault("HF_HUB_VERBOSITY", "error")
import gradio as gr
from PIL import Image

import generate
from nebulamapper import __version__
from nebulamapper import artwork, beatmap, export, hub, lightmodel, lights, lightseq, rhythm, tokens
from nebulamapper.environments import GLS_GROUPS, GLS_SCENES
from nebulamapper.gls_layouts import LAYOUTS

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "out" / "web"
STYLES = {"Auto": None, "Acc": "acc", "Tech": "tech", "Midspeed": "midspeed", "Speed": "speed"}
ARCS = {"Off": None, "Rare": 0.0, "Normal": 0.025, "Lots": 0.08}
AMOUNTS = ["Off", "Rare", "Normal", "Lots"]
DRY, XTC = 1.0, 0.3
RHYTHM = [f"Auto ({rhythm.AUTO_STARS:g}★ and up)" if rhythm.AUTO_STARS > 0 else "Auto (every difficulty)", "Always", "Never"]
DIFFS = {"Easy": (3.5, "Easy"), "Normal": (4.5, "Normal"), "Hard": (5.5, "Hard"), "Expert": (7.5, "Expert"),
         "Expert+": (10.0, "ExpertPlus")}
MAX_LEVELS = 5
GLS_PRESETS = {
    "Smooth": ("calm", "gentle", 0.25, 0.85, 14, "soft", False, 5.0),
    "Balanced": ("calm", "gentle", 0.40, 1.0, 10, "balanced", True, lights.DEFAULT_COLOR_HOLD),
    "Showcase": ("balanced", "concert", 0.50, 1.25, 8, "sweep", True, 1.5),
    "Color only": ("calm", "off", 0.40, 1.0, 10, "balanced", False, lights.DEFAULT_COLOR_HOLD),
}
DIFFICULTY_PRESETS = {
    "Single": ["Expert+"],
    "Practice": ["Easy", "Normal", "Hard"],
    "Full set": list(DIFFS),
}
SCENES = {"Auto": "auto"} | dict(zip(["The First (default)", "Origins", "Triangle", "Nice", "Big Mirror", "Dragons", "K/DA", "Monstercat",
                   "Crab Rave", "Panic", "Rocket League", "Green Day", "Green Day Grenade", "Timbaland", "FitBeat",
                   "Linkin Park", "BTS", "Kaleidoscope", "Interscope", "Skrillex", "Billie Eilish", "Spooky",
                   "Lady Gaga"], lightmodel.ENVS))
START_STARS = (10, 7.5, 5.5, 12.5, 4)
SHOWN = {"ExpertPlus": "Expert+"}
HIGH_STAR = 12.0
LEAD_CHECK, LEAD_IN, LEAD_DB = 1.0, 1.0, -45.0
RED, BLUE = "#e8394b", "#2b8fd8"
GITHUB = "https://github.com/GalaxyFSRP1/NebulaMapper"
GITHUB_MARK = ('<svg viewBox="0 0 16 16"><path d="M8 0c4.42 0 8 3.58 8 8a8.013 8.013 0 0 1-5.45 7.59c-.4.08-.55-.17-.55-.38 '
               '0-.27.01-1.13.01-2.2 0-.75-.25-1.23-.54-1.48 1.78-.2 3.65-.88 3.65-3.95 0-.88-.31-1.59-.82-2.15.08-.2.36-1.02-.08-2.12 '
               '0 0-.67-.22-2.2.82-.64-.18-1.32-.27-2-.27-.68 0-1.36.09-2 .27-1.53-1.03-2.2-.82-2.2-.82-.44 1.1-.16 1.92-.08 2.12-.51.56'
               '-.82 1.28-.82 2.15 0 3.06 1.86 3.75 3.64 3.95-.23.2-.44.55-.51 1.07-.46.21-1.61.55-2.33-.66-.15-.24-.6-.83-1.23-.82-.67.01'
               '-.27.38.01.53.34.19.73.9.82 1.13.16.45.68 1.31 2.69.94 0 .67.01 1.3.01 1.49 0 .21-.15.45-.55.38A7.995 7.995 0 0 1 0 8c0-4.42 '
               '3.58-8 8-8Z"/></svg>')
STAR_ASK = ('<div class="star"><span>Enjoying NebulaMapper? A star on GitHub helps.</span>'
            f'<a href="{GITHUB}" target="_blank" rel="noopener" onclick="try{{localStorage.setItem(\'nebulamapper-starred\',\'1\')}}'
            f'catch(e){{}};setTimeout(()=>document.body.classList.add(\'starred\'),400)">{GITHUB_MARK}Star on GitHub</a></div>')
DISCORD = "https://discord.gg/SYygptEBqW"
BEATSAVER_UPLOAD = "https://beatsaver.com/upload"
DISCORD_MARK = ('<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M20.317 4.37a19.79 19.79 0 0 0-4.885-1.515'
                'c-.211.375-.457.88-.626 1.282a18.27 18.27 0 0 0-5.417 0 12.64 12.64 0 0 0-.635-1.282'
                'A19.736 19.736 0 0 0 3.87 4.374C.78 8.953-.058 13.418.361 17.82a19.9 19.9 0 0 0 5.993 3.03'
                'c.483-.66.914-1.36 1.285-2.096a12.87 12.87 0 0 1-2.024-.964c.17-.124.336-.254.496-.388'
                ' 3.903 1.825 8.143 1.825 12 0 .162.134.328.264.496.388-.644.378-1.322.702-2.026.966'
                '.371.735.801 1.437 1.285 2.095a19.84 19.84 0 0 0 5.997-3.03c.49-5.103-.838-9.527-3.546-13.451'
                'ZM8.02 15.123c-1.172 0-2.133-1.076-2.133-2.388s.94-2.389 2.133-2.389 2.154 1.076 2.133 2.389'
                'c0 1.312-.94 2.388-2.133 2.388Zm7.88 0c-1.172 0-2.133-1.076-2.133-2.388s.94-2.389 2.133-2.389'
                ' 2.154 1.076 2.133 2.389c0 1.312-.94 2.388-2.133 2.388Z"/></svg>')
DISCORD_ASK = ('<div class="community discord"><span>Join our community.</span>'
               f'<a href="{DISCORD}" target="_blank" rel="noopener noreferrer">{DISCORD_MARK}Join our Discord</a></div>')
MAP_LINE = re.compile(r"(?:(\w+): )?([\d.]+)★, NJS ([\d.]+): (\d+) notes, ([\d.]+) notes/s")
RATED_LINE = re.compile(r"(?:(\w+): )?(?:estimated from the notes: |kept the one made at [\d.]+★, rated )([\d.]+)★")
REPLAY_LINE = re.compile(r"(\d+) of (\d+) notes cut, (\d+) bad cuts?, (\d+) missed, score (\d+)")

CSS = f"""
.gradio-container {{ width: 100% !important; max-width: 1440px !important; margin: auto;
                     padding: clamp(10px, 2vw, 28px) !important; }}
#map-workspace, #replay-workspace {{ gap: 18px; align-items: flex-start; }}
#map-controls, #replay-controls, #map-results, #replay-results {{
    min-width: min(100%, 310px) !important; padding: clamp(14px, 2vw, 24px);
    border: 1px solid var(--block-border-color); border-radius: 18px; background: var(--block-background-fill);
}}
#map-controls {{ min-height: 420px; }}
#map-results h2, #replay-results h2 {{ margin: 0; font-size: 19px; }}
#workspace-tabs [role="tablist"] {{
    border: 0; gap: 6px; flex-wrap: wrap; padding: 6px 0; }}
#studio-tabs [role="tablist"] {{ border-bottom: 1px solid var(--block-border-color); margin-bottom: 8px; }}
#workspace-tabs button[role="tab"] {{
    border: 1px solid transparent; border-radius: 9px; padding: 8px 14px; white-space: nowrap; }}
#workspace-tabs button[role="tab"][aria-selected="true"] {{
    background: var(--button-secondary-background-fill); border-color: var(--block-border-color); font-weight: 700; }}
#studio-tabs > .tabitem {{ padding: 12px 0 0; border: 0; }}
#settings-summary dl {{ margin: 0; display: grid; gap: 0; }}
#settings-summary dl > div {{ padding: 9px 0; display: grid; grid-template-columns: 5.3rem 1fr;
                              gap: 10px; border-bottom: 1px solid var(--block-border-color); }}
#settings-summary dt {{ color: var(--body-text-color-subdued); font-size: 13px; }}
#settings-summary dd {{ margin: 0; font-weight: 600; overflow-wrap: anywhere; }}
@media (min-width: 960px) {{ #map-results, #replay-results {{ position: sticky; top: 16px; }} }}
@media (max-width: 650px) {{
    #map-controls, #map-results, #replay-controls, #replay-results {{ flex-basis: 100% !important; }}
    #map-controls {{ min-height: 0; }}
    #workspace-tabs button[role="tab"] {{ padding-inline: 9px; }}
}}
#difficulty-presets {{ gap: 6px; }}
#difficulty-presets button {{ flex: 1; min-width: 0; }}
#title {{ display: flex; align-items: center; justify-content: space-between; flex-wrap: wrap; gap: 14px;
          padding: clamp(16px, 3vw, 32px); border-radius: 18px; color: #f1fcfb;
          border: 1px solid #26504f; background: linear-gradient(105deg, #111c25 30%, #123836); }}
#title h1 {{ font-size: clamp(28px, 4vw, 48px); line-height: 1; font-weight: 800;
             letter-spacing: -.045em; color: #f1fcfb; margin: 0; }}
#title h1 .b {{ color: #83e4ce; }}
#title p {{ color: #bdd3da; margin: 8px 0 0; }}
#title nav {{ display: flex; gap: 8px; flex-wrap: wrap; }}
#title nav a {{ display: inline-flex; align-items: center; min-height: 38px; color: #f1fcfb;
                border: 1px solid #639b93; border-radius: 9px; padding: 7px 12px; text-decoration: none !important; }}
#title nav a:hover, #title nav a:focus-visible {{ background: #235452; }}
#title nav a:focus-visible {{ outline: 2px solid #83e4ce; outline-offset: 2px; }}
#song-analysis img {{ max-width: 100%; height: auto; }}
.studio-guide {{ max-width: 1060px; margin: auto; padding: clamp(14px, 3vw, 32px); }}
.studio-guide h2 {{ margin: 0 0 12px; font-size: clamp(24px, 3vw, 36px); }}
.studio-guide h3 {{ margin: 0 0 7px; font-size: 16px; }}
.studio-guide p {{ color: var(--body-text-color-subdued); line-height: 1.6; margin: 0; }}
.studio-guide .guide-grid {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(min(100%, 230px), 1fr));
                              gap: 14px; margin: 20px 0 34px; }}
.studio-guide article {{ border: 1px solid var(--block-border-color); border-top: 2px solid #74c9bb;
                         background: var(--block-background-fill); border-radius: 12px; padding: 18px; }}
.hint p {{ font-size: 13px; opacity: .65; margin: -4px 2px 4px; }}
#no-gpu {{ color: {RED}; text-align: center; padding: 8px 0; }}
#go, #play {{ background: #83e4ce; border: 1px solid #56b8a4; color: #092b28; font-weight: 800; }}
#go:hover, #play:hover {{ background: #a6efdc; }}
footer {{ display: none !important; }}
#map-zip {{ border-style: solid !important; }}
.status .bar {{ height: 8px; border-radius: 4px; background: rgba(127,127,127,.2); overflow: hidden; }}
.status .fill {{ height: 100%; background: linear-gradient(90deg, {RED}, {BLUE}); transition: width .4s; }}
.status .busy .fill {{ width: 35% !important; animation: slide 1.2s ease-in-out infinite alternate; }}
@keyframes slide {{ from {{ margin-left: 0; }} to {{ margin-left: 65%; }} }}
.status .head {{ display: flex; justify-content: space-between; font-weight: 600; margin: 4px 0 8px; }}
.status .row {{ display: grid; grid-template-columns: minmax(120px, max-content) 1fr 48px; gap: 10px;
               align-items: center; font-size: 14px; margin: 6px 0; }}
.status .row span:first-child {{ white-space: nowrap; }}
.status .row span:last-child {{ text-align: right; opacity: .7; font-variant-numeric: tabular-nums; }}
.status .sum {{ font-size: 14px; opacity: .8; margin: 2px 0; }}
.status .err {{ color: {RED}; }}
.status .meta {{ font-size: 14px; opacity: .65; margin: 8px 0 0; }}
@media (prefers-reduced-motion: reduce) {{
    .status .fill {{ animation: none !important; transition: none !important; }}
}}
.status .lvs {{ display: grid; grid-template-columns: max-content 1fr; gap: 3px 14px; margin: 10px 0 0;
               font-size: 14px; font-variant-numeric: tabular-nums; }}
.status .lvs .dim {{ opacity: .55; }}
.status .star, .status .community {{ display: flex; align-items: center; justify-content: space-between; gap: 12px;
                 margin: 14px 0 0; font-size: 14px; }}
.status .star > span, .status .community > span {{ opacity: .65; }}
.status .star a, .status .community a {{ display: inline-flex; align-items: center; gap: 7px; padding: 4px 11px; border-radius: 6px;
    border: 1px solid rgba(127,127,127,.35); color: inherit !important; text-decoration: none !important;
    font-size: 13px; white-space: nowrap; }}
.status .star a:hover {{ border-color: rgba(127,127,127,.75); }}
.status .star svg, .status .community svg {{ width: 16px; height: 16px; fill: currentColor; }}
.status .discord a {{ background: #5865f2; border-color: #5865f2; color: white !important;
    transition: background .15s, border-color .15s; }}
.status .discord a:hover {{ background: #4752c4; border-color: #4752c4; }}
.status .community a:focus-visible {{ outline: 2px solid #5865f2; outline-offset: 3px; }}
body.starred .status .star {{ display: none; }}
#youtube-row {{ flex-wrap: nowrap; align-items: center; gap: 6px; padding: 5px 5px 5px 12px; min-height: 0;
               background: var(--block-background-fill); border: 1px solid var(--block-border-color);
               border-radius: var(--radius-md); }}
#youtube-row .form, #youtube-link, #youtube-link * {{ background: transparent !important; border: none !important; box-shadow: none !important; }}
#youtube-link, #youtube-link .block, #youtube-link label {{ background: transparent !important; border: none !important;
               box-shadow: none !important; padding: 0 !important; min-width: 0 !important; }}
#youtube-link textarea, #youtube-link input {{ background: transparent !important; border: none !important;
               box-shadow: none !important; padding: 6px 0 !important; height: auto !important; }}
#youtube-go {{ flex: 0 0 auto !important; min-width: 0 !important; width: auto !important; height: 32px; padding: 0 14px;
               font-size: var(--text-md); font-weight: 500; line-height: 1; }}
#youtube-go:hover {{ border-color: {BLUE}; color: {BLUE}; }}
#song-details {{ flex-wrap: nowrap; align-items: center; }}
#cover-picker {{ flex: 0 0 132px; min-width: 132px !important; max-width: 132px; }}
#cover-picker .upload-container {{ min-height: 0; }}
#cover-picker .prompt, #cover-picker .prompt p, #cover-picker .prompt span {{
    white-space: normal; text-overflow: clip; overflow: visible; font-size: 13px; text-align: center;
}}
"""
SCROLL = """
(...args) => {
  if (window.innerWidth < 960) {
    const motion = window.matchMedia('(prefers-reduced-motion: reduce)').matches ? 'instant' : 'smooth';
    document.getElementById('status')?.scrollIntoView({behavior: motion, block: 'nearest'});
  }
  return args;
}
"""
DARK = """
() => {
  // at the bottom of the page, stay there while the status and the map files are added below
  let stuck = false;
  const atBottom = () => window.innerHeight + window.scrollY >= document.documentElement.scrollHeight - 80;
  window.addEventListener('scroll', () => { stuck = atBottom(); }, {passive: true});
  new ResizeObserver(() => { if (stuck) window.scrollTo(0, document.documentElement.scrollHeight); })
    .observe(document.body);
  try { if (localStorage.getItem('nebulamapper-starred')) document.body.classList.add('starred'); } catch (e) {}
  // audio files the browser gives no type (.egg: a game's .ogg) go to the song box as audio, so it
  // takes them from the file picker and from a drop
  const typed = (files) => {
    if (![...files].some((f) => !f.type)) return null;
    const dt = new DataTransfer();
    for (const f of files) {
      const ext = (f.name.match(/\\.(\\w+)$/) || [, ''])[1].toLowerCase();
      dt.items.add(f.type ? f : new File([f], ext === 'egg' ? f.name.replace(/\\.egg$/i, '.ogg') : f.name,
                                         {type: 'audio/' + (ext === 'egg' ? 'ogg' : ext)}));
    }
    return dt;
  };
  const inSong = (el) => el instanceof Element && el.closest('#song');
  document.addEventListener('drop', (e) => {
    if (!inSong(e.target) || !e.dataTransfer || e.nebulamapper) return;
    const dt = typed(e.dataTransfer.files);
    if (!dt) return;
    e.stopImmediatePropagation(); e.preventDefault();
    const again = new DragEvent('drop', {bubbles: true, cancelable: true, dataTransfer: dt});
    again.nebulamapper = true;
    e.target.dispatchEvent(again);
  }, true);
  document.addEventListener('change', (e) => {
    if (inSong(e.target) && e.target.files) { const dt = typed(e.target.files); if (dt) e.target.files = dt.files; }
  }, true);
  document.addEventListener('click', (e) => {
    if (inSong(e.target)) document.querySelectorAll('#song input[type=file]').forEach((i) => {
      if (!i.accept.includes('.egg')) i.accept += (i.accept ? ',' : '') + '.egg';
    });
  }, true);
  const url = new URL(window.location);
  if (url.searchParams.get('__theme') !== 'dark') {
    url.searchParams.set('__theme', 'dark');
    window.location.href = url.href;
  }
}
"""

state = {"model": None}
lock = threading.Lock()


class Stopped(Exception):
    pass


NO_CHAINS = ("1.3", "1.2", "1.1", "1.0")

def lead_in(song, folder):
    import librosa
    import numpy as np
    head, _ = librosa.load(song, sr=22050, mono=True, duration=LEAD_CHECK)
    if not len(head) or 20 * np.log10(librosa.feature.rms(y=head).max() + 1e-10) < LEAD_DB:
        return None
    title, artist, _, picture = artwork.song_info(song)
    out = folder / "lead_in" / f"{Path(song).stem}.ogg"
    out.parent.mkdir()
    subprocess.run(["ffmpeg", "-v", "error", "-i", str(song), "-vn", "-af", f"adelay={LEAD_IN * 1000:g}:all=1",
                    "-c:a", "libvorbis", "-q:a", "6", "-map_metadata", "0", str(out)], check=True)
    cover = None
    if picture:
        cover = out.parent / "cover"
        cover.write_bytes(picture)
    return out, title, artist, cover


def number(text, name):
    text = (text or "").strip()
    if not text:
        return None
    try:
        value = float(text)
        if math.isfinite(value):
            return value
    except ValueError:
        pass
    raise gr.Error(f"{name} should be a finite number, like 174.")


def generation_seed(text):
    text = (text or "").strip()
    if not text:
        return secrets.randbelow(2 ** 32)
    try:
        seed = int(text)
    except ValueError:
        seed = -1
    if not 0 <= seed < 2 ** 32:
        raise gr.Error("Seed must be a whole number from 0 to 4,294,967,295.")
    return seed


class Status:

    NAMES = {"ExpertPlus": "Expert+"}
    REPLAY_RATE = 0.06

    def __init__(self, names=None, levels=1, replay=False, doing="Making the map", stars=None, seed=None):
        self.t0 = time.time()
        self.stars = stars or {}
        self.seed = seed
        self.doing = doing
        self.phase, self.beats, self.found, self.scene = "Starting", {}, "", ""
        self.notes = []
        self.rated, self.maps, self.replays = {}, {}, {}
        for n in names or []:
            self.beats[n] = (0, 1)
        self.started = {}
        self.levels, self.replay, self.song = levels, replay, None

    def update(self, msg):
        if not msg:
            return
        if msg[0] == "phase":
            self.phase = msg[1]
        elif msg[0] == "beat":
            _, name, done, total = msg
            self.beats[name] = (done, total)
            self.phase = "Playing the map" if name.endswith(" replay") else self.doing
            self.started.setdefault(name, (time.time(), done / total))
        elif msg[0] == "log":
            line = msg[1]
            if line.startswith("timing:"):
                self.found = line.split(":", 1)[1].split(",")[0].strip()
            elif line.startswith("scene:"):
                env = line.split(":", 1)[1].strip()
                scenes = SCENES | GLS_SCENES
                self.scene = next((name for name, e in scenes.items() if e == env), env).replace(" (default)", "")
            elif line == "making the lights":
                self.phase = "Making the lights"
            elif m := re.match(r"song: ([\d.]+) s, \d+ beats", line):
                self.phase = "Making the map"
                self.song = float(m[1])
            elif m := re.match(r"(\w+): remaking, rated ([\d.]+)★ of ([\d.]+) asked", line):
                how = "hard" if float(m[2]) > float(m[3]) else "easy"
                self.notes.append(f"{self.NAMES.get(m[1], m[1])} came out too {how} ({float(m[2]):g}★ for "
                                  f"{float(m[3]):g}★). Making it again.")
                self.phase = self.doing = "Making it again"
            elif m := RATED_LINE.match(line):
                self.rated[m[1] or self.only()] = float(m[2])
            elif m := re.match(r"(\w+) replay: (.*)", line):
                self.replays[m[1]] = m[2]
            elif m := MAP_LINE.match(line):
                self.maps[m[1] or self.only()] = m

    def only(self):
        names = {n.split(" ")[0] for n in self.beats} or set(self.stars)
        return names.pop() if len(names) == 1 else "map"

    def label(self, name):
        base, _, replay = name.partition(" ")
        slot = self.NAMES.get(base, base)
        if base in self.stars:
            slot = f"{slot} {self.stars[base]:g}★"
        return f"{slot} {replay}".strip()

    def fraction(self):
        parts = self.levels * (2 if self.replay else 1)
        return sum(d / max(t, 1e-9) for d, t in self.beats.values()) / max(parts, len(self.beats), 1)

    def left(self):
        now, worst = time.time(), 0.0
        rate = self.REPLAY_RATE * (1 + 0.4 * (self.levels - 1))
        for name, (d, total) in self.beats.items():
            if name.endswith(" replay"):
                continue
            ahead = []
            for part in (name, f"{name} replay") if self.replay else (name,):
                if part not in self.beats:
                    if self.song is None:
                        return None
                    ahead.append(self.song * rate)
                    continue
                if part not in self.started:
                    return None
                t, f0 = self.started[part]
                d, total = self.beats[part]
                f = d / total
                if f >= 1:
                    continue
                if f <= f0:
                    return None
                ahead.append((now - t) * (1 - f) / (f - f0))
            worst = max(worst, sum(ahead))
        return worst

    def html(self, done=False, error=None):
        took = time.time() - self.t0
        f = 1.0 if done else self.fraction()
        if error:
            head = f'<span class="err">Stopped: {html.escape(error)}</span>'
        elif done:
            head = f"<span>Done in {took:.0f} s</span>"
        else:
            left = None if self.phase == "Making the lights" else self.left()
            left = f" · about {left:.0f} s left" if left is not None else ""
            head = f"<span>{self.phase}…</span><span>{took:.0f} s{left}</span>"
        busy = not done and not error and not any(d for d, _ in self.beats.values())
        out = [f'<div class="head">{head}</div>',
               f'<div class="bar{" busy" if busy else ""}"><div class="fill" style="width:{f:.0%}"></div></div>']
        if done and not error:
            return "".join(out + self.result())
        if self.found:
            out.append(f'<div class="sum">Song: {html.escape(self.found)}</div>')
        if self.scene:
            out.append(f'<div class="sum">Scene: {html.escape(self.scene)}</div>')
        if len(self.beats) > 1 or (self.beats and not done):
            for name, (d, t) in self.beats.items():
                g = 1.0 if done else d / max(t, 1)
                out.append(f'<div class="row"><span>{html.escape(self.label(name))}</span>'
                           f'<div class="bar"><div class="fill" style="width:{g:.0%}"></div></div><span>{g:.0%}</span></div>')
        return "".join(out)

    def result(self):
        out, meta = [], []
        if m := re.match(r"([\d.]+) BPM", self.found):
            meta.append(f"{round(float(m[1]), 1):g} BPM")
        elif self.found:
            meta.append(self.found)
        if self.scene:
            meta.append(self.scene)
        if self.seed is not None:
            meta.append(f"Seed {self.seed}")
        if meta:
            out.append(f'<div class="meta">{html.escape(" · ".join(meta))}</div>')
        lines = []
        for base in dict.fromkeys([*self.maps, *self.replays]):
            m, r = self.maps.get(base), REPLAY_LINE.match(self.replays.get(base, ""))
            parts = []
            stars = self.stars.get(base, float(m[2]) if m else None)
            if stars is not None:
                parts.append(f"{stars:g}★" + (f' <span class="dim">rated {self.rated[base]:.1f}</span>' if base in self.rated else ""))
            if m:
                notes = int(r[2]) if r else int(m[4])
                parts.append(f"{notes:,} notes · {float(m[5]) * notes / int(m[4]):.1f}/s · NJS {float(m[3]):g}")
            lines.append(f"<span>{html.escape(self.NAMES.get(base, base))}</span><span>{' · '.join(parts)}</span>")
            if r:
                lines.append(f'<span></span><span class="dim">replay {int(r[1]):,}/{int(r[2]):,} cut · score {int(r[5]):,}</span>')
            elif base in self.replays:
                lines.append(f'<span></span><span class="dim">replay {html.escape(self.replays[base])}</span>')
        out.append(f'<div class="lvs">{"".join(lines)}</div>')
        return out + [STAR_ASK, DISCORD_ASK]


def star_labels(n, *values):
    names = export.difficulty_names(list(values[:n]))
    out = []
    for i, x in enumerate(values):
        if i >= n:
            out.append(gr.update())
            continue
        label = SHOWN.get(names[i], names[i])
        out.append(gr.update(label=f"{label} · high star" if x >= HIGH_STAR and names[i] == "ExpertPlus" else label))
    return out


def diff_choices(by_name, version):
    if version.split()[0] in hub.FIXED_STARS:
        return [(f"{d} · {x:g}★", d) for d, (x, _) in DIFFS.items()]
    if by_name:
        return [(f"{d} · {by_name[name]:g}★", d) for d, (_, name) in DIFFS.items()]
    return list(DIFFS)


def prefetch(device):
    from nebulamapper import songstars

    def models():
        with lock:
            if state["model"] is None:
                state["model"] = generate.load_map_model(hub.NEWEST, None, device)
                state["version"] = hub.NEWEST
            if state.get("lighter") is None:
                state["lighter"] = lightseq.load(hub.lightseq_model(), device)

    jobs = [models, hub.rhythm_model, hub.timing_model, hub.player_model, songstars.load]
    jobs += [functools.partial(generate.legacy_files, v) for v in hub.LEGACY]
    for job in jobs:
        try:
            job()
        except Exception as e:
            print(f"prefetch: {e}", flush=True)
    print("models ready", flush=True)


NO_GPU = ("No GPU here, so maps take many minutes and land less close to the stars asked. "
          "On Colab: Runtime → Change runtime type → T4 GPU, then run both cells again.")


def show_link(local, public):
    print(f"\nNebulaMapper is running, open {public or local}", flush=True)
    if public:
        print(f"(works on any device while this runs; on this computer also {local})", flush=True)
    print(flush=True)


def player(device):
    if state.get("player") is None:
        from nebulamapper import botplay
        state["player"] = botplay.load_player(hub.player_model(), device)
    return state["player"]


def follow(q, view):
    yield gr.update(value=None, visible=False), view.html()
    shown = 0.0
    while True:
        try:
            msg = q.get(timeout=0.5)
        except queue.Empty:
            msg = ()
        if msg is None:
            return
        view.update(msg)
        while view.notes:
            gr.Info(view.notes.pop(0), duration=5)
        if time.time() - shown > 0.25:
            shown = time.time()
            yield gr.update(value=None, visible=False), view.html()


def map_levels(path):
    try:
        with beatmap.open_map(path) as z:
            info = beatmap.read_info(z)
    except Exception:
        raise gr.Error("That doesn't look like a map zip (no readable Info.dat).")
    rank = [name for _, name in DIFFS.values()]
    names = [d["difficulty"] for d in info.difficulties if d["characteristic"] == "Standard"]
    names.sort(key=lambda n: rank.index(n) if n in rank else len(rank))
    return [(Status.NAMES.get(n, n), n) for n in names]


def beatsaver_preflight(path):
    """Check the generated package and its declared files before handing it off."""
    with beatmap.open_map(path) as archive:
        info = beatmap.read_info(archive)
        raw = beatmap._json(archive, "Info.dat")
        cover = raw.get("_coverImageFilename") or raw.get("coverImageFilename")
        if not info.difficulties or not cover:
            raise ValueError("The map needs at least one difficulty and a cover image.")
        files = [info.audio_file, cover, *(d["filename"] for d in info.difficulties)]
        if "difficultyBeatmaps" in raw:
            files.extend([info.audio_data_file, *(d.get("lightshow_file") for d in info.difficulties)])
        for name in files:
            if not name:
                raise ValueError("Info.dat has a missing file reference.")
            if not archive.getinfo(beatmap._member(archive, name)).file_size:
                raise ValueError(f"{name} is empty.")
        if "difficultyBeatmaps" in raw:
            tracks = ("colorBoostEvents", "colorBoostEventsData", "waypoints", "waypointsData")
            for name in dict.fromkeys(d["lightshow_file"] for d in info.difficulties):
                lightshow = beatmap._json(archive, name)
                missing = [field for field in tracks if not isinstance(lightshow.get(field), list)]
                keywords = lightshow.get("basicEventTypesWithKeywords")
                if not isinstance(keywords, dict) or not isinstance(keywords.get("d"), list):
                    missing.append("basicEventTypesWithKeywords")
                if missing:
                    raise ValueError(f"{name} is missing valid v4 collections ({', '.join(missing)}). Regenerate the map.")
        with archive.open(beatmap._member(archive, info.audio_file)) as audio:
            header = audio.read(64)
            if not header.startswith(b"OggS") or b"vorbis" not in header:
                raise ValueError("Song audio must be Ogg Vorbis.")
    return len(info.difficulties)


def build(ckpt, device):
    active = {}

    def scene_details(scene, layout):
        environment = GLS_SCENES[scene]
        choreography = "Guide layout" if layout == "guide" and environment in LAYOUTS else "Generic layout"
        return f"{choreography} · {len(GLS_GROUPS[environment])} color-capable groups in the catalog"

    def prepare_beatsaver(result):
        if result is None:
            return gr.update(visible=False), gr.update(value=None, visible=False), ""
        path = result[0]
        try:
            difficulties = beatsaver_preflight(path)
        except Exception as error:
            return gr.update(visible=True), gr.update(value=None, visible=False), (
                f"**Package check failed.** {error}"
            )
        label = "difficulty" if difficulties == 1 else "difficulties"
        return gr.update(visible=True), gr.update(value=path, visible=True), (
            f"Checked the cover, Ogg Vorbis audio, and file references for {difficulties} {label}. "
            "Download the ZIP, then attach it on BeatSaver. Declare automated note generation and confirm distribution rights."
        )

    def map_summary(mode, difficulties, count, star1, star2, star3, star4, star5,
                    extras, engine, scene, motion, fmt, version):
        if mode == "Stars":
            charts = " · ".join(f"{value:g}★" for value in (star1, star2, star3, star4, star5)[:count])
        else:
            charts = " · ".join(difficulties) or "Select a difficulty"
        modern = version.split()[0] == hub.NEWEST
        if "Lights" not in extras:
            lighting = "Off"
        elif modern and engine == "gls":
            lighting = f"{scene} · {motion.title()} GLS"
            fmt = "v3" if fmt == "v2" else fmt
        else:
            lighting = "Note and audio rules" if modern and engine == "rules" else "Lighting model"
        rows = (("Charts", charts), ("Lighting", lighting), ("Export", fmt.upper()))
        return "<dl>" + "".join(f"<div><dt>{label}</dt><dd>{html.escape(value)}</dd></div>"
                               for label, value in rows) + "</dl>"

    def stop_generation(request: gr.Request):
        event = active.get(request.session_hash)
        if event is not None:
            event.set()

    def pick_levels(path):
        if not path:
            return gr.update(choices=[], value=[], visible=False)
        levels = map_levels(path)
        if not levels:
            raise gr.Error("This map has no Standard difficulty to play.")
        return gr.update(choices=levels, value=[levels[-1][1]], visible=True)

    def play(path, names, height, seed):
        if not path:
            raise gr.Error("Add a map zip first.")
        if not names:
            raise gr.Error("Pick at least one difficulty.")
        seed = number(seed, "Seed")
        folder = OUT / uuid.uuid4().hex[:10]
        folder.mkdir(parents=True)
        stem = Path(path).stem
        q, result = queue.Queue(), {}

        def one(name):
            import torch
            from nebulamapper import botplay
            stream = torch.cuda.Stream() if str(device).startswith("cuda") else None
            with torch.cuda.stream(stream) if stream else contextlib.nullcontext():
                motion = botplay.play_motion(state["player"], path, name, seed=int(seed or 0), height=height, dev=device,
                                             progress=lambda done, total: q.put(("beat", name, done, total)))
            out = folder / f"{stem} {name}.bsor"
            q.put(("log", f"{name} replay: {botplay.describe(botplay.save_replay(path, name, motion, out))}"))
            return out

        def work():
            try:
                with lock:
                    q.put(("phase", "Loading the player"))
                    player(device)
                    q.put(("phase", "Playing the map"))
                    with ThreadPoolExecutor(len(names)) as ex:
                        result["files"] = [str(f) for f in ex.map(one, names)]
            except Exception as e:
                result["error"] = str(e)
            q.put(None)

        threading.Thread(target=work, daemon=True).start()
        view = Status(names, len(names), doing="Playing the map")
        yield from follow(q, view)
        if "error" in result:
            yield gr.update(value=None, visible=False), view.html(error=result["error"])
            raise gr.Error(result["error"])
        yield gr.update(value=result["files"], visible=True), view.html(done=True)

    def from_youtube(link):
        from nebulamapper import youtube
        if not (link or "").strip():
            raise gr.Error("Paste a YouTube link first.")
        gr.Info("Getting the audio from YouTube…")
        try:
            path, note = youtube.download(link, OUT / "youtube" / uuid.uuid4().hex[:10])
            if note:
                gr.Warning(note)
            return str(path)
        except youtube.YouTubeError as e:
            raise gr.Error(str(e)) from None

    def make(song, mode, diff, count, star1, star2, star3, star4, star5, style, arcs, chains, extras, replay, njs, bpm, first_ms, seed,
             mapper, fmt, title, artist, cover, version, scene, rhythm, song_stars, quick,
             lighting_engine, light_response, light_palette, light_style, mapping_review, gls_scene, gls_intensity,
             light_pacing, gls_motion, gls_spins, gls_layout, gls_contrast, gls_strength, gls_cooldown, gls_tracks,
             gls_color_hold, gls_source, note_style, note_candidates, music_fit, gls_outro_fade, motif_reuse,
             fixture_sweep, off_grid, timing_style, gls_sync, wall_style, wall_rate, tempo_engine, density, reaction_ms,
             request: gr.Request):
        if not song:
            raise gr.Error("Add a song first.")
        if mode == "Stars":
            stars = (star1, star2, star3, star4, star5)
            if len(set(stars[:count])) != count:
                raise gr.Error("Choose a different star target for each difficulty.")
            levels = [(x, None) for x in sorted(stars[:count])]
        else:
            legacy = version.split()[0] in hub.FIXED_STARS and not ckpt
            levels = [(x if legacy else (song_stars or {}).get(name, x), name) for d, (x, name) in DIFFS.items() if d in diff]
            if not levels:
                raise gr.Error("Pick at least one difficulty.")
        seed = generation_seed(seed)
        njs, bpm, first_ms = number(njs, "Note speed"), number(bpm, "Song BPM"), number(first_ms, "First beat")
        if (njs is not None and njs <= 0) or (bpm is not None and bpm <= 0):
            raise gr.Error("BPM and note speed must be greater than zero.")
        if first_ms is not None and bpm is None:
            raise gr.Error("Set a BPM to use a custom first beat.")
        folder = OUT / uuid.uuid4().hex[:10]
        folder.mkdir(parents=True)
        padded = lead_in(song, folder)
        if padded:
            song, tagged_title, tagged_artist, tagged_cover = padded
            title, artist, cover = title or tagged_title, artist or tagged_artist, cover or tagged_cover
        argv = ["--audio", str(song), "--stars", *(f"{x:g}" for x, _ in levels),
                "--format", fmt, "--device", device, "--out", str(folder)]
        if mode != "Stars":
            argv += ["--difficulty", *(name for _, name in levels)]
        version = version.split()[0]
        if ckpt:
            argv += ["--ckpt", ckpt]
        else:
            argv += ["--model", version]
        grouped = "Lights" in extras and version == hub.NEWEST and lighting_engine == "gls"
        argv += ["--environment", GLS_SCENES[gls_scene] if grouped else SCENES[scene]]
        if "Lights" in extras and version == hub.NEWEST:
            argv += ["--lights", lighting_engine, "--light-response", light_response, "--light-palette", light_palette,
                     "--light-style", light_style, "--light-pacing", light_pacing]
            if grouped:
                argv += ["--gls-sync", gls_sync]
                argv += ["--gls-intensity", str(gls_intensity), "--gls-motion", gls_motion, "--gls-layout", gls_layout]
                argv += ["--gls-source", gls_source]
                argv += ["--gls-contrast", str(gls_contrast), "--gls-motion-strength", str(gls_strength),
                         "--gls-color-hold", str(gls_color_hold), "--gls-outro-fade", str(gls_outro_fade),
                         "--gls-spin-cooldown", str(gls_cooldown), "--gls-tracks", *gls_tracks]
                if fixture_sweep != "auto":
                    argv += ["--gls-fixture-sweep", fixture_sweep]
                if not gls_spins:
                    argv.append("--no-gls-spins")
        if version == hub.NEWEST:
            argv += ["--reaction-ms", str(int(reaction_ms))]
            target_density = number(density, "Target notes per second")
            if target_density is not None and target_density <= 0:
                raise gr.Error("Target notes per second must be greater than zero.")
            if target_density is not None:
                argv += ["--nps", str(target_density)]
            argv += ["--tempo-engine", tempo_engine]
            argv += ["--mapping-review", mapping_review, "--note-style", note_style,
                     "--candidates", str(int(note_candidates)), "--copy", str(motif_reuse),
                     "--off-grid", str(off_grid), "--timing-style", timing_style]
            if "Walls" in extras:
                argv += ["--wall-style", wall_style]
                if wall_rate != "auto":
                    argv += ["--walls", wall_rate]
            if music_fit and note_candidates > 1:
                argv.append("--music-fit")
        for flag, value in (("--title", title), ("--artist", artist), ("--cover", cover)):
            if value:
                argv += [flag, str(value)]
        argv += ["--seed", str(seed)]
        if njs is not None:
            argv += ["--njs", f"{njs:g}"]
        if STYLES[style]:
            argv += ["--style", STYLES[style]]
        if version in NO_CHAINS and not ckpt:
            argv += ["--no-arcs"] if ARCS[arcs] is None else ["--arc-rate", f"{ARCS[arcs]:g}"]
        else:
            argv += ["--no-arcs"] if arcs == "Off" else ["--arc-amount", arcs.lower()]
            argv += [] if chains == "Off" else ["--chain-amount", chains.lower()]
        for part in ("Walls", "Bombs", "Lights"):
            if part not in extras:
                argv.append(f"--no-{part.lower()}")
        argv += ["--dry", f"{DRY:g}", "--xtc", f"{XTC:g}"]
        if quick and version == hub.NEWEST:
            argv += ["--star-tries", "1", "--rhythm-tries", "8"]
        if version == hub.NEWEST and not ckpt and rhythm != RHYTHM[0]:
            argv.append("--rhythm" if rhythm == RHYTHM[1] else "--no-rhythm")
        if bpm:
            argv += ["--bpm", f"{bpm:g}"]
            if first_ms is not None:
                argv += ["--offset-ms", f"{first_ms + (LEAD_IN * 1000 if padded else 0):g}"]
        if mapper and mapper != "Any":
            argv += ["--mapper", mapper]
        if replay:
            argv.append("--replay")
        args = generate.parser().parse_args(argv)

        q, result = queue.Queue(), {}
        stopping = threading.Event()
        if padded:
            q.put(("log", f"the song starts right away: {LEAD_IN:g} s of silence put in front"))

        def check():
            if stopping.is_set():
                raise Stopped()

        def progress(name, done, total):
            check()
            q.put(("beat", name, done, total))
        progress.check = check

        def log(m):
            check()
            q.put(("log", m))

        def work():
            try:
                with lock:
                    if stopping.is_set():
                        raise Stopped()
                    if state["model"] is None or state.get("version") != version:
                        q.put(("phase", "Loading the model"))
                        state["model"] = None
                        state["model"] = generate.load_map_model(version, ckpt, device)
                        state["version"] = version
                    if replay:
                        player(device)
                    if "Lights" in extras and lighting_engine == "model" and state.get("lighter") is None and version == hub.NEWEST:
                        state["lighter"] = lightseq.load(hub.lightseq_model(), device)
                    q.put(("phase", "Reading the song"))
                    result["zip"] = generate.run(args, state["model"], log=log,
                                                 progress=progress,
                                                 player=state.get("player"), lighter=state.get("lighter"))
            except Stopped:
                result["error"] = "you pressed Stop"
                result["stopped"] = True
            except Exception as e:
                result["error"] = str(e)
            q.put(None)

        slots = export.difficulty_names([x for x, _ in levels]) if mode == "Stars" else [name for _, name in levels]
        view = Status([name for _, name in levels] if mode != "Stars" else None, len(levels), bool(replay),
                      stars=dict(zip(slots, (x for x, _ in levels))), seed=seed)
        session = request.session_hash
        active[session] = stopping
        try:
            threading.Thread(target=work, daemon=True).start()
            for files, shown in follow(q, view):
                yield files, shown, gr.update(visible=True), None, gr.update(visible=False)
        finally:
            stopping.set()
            active.pop(session, None)
        if "error" in result:
            yield gr.update(value=None, visible=False), view.html(error=result["error"]), gr.update(visible=False), None, gr.update(visible=False)
            if not result.get("stopped"):
                raise gr.Error(result["error"])
            return
        z = Path(result["zip"])
        files = [str(z)] + sorted(str(p) for p in z.parent.iterdir()
                                  if p.suffix == ".bsor" and p.name.startswith(z.stem + " "))
        for suffix in ("mapping review", "lighting cues"):
            report = z.with_name(f"{z.stem} {suffix}.json")
            if report.is_file():
                files.append(str(report))
        yield gr.update(value=files, visible=True), view.html(done=True), gr.update(visible=False), (str(z), seed), gr.update(visible=True)

    mappers = ["Any"]
    try:
        if ckpt or hub.LOCAL_MAP.is_file():
            from nebulamapper import sample
            metadata = sample.read_checkpoint(ckpt or hub.LOCAL_MAP)
        else:
            metadata_path, = hub.fetch("map.json")
            metadata = json.loads(metadata_path.read_text(encoding="utf-8"))
        mappers += sorted(metadata.get("mappers") or [])
    except Exception:
        pass

    with gr.Blocks(title="NebulaMapper", analytics_enabled=False) as demo:
        gr.HTML('<header id="title"><div><h1>Nebula<span class="b">Mapper</span></h1>'
                "<p>Generate Beat Saber charts and audio-reactive lightshows.</p></div>"
                f'<nav aria-label="Project links"><a href="{GITHUB}/releases/tag/v{__version__}">v{__version__}</a>'
                f'<a href="{GITHUB}">Source code</a>'
                f'<a href="{GITHUB}/blob/main/LICENSE">License</a><a href="{DISCORD}">Discord</a></nav></header>')
        if str(device) == "cpu":
            gr.HTML(f'<div id="no-gpu">{NO_GPU}</div>')
        with gr.Tabs(elem_id="workspace-tabs") as tabs:
            with gr.Tab("Map studio", id="make"):
                with gr.Row(elem_id="map-workspace"):
                    with gr.Column(scale=2, min_width=340, elem_id="map-controls"):
                        with gr.Tabs(elem_id="studio-tabs", overflow_behavior="wrap"):
                            with gr.Tab("Track", id="track"):
                                song = gr.Audio(label="Song", type="filepath", format=None, sources=["upload"], elem_id="song")
                                with gr.Row(elem_id="youtube-row"):
                                    youtube_link = gr.Textbox(show_label=False, scale=1, min_width=0, max_lines=1,
                                                              placeholder="…or paste a YouTube link", elem_id="youtube-link")
                                    youtube_go = gr.Button("Get the song", scale=0, min_width=0, elem_id="youtube-go")
                                with gr.Row(visible=False, elem_id="song-details") as names:
                                    cover = gr.Image(label="Cover", type="filepath", sources=["upload"],
                                                     height=132, width=132, min_width=132, scale=0, show_label=False,
                                                     buttons=[], placeholder="No cover found · click to pick one",
                                                     elem_id="cover-picker")
                                    with gr.Column(scale=1, min_width=140):
                                        title = gr.Textbox(label="Song title", show_label=False, placeholder="Song title")
                                        artist = gr.Textbox(label="Artist", show_label=False, placeholder="Artist")
                                auto_cover = gr.State(None)
                            with gr.Tab("Analysis", id="analysis"):
                                gr.Markdown("## Song spectrum")
                                with gr.Row():
                                    spectrum_view = gr.Dropdown([("Spectrum + energy", "all"), ("Spectrum", "spectrum"),
                                                                 ("Energy lanes", "energy")], value="all", label="View")
                                    spectrum_start = gr.Number(value=0, minimum=0, label="Start (seconds)")
                                    spectrum_window = gr.Dropdown([("To end", 0), ("15 seconds", 15), ("30 seconds", 30),
                                                                   ("60 seconds", 60)], value=0, label="Window")
                                spectrum_beats = gr.Checkbox(True, label="Show estimated beat grid")
                                analyze = gr.Button("Analyze track", variant="primary", interactive=False)
                                analysis_summary = gr.Markdown()
                                analysis_plot = gr.Plot(label="Song analysis", show_label=False, elem_id="song-analysis")
                                gr.Markdown("The vocal-range lane estimates harmonic energy in a common vocal range. It also includes instruments in that range. Beat marks are an estimate from the source audio.")
                            with gr.Tab("Notes", id="notes"):
                                mode = gr.Radio(["Difficulty", "Stars"], value="Difficulty", show_label=False, elem_id="mode")
                                with gr.Row(elem_id="difficulty-presets") as presets:
                                    preset_buttons = [gr.Button(name, size="sm") for name in DIFFICULTY_PRESETS]
                                diff = gr.CheckboxGroup(list(DIFFS), value=["Expert+"], show_label=False)
                                diff_note = gr.Markdown("Each difficulty's star level is picked by a model from how hard the song "
                                                        "sounds, so different songs get different stars.", elem_classes="hint")
                                song_stars = gr.State(None)
                                with gr.Group(visible=False) as star_box:
                                    stars = [gr.Slider(1, (tokens.N_STARS - 1) * tokens.STAR_STEP, value=v, step=tokens.STAR_STEP,
                                                       label=star_labels(1, v)[0]["label"] if i == 0 else "",
                                                       visible=i == 0) for i, v in enumerate(START_STARS)]
                                    with gr.Row():
                                        more = gr.Button("+ another difficulty", size="sm")
                                        fewer = gr.Button("− remove", size="sm", visible=False)
                                count = gr.State(1)
                                with gr.Accordion("Sampling and objects", open=True):
                                    style = gr.Radio(list(STYLES), value="Auto", label="Mapping style")
                                    with gr.Group() as note_sampling:
                                        note_style = gr.Dropdown([("Model default", "default"), ("Flow", "flow"), ("Variety", "variety")],
                                                                 value="default", label="Note sampling",
                                                                 info="Flow favors easier turns. Variety discourages repeating long patterns.")
                                        with gr.Row():
                                            note_candidates = gr.Slider(1, 4, value=1, step=1, label="Candidates per window",
                                                                        info="More candidates take longer to generate.")
                                            music_fit = gr.Checkbox(False, label="Favor strong audio hits",
                                                                    info="Ranks candidates by how their timing fits the song. Requires 2 or more.")
                                        motif_reuse = gr.Slider(0, 8, value=4, step=0.5, label="Motif reuse",
                                                               info="Reuse note positions and directions when short motifs or longer sections return. Zero turns reuse off.")
                                        timing_style = gr.Dropdown([("Adaptive", "adaptive"), ("Tight grid", "tight")],
                                                                  value="adaptive", label="Note timing",
                                                                  info="Tight uses the rhythm model and snaps nearby hits to eighth-beat subdivisions.")
                                        density = gr.Textbox(label="Target notes per second", placeholder="Automatic")
                                        off_grid = gr.Slider(0, 5, value=0, step=0.5, label="Off-grid timing penalty",
                                                             info="Discourage off-grid hits, such as triplets, where the audio has no clear accent.")
                                    arcs = gr.Radio(AMOUNTS, value="Normal", label="Arcs")
                                    chains = gr.Radio(AMOUNTS, value="Normal", label="Chains")
                                    extras = gr.CheckboxGroup(["Walls", "Bombs", "Lights"], value=["Walls", "Bombs", "Lights"], label="Include")
                                    with gr.Row() as wall_controls:
                                        wall_style = gr.Dropdown([("Auto", "auto"), ("Model walls", "model"),
                                                                  ("Sidestep", "sidestep"), ("Layered", "layered")],
                                                                 value="auto", label="Wall style",
                                                                 info="Auto uses Layered for v4. Sidestep and Layered need v3 or v4.")
                                        wall_rate = gr.Dropdown([("Auto", "auto"), ("Sparse · 6/min", "6"),
                                                                 ("Medium · 12/min", "12"), ("Dense · 20/min", "20")],
                                                                value="auto", label="Wall density",
                                                                info="Placement rules can reduce the actual count.")
                                    replay = gr.Checkbox(False, label="Also make replays",
                                                         info="The player model plays each difficulty and saves a .bsor replay "
                                                              "next to the map zip.")
                                    quick = gr.Checkbox(label="Quick generation", value=False,
                                                        info="Try fewer candidates. The estimated rating may be farther from your target.")
                                    mapping_review = gr.Dropdown([("Download review", "report"), ("Prefer cleaner candidates", "prefer-clean"),
                                                                  ("Off", "off")], value="report", label="Mapping review",
                                                                 info="Check readability and flow. Candidate preference helps when several maps are generated.")
                            with gr.Tab("Lighting", id="lighting"):
                                with gr.Group() as lighting_panel:
                                    scene = gr.Dropdown(list(SCENES), value="Auto", label="Scene")
                                    with gr.Group() as lighting_controls:
                                        lighting_engine = gr.Radio([("Lighting model", "model"), ("Note and audio rules", "rules"),
                                                                    ("Group lighting (GLS)", "gls")],
                                                                   value="model", label="Lightshow engine")
                                        with gr.Group(visible=False) as gls_options:
                                            gls_scene = gr.Dropdown(list(GLS_SCENES), value="Weave", label="GLS environment",
                                                                    info="In Beat Saber, keep the map's environment and enable light effects.")
                                            gls_intensity = gr.Slider(0, 1, value=1, step=0.05, label="GLS intensity")
                                            gls_source = gr.Radio([("Audio + notes", "hybrid"), ("Audio only", "audio"), ("Notes only", "notes")],
                                                                 value="hybrid", label="Color accent source")
                                            gls_motion = gr.Dropdown([(s.title(), s) for s in lights.MOTIONS], value="gentle",
                                                                     label="Environment motion",
                                                                     info="Concert adds staggered fixture banks, fuller drops, and movement through steady sections.")
                                            gls_spins = gr.Checkbox(True, label="Full turns on drops",
                                                                    info="Turns use designated fixtures in guide layouts.")
                                            gls_layout = gr.Radio([("Use guide layouts where available", "guide"),
                                                                   ("Generic", "generic")], value="guide",
                                                                  label="Fixture choreography")
                                            scene_description = gr.Markdown(scene_details("Weave", "guide"))
                                            gls_sync = gr.Radio([("Peak on the hit", "attack"), ("Fade up from the hit", "bloom")],
                                                               value="attack", label="Accent timing")
                                            with gr.Accordion("GLS tuning", open=False):
                                                with gr.Row():
                                                    gls_preset_buttons = [gr.Button(name, size="sm") for name in GLS_PRESETS]
                                                gls_contrast = gr.Slider(0, 1, value=0.4, step=0.05, label="Accent contrast",
                                                                         info="Lower values keep brightness steadier.")
                                                gls_strength = gr.Slider(0, 2, value=1, step=0.1, label="Motion strength")
                                                gls_color_hold = gr.Slider(0, 16, value=lights.DEFAULT_COLOR_HOLD, step=0.1,
                                                                           label="Color hold (seconds)",
                                                                           info="Minimum time before a fixture bank changes color.")
                                                gls_outro_fade = gr.Slider(0.25, 8, value=lights.DEFAULT_OUTRO_FADE, step=0.25,
                                                                           label="Outro fade (seconds)",
                                                                           info="Short clips use a shorter fade to leave room for accents.")
                                                fixture_sweep = gr.Dropdown([("Style default", "auto"), ("In sync", "0"),
                                                                             ("Subtle", "0.05"), ("Wide", "0.17")],
                                                                            value="auto", label="Fixture sweep",
                                                                            info="Stagger each accent across a group. Faster pacing caps the spread.")
                                                gls_cooldown = gr.Slider(4, 30, value=10, step=1, label="Seconds between full turns")
                                                gls_tracks = gr.CheckboxGroup(
                                                    [("Rotation", "rotation"), ("Translation", "translation"), ("Effects", "effects")],
                                                    value=["rotation", "translation", "effects"], label="Motion tracks")
                                        light_style = gr.Dropdown([(s.title(), s) for s in lights.STYLES], value="balanced",
                                                               label="Lighting style")
                                        with gr.Row():
                                            light_pacing = gr.Dropdown([(s.title(), s) for s in lights.PACES],
                                                                        value="calm", label="Light pacing")
                                            light_response = gr.Dropdown([(s.title(), s) for s in lights.RESPONSES],
                                                                         value="balanced", label="Audio response")
                                            light_palette = gr.Dropdown([("Original", "original"), ("Swap red and blue", "swap"),
                                                                         ("Red", "red"), ("Blue", "blue")],
                                                                        value="original", label="Palette")
                                lights_disabled = gr.Markdown("Enable Lights in the Notes tab to configure the lightshow.", visible=False)
                            with gr.Tab("Export", id="export"):
                                with gr.Row():
                                    bpm = gr.Textbox(label="Song BPM", placeholder="detected")
                                    first_ms = gr.Textbox(label="First beat (ms)", placeholder="detected")
                                tempo_engine = gr.Dropdown([("Model with pulse fallback", "auto"), ("Timing model", "model"),
                                                            ("CPU pulse", "pulse")], value="auto", label="Tempo detection",
                                                           info="The CPU pulse detector estimates a constant grid. Manual BPM and first beat override detection.")
                                with gr.Row():
                                    njs = gr.Textbox(label="Note speed (NJS)", placeholder="auto")
                                    seed = gr.Textbox(label="Seed", placeholder="random")
                                reaction_ms = gr.Slider(490, 510, value=500, step=1, label="Reaction time (ms)",
                                                        info="Controls how early notes spawn in v1.5 maps.")
                                with gr.Row():
                                    fmt = gr.Radio(["v2", "v3", "v4"], value="v3", label="Format",
                                                   info="GLS and chains require v3 or v4. V4 stores lightshows separately.")
                                    mapper = gr.Dropdown(mappers, value="Any", label="Map like", visible=len(mappers) > 1)
                                version = gr.Dropdown([f"{v} · {hub.MAP_NOTES[v]}" for v in hub.VERSIONS], value=f"{hub.NEWEST} · "
                                                      f"{hub.MAP_NOTES[hub.NEWEST]}", label="Map model", visible=not ckpt)
                                rhythm = gr.Dropdown(RHYTHM, value=RHYTHM[0], label="Rhythm model", visible=not ckpt)
                    with gr.Column(scale=1, min_width=310, elem_id="map-results"):
                        gr.Markdown("## Map output")
                        settings_summary = gr.HTML(elem_id="settings-summary")
                        go = gr.Button("Generate map", elem_id="go", size="lg", variant="primary")
                        status = gr.HTML('<div class="sum">Add a song and press Generate.</div>', elem_id="status", elem_classes=["status"], padding=True)
                        stop = gr.Button("Stop generation", size="sm", visible=False)
                        out = gr.File(label="Map, replays, and reports", file_count="multiple", height=140, visible=False)
                        last_map = gr.State(None)
                        with gr.Row(visible=False) as result_actions:
                            reuse_seed = gr.Button("Reuse seed", size="sm")
                            open_replay = gr.Button("Open in replay tab", size="sm")
                        with gr.Accordion("BeatSaver upload", open=False, visible=False) as beatsaver_panel:
                            beatsaver_status = gr.Markdown()
                            upload_zip = gr.DownloadButton("Download map ZIP", visible=False)
                            gr.Button("Open BeatSaver upload", link=BEATSAVER_UPLOAD)
            with gr.Tab("Guide", id="guide"):
                gr.HTML("""<section class="studio-guide">
                  <h2>What you can make</h2>
                  <div class="guide-grid">
                    <article><h3>Start with audio</h3><p>Upload a song and inspect its spectrum, estimated beats and percussion in Analysis.</p></article>
                    <article><h3>Set the challenge</h3><p>Build Standard charts from Easy to Expert+. Set stars, note density, jump speed and obstacle styles.</p></article>
                    <article><h3>Shape returning phrases</h3><p>Motif reuse favors earlier note positions and cuts when a similar phrase returns. Flow and Variety change sampling behavior.</p></article>
                    <article><h3>Direct the lightshow</h3><p>Choose a scene and GLS controls for accents, rotation, motion, fixture sweep and the ending fade.</p></article>
                  </div>
                  <h2>How a map is made</h2>
                  <div class="guide-grid">
                    <article><h3>Find the timing</h3><p>The timing model tracks tempo changes. A CPU pulse estimate can provide a constant grid when the model is unavailable.</p></article>
                    <article><h3>Generate and review</h3><p>The sampler applies placement rules while generating notes. Mapping review measures timing, flow and obstacle issues.</p></article>
                    <article><h3>Export and playtest</h3><p>Download v2, v3 or v4 packages, preview generated replays and open the BeatSaver upload form after review.</p></article>
                  </div>
                </section>""")
            with gr.Tab("Replay lab", id="replay"):
                with gr.Row(elem_id="replay-workspace"):
                    with gr.Column(scale=2, elem_id="replay-controls"):
                        map_zip = gr.File(label="Map (.zip)", file_types=[".zip"], type="filepath",
                                          height=240, elem_id="map-zip")
                        play_diffs = gr.CheckboxGroup([], label="Difficulties", visible=False)
                        with gr.Row():
                            height = gr.Slider(1.4, 2.1, value=1.7, step=0.05, label="Player height (m)")
                            play_seed = gr.Textbox(label="Seed", placeholder="0")
                    with gr.Column(scale=1, elem_id="replay-results"):
                        gr.Markdown("## Replay output")
                        play_go = gr.Button("Make replay", elem_id="play", size="lg", variant="primary")
                        play_status = gr.HTML('<div class="sum">Add a map and press Make replay.</div>',
                                              elem_classes=["status"], padding=True)
                        play_out = gr.File(label="Replays (.bsor)", file_count="multiple", height=140, visible=False)
        def resize(n):
            n = max(1, min(MAX_LEVELS, n))
            return [n, *(gr.update(visible=i < n) for i in range(MAX_LEVELS)),
                    gr.update(visible=n < MAX_LEVELS), gr.update(visible=n > 1)]

        def find_cover(t, a, duration=None, picture=None):
            from nebulamapper import artwork
            found = None
            if not picture and t:
                picture, found = artwork.find(t, a, duration)
            if not picture:
                return None, a or found or ""
            path = OUT / "covers" / f"{uuid.uuid4().hex[:10]}.png"
            path.parent.mkdir(parents=True, exist_ok=True)
            try:
                with Image.open(io.BytesIO(picture)) as im:
                    im.convert("RGB").save(path)
            except Exception:
                return None, a or found or ""
            return str(path), a or found or ""

        def song_stars_of(path):
            import librosa
            from nebulamapper import sample, songstars
            y, sr = librosa.load(path, sr=None, mono=True)
            return songstars.stars(*sample.song_mel(y, sr))

        def song_names(path, version):
            if not path:
                return gr.update(visible=False), "", "", None, None, gr.update(choices=diff_choices(None, version)), None
            from nebulamapper import artwork
            with ThreadPoolExecutor(1) as ex:
                found = ex.submit(song_stars_of, path)
                t, a, duration, picture = artwork.song_info(path)
                c, a = find_cover(t, a, duration, picture)
                if not c:
                    from nebulamapper import youtube
                    thumb = youtube.thumbnail(path)
                    if thumb:
                        c, a = find_cover(t, a, picture=thumb)
                        THUMBS.add(c)
                try:
                    by_name = found.result()
                except Exception:
                    by_name = None
            return gr.update(visible=True), t, a, c, c, gr.update(choices=diff_choices(by_name, version)), by_name

        THUMBS = set()

        @functools.lru_cache(64)
        def found_cover(t, a):
            return find_cover(t, a)

        def renamed(t, a, c, auto):
            if c and c != auto:
                return c, auto, a
            new, a = found_cover(t.strip(), a.strip())
            if not new and auto in THUMBS:
                return auto, auto, a
            return new, new, a

        for ev in (youtube_go.click, youtube_link.submit):
            ev(from_youtube, youtube_link, song, concurrency_limit=1)
        song.change(song_names, [song, version], [names, title, artist, cover, auto_cover, diff, song_stars])
        def analyze_song(path, start, window, view, show_beats):
            from nebulamapper.song_analysis import overview
            if not path:
                raise gr.Error("Add a song in the Track tab first.")
            try:
                return overview(path, start or 0, window, view, show_beats)
            except (OSError, ValueError) as error:
                raise gr.Error(str(error)) from error

        analysis_event = analyze.click(analyze_song, [song, spectrum_start, spectrum_window, spectrum_view, spectrum_beats],
                                       [analysis_plot, analysis_summary], api_visibility="private")
        song.change(lambda path: (gr.update(interactive=bool(path)), None, ""), song,
                    [analyze, analysis_plot, analysis_summary], queue=False, cancels=[analysis_event])
        for box in (title, artist):
            box.blur(renamed, [title, artist, cover, auto_cover], [cover, auto_cover, artist])
        mode.change(lambda m: (gr.update(visible=m == "Difficulty"),) * 3 + (gr.update(visible=m == "Stars"),),
                    mode, [diff, diff_note, presets, star_box])
        for button, values in zip(preset_buttons, DIFFICULTY_PRESETS.values()):
            button.click(lambda selected=values: selected, outputs=diff, queue=False, api_visibility="private")
        more.click(lambda n: resize(n + 1), count, [count, *stars, more, fewer])
        fewer.click(lambda n: resize(n - 1), count, [count, *stars, more, fewer])
        for ev in [count.change] + [x.change for x in stars]:
            ev(star_labels, [count, *stars], stars, concurrency_limit=None, show_progress="hidden")
        go.click(make, [song, mode, diff, count, *stars, style, arcs, chains, extras, replay, njs, bpm, first_ms, seed,
                        mapper, fmt, title, artist, cover, version, scene, rhythm, song_stars, quick,
                        lighting_engine, light_response, light_palette, light_style, mapping_review, gls_scene, gls_intensity,
                        light_pacing, gls_motion, gls_spins, gls_layout, gls_contrast, gls_strength, gls_cooldown, gls_tracks,
                        gls_color_hold, gls_source, note_style, note_candidates, music_fit, gls_outro_fade, motif_reuse,
                        fixture_sweep, off_grid, timing_style, gls_sync, wall_style, wall_rate, tempo_engine, density, reaction_ms],
                 [out, status, stop, last_map, result_actions], js=SCROLL)
        summary_inputs = [mode, diff, count, *stars, extras, lighting_engine, gls_scene, gls_motion, fmt, version]
        gr.on([demo.load, *(component.change for component in summary_inputs)],
              map_summary, summary_inputs, settings_summary, queue=False, show_progress="hidden", api_visibility="private")
        stop.click(stop_generation, queue=False, api_visibility="private")
        reuse_seed.click(lambda result: str(result[1]) if result else gr.skip(), last_map, seed, queue=False)
        last_map.change(prepare_beatsaver, last_map, [beatsaver_panel, upload_zip, beatsaver_status],
                        queue=False, show_progress="hidden", api_visibility="private")
        open_replay.click(lambda result: (result[0], gr.Tabs(selected="replay")) if result else (gr.skip(), gr.skip()),
                          last_map, [map_zip, tabs], queue=False)
        version.change(lambda v: gr.update(visible=v.split()[0] == hub.NEWEST), version, rhythm)
        version.change(lambda v: gr.update(visible=v.split()[0] == hub.NEWEST), version, quick)
        version.change(lambda v: gr.update(visible=v.split()[0] == hub.NEWEST), version, reaction_ms)
        version.change(lambda v: gr.update(visible=v.split()[0] == hub.NEWEST), version, note_sampling)
        gr.on([extras.change, version.change],
              lambda parts, v: gr.update(visible="Walls" in parts and v.split()[0] == hub.NEWEST),
              [extras, version], wall_controls, queue=False, show_progress="hidden", api_visibility="private")
        version.change(lambda v: gr.update(visible=v.split()[0] == hub.NEWEST), version, lighting_controls)
        version.change(lambda v: gr.update(visible=v.split()[0] == hub.NEWEST), version, mapping_review)
        def lighting_options(engine, model_version, current_style):
            grouped = engine == "gls" and model_version.split()[0] == hub.NEWEST
            choices = lights.GLS_STYLES if grouped else lights.STYLES
            return (gr.update(visible=not grouped), gr.update(visible=grouped),
                    gr.update(choices=[(s.title(), s) for s in choices],
                              value=current_style if current_style in choices else "balanced"))

        for event in (lighting_engine.change, version.change):
            event(lighting_options, [lighting_engine, version, light_style], [scene, gls_options, light_style], queue=False)
        for event in (gls_scene.change, gls_layout.change):
            event(scene_details, [gls_scene, gls_layout], scene_description, queue=False)
        for button, values in zip(gls_preset_buttons, GLS_PRESETS.values()):
            button.click(lambda selected=values: selected,
                         outputs=[light_pacing, gls_motion, gls_contrast, gls_strength, gls_cooldown,
                                  light_style, gls_spins, gls_color_hold],
                         queue=False, api_visibility="private")
        extras.change(lambda parts: (gr.update(visible="Lights" in parts), gr.update(visible="Lights" not in parts)),
                      extras, [lighting_panel, lights_disabled], queue=False)
        version.change(lambda v: gr.update(visible=v.split()[0] not in NO_CHAINS), version, chains)
        version.change(lambda v: gr.update(choices=["v2", "v3", "v4"] if v.split()[0] == hub.NEWEST else ["v2", "v3"],
                                           value="v2" if v.split()[0] in NO_CHAINS else "v3"), version, fmt)
        version.change(lambda v, b: gr.update(choices=diff_choices(b, v)), [version, song_stars], diff)
        map_zip.change(pick_levels, map_zip, play_diffs)
        play_go.click(play, [map_zip, play_diffs, height, play_seed], [play_out, play_status])
    return demo


def main():
    import torch
    ap = argparse.ArgumentParser()
    ap.add_argument("--version", action="version", version=f"NebulaMapper {__version__}")
    ap.add_argument("--ckpt", help="map model checkpoint (default: the released model, downloaded once)")
    ap.add_argument("--device", default="cuda" if torch.cuda.is_available() else "cpu")
    ap.add_argument("--port", type=int, default=7860)
    ap.add_argument("--host", default="127.0.0.1")
    ap.add_argument("--share", action="store_true", help="also make a public link (on Colab always)")
    args = ap.parse_args()
    theme = gr.themes.Base(primary_hue=gr.themes.colors.blue, secondary_hue=gr.themes.colors.red,
                           neutral_hue=gr.themes.colors.zinc, radius_size=gr.themes.sizes.radius_md,
                           font=[gr.themes.GoogleFont("Inter"), "system-ui", "sans-serif"])
    if str(args.device) == "cpu":
        print(NO_GPU, flush=True)
    demo = build(args.ckpt, args.device)
    share = args.share or "COLAB_RELEASE_TAG" in os.environ
    said = io.StringIO()
    with contextlib.redirect_stdout(said):
        _, local, public = demo.queue(default_concurrency_limit=1).launch(
            server_name=args.host, server_port=args.port, share=share, theme=theme, css=CSS, js=DARK,
            allowed_paths=[str(OUT)], quiet=True, prevent_thread_lock=True)
    if share and not public:
        print(said.getvalue(), end="", flush=True)
    show_link(local, public)
    if not args.ckpt:
        print("loading the models in the background...", flush=True)
        threading.Thread(target=prefetch, args=(args.device,), daemon=True).start()
    demo.block_thread()


if __name__ == "__main__":
    main()
