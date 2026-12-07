"""CPU song analysis for the Studio."""

import numpy as np


def overview(path):
    import librosa
    from matplotlib.figure import Figure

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

    def band(data, low, high):
        return np.sqrt(np.mean(data[(freqs >= low) & (freqs < high)] ** 2, axis=0))

    lanes = (
        ("Bass · 30–180 Hz", band(spectrum, 30, 180), "#79dced"),
        ("Drums / percussive", band(percussion, 30, 7500), "#ffc271"),
        ("Harmonic instruments", band(harmonic, 100, 7500), "#b4a4ff"),
        ("Vocal range · harmonic estimate", band(harmonic, 180, 3200), "#f6a7cb"),
        ("Attacks / beat strength", onset, "#8be2b8"),
    )
    fig = Figure(figsize=(12, 7.2), facecolor="#101821", layout="constrained")
    axes = fig.subplots(6, 1, sharex=True, gridspec_kw={"height_ratios": (2.8, 1, 1, 1, 1, 1)})
    for ax in axes:
        ax.set_facecolor("#162330")
        ax.tick_params(colors="#b9c8d5", labelsize=8)
        for spine in ax.spines.values():
            spine.set_color("#304455")
    stride = max(1, int(np.ceil(len(times) / 1400)))
    magnitude = librosa.amplitude_to_db(spectrum[1:, ::stride], ref=np.max)
    axes[0].pcolormesh(times[::stride], freqs[1:], magnitude, cmap="magma", vmin=-65, vmax=0, shading="auto",
                       rasterized=True)
    axes[0].set(yscale="log", ylim=(30, 8000))
    axes[0].set_ylabel("Frequency (Hz)", color="#d7e4ed")
    for ax, (label, values, color) in zip(axes[1:], lanes):
        scale = max(float(np.percentile(values, 98)), 1e-9)
        x = times[:len(values)]
        ax.fill_between(x, np.clip(values / scale, 0, 1.25), color=color, alpha=0.78)
        ax.text(.012, .76, label, transform=ax.transAxes, color="#f3f7fa", fontsize=9,
                bbox={"facecolor": "#101821", "edgecolor": "none", "alpha": .9, "pad": 2})
        ax.set(yticks=[], ylim=(0, 1.3))
    axes[-1].vlines(beats, 0, 1.25, color="#f8fafc", linewidth=.6, alpha=.55)
    axes[-1].set(xlim=(0, len(y) / sr))
    axes[-1].set_xlabel("Time (seconds) · vertical marks are estimated beats", color="#d7e4ed")
    tempo = float(np.asarray(bpm).reshape(-1)[0])
    summary = f"{len(y) / sr:.1f} seconds · {len(beats)} estimated beats"
    if tempo > 0:
        summary += f" · {tempo:.1f} BPM estimated"
    return fig, summary
