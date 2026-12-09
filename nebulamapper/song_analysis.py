"""CPU song analysis for the Studio."""

import numpy as np


def overview(path, start=0, window=0, view="all", show_beats=True):
    import librosa
    from matplotlib.figure import Figure
    from matplotlib.colors import LinearSegmentedColormap
    from matplotlib.ticker import FuncFormatter

    y, sr = librosa.load(path, sr=16000, mono=True)
    if len(y) < 256 or not np.any(y):
        raise ValueError("Choose a track with audible audio.")
    hop = 256
    spectrum = np.abs(librosa.stft(y, n_fft=1024, hop_length=hop))
    harmonic, percussion = librosa.decompose.hpss(spectrum)
    times = librosa.frames_to_time(np.arange(spectrum.shape[1]), sr=sr, hop_length=hop)
    freqs = librosa.fft_frequencies(sr=sr, n_fft=1024)
    onset = librosa.onset.onset_strength(y=y, sr=sr, hop_length=hop)
    bpm, beat_frames = librosa.beat.beat_track(onset_envelope=onset, sr=sr, hop_length=hop)
    beats = librosa.frames_to_time(beat_frames, sr=sr, hop_length=hop)
    duration = len(y) / sr
    if not np.isfinite(start) or start < 0 or start >= duration:
        raise ValueError(f"Choose a start time between 0 and {duration:.1f} seconds.")
    stop = min(duration, start + window) if window else duration

    def band(data, low, high):
        return np.sqrt(np.mean(data[(freqs >= low) & (freqs < high)] ** 2, axis=0))

    lanes = (
        ("Bass · 30–180 Hz", band(spectrum, 30, 180), "#79dced"),
        ("Drums / percussive", band(percussion, 30, 7500), "#ffc271"),
        ("Harmonic instruments", band(harmonic, 100, 7500), "#b4a4ff"),
        ("Vocal range · harmonic estimate", band(harmonic, 180, 3200), "#f6a7cb"),
        ("Attacks / beat strength", onset, "#8be2b8"),
    )
    heights = ([3] if view != "energy" else []) + ([1] * len(lanes) if view != "spectrum" else [])
    fig = Figure(figsize=(12, 3.1 if view == "spectrum" else (6.7 if view == "all" else 4.6)),
                 facecolor="#0d1520", layout="constrained")
    axes = fig.subplots(len(heights), 1, sharex=True, squeeze=False, gridspec_kw={"height_ratios": heights})[:, 0]
    visible_beats = beats[(beats >= start) & (beats <= stop)]
    for ax in axes:
        ax.set_facecolor("#141f2e")
        ax.tick_params(colors="#b9c8d5", labelsize=9, length=0, pad=7)
        ax.grid(axis="x", color="#a7c8dc", alpha=.11, linewidth=.6)
        for spine in ax.spines.values():
            spine.set_color("#304455")
    if view != "energy":
        visible = np.flatnonzero((times >= start - hop / sr) & (times <= stop + hop / sr))
        stride = max(1, int(np.ceil(len(visible) / 1400)))
        frames = visible[::stride]
        magnitude = librosa.amplitude_to_db(spectrum[1:, frames], ref=float(spectrum.max()))
        palette = LinearSegmentedColormap.from_list("nebula", ("#121b2a", "#22546c", "#38ada9", "#f1d986"))
        heat = axes[0].pcolormesh(times[frames], freqs[1:], magnitude, cmap=palette, vmin=-62, vmax=0,
                                 shading="auto", rasterized=True)
        axes[0].set(yscale="log", ylim=(30, 8000), yticks=[50, 100, 500, 1000, 5000])
        axes[0].yaxis.set_major_formatter(FuncFormatter(lambda hz, _: f"{hz / 1000:g}k" if hz >= 1000 else f"{hz:g}"))
        axes[0].set_ylabel("Hz", color="#d7e4ed")
        axes[0].set_title("SPECTROGRAM", color="#f3f7fa", loc="left", fontsize=10, fontweight="bold")
        if view == "spectrum":
            legend = fig.colorbar(heat, ax=axes[0])
            legend.set_label("Relative level (dB)", color="#d7e4ed")
            legend.ax.tick_params(colors="#b9c8d5")
    energy_axes = axes if view == "energy" else axes[1:]
    for ax, (label, values, color) in zip(energy_axes, lanes):
        scale = max(float(np.percentile(values, 98)), 1e-9)
        x = times[:len(values)]
        trace = np.clip(values / scale, 0, 1.25)
        ax.fill_between(x, trace, color=color, alpha=.24)
        ax.plot(x, trace, color=color, linewidth=.75)
        ax.set_ylabel(label.partition(" · ")[0], color=color, rotation=0, ha="right", va="center", fontsize=9)
        ax.set(yticks=[], ylim=(0, 1.3))
    if show_beats:
        stride = max(1, int(np.ceil(len(visible_beats) / 180)))
        for ax in axes:
            ax.vlines(visible_beats[::stride], 0, 1, transform=ax.get_xaxis_transform(),
                      color="#d9edff", linewidth=.55, alpha=.25)
    axes[-1].set(xlim=(start, stop))
    axes[-1].xaxis.set_major_formatter(FuncFormatter(lambda seconds, _: f"{int(seconds)//60}:{seconds % 60:04.1f}"))
    axes[-1].set_xlabel("Song time · estimated beat grid" if show_beats else "Song time", color="#d7e4ed")
    tempo = float(np.asarray(bpm).reshape(-1)[0])
    summary = f"**{duration:.1f} s track** · {len(beats)} estimated beats"
    if tempo > 0:
        summary += f" · {tempo:.1f} BPM estimated"
    if start or window:
        summary += f" · viewing {start:.1f}–{stop:.1f} s"
    return fig, summary
