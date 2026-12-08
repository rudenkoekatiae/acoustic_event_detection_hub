"""Train-only augmentation for event classes.

Each augmented window is built from one real train window of the class:
random time shift, optional small pitch shift, then mixing with a random
train background window at a random SNR. Val and test are never touched,
and background windows only come from train, so nothing leaks between splits.
"""

import random
import warnings
from collections import Counter
from pathlib import Path

import librosa
import numpy as np
import soundfile as sf

from classes import BACKGROUND


def rms(x):
    return np.sqrt(np.mean(x ** 2)) + 1e-10


def time_shift(x, rng, max_shift):
    shift = rng.randint(-max_shift, max_shift)
    out = np.zeros_like(x)
    if shift >= 0:
        out[shift:] = x[:len(x) - shift]
    else:
        out[:shift] = x[-shift:]
    return out


def mix_at_snr(event, background, snr_db):
    scale = rms(event) / (rms(background) * 10 ** (snr_db / 20))
    return event + background * scale


def augment_window(event, background, sr, rng, args):
    # A short event (glass) can be pushed out of the window; keep a shift
    # only if most of the event energy stays inside, else leave it unshifted.
    energy = np.sum(event ** 2)
    x = event
    for _ in range(5):
        shifted = time_shift(event, rng, int(sr * args.aug_max_shift))
        if np.sum(shifted ** 2) >= 0.5 * energy:
            x = shifted
            break
    if args.aug_pitch > 0 and rng.random() < 0.5:
        steps = rng.uniform(-args.aug_pitch, args.aug_pitch)
        # librosa's phase vocoder warns on silent frames; output stays finite
        with warnings.catch_warnings():
            warnings.simplefilter("ignore", RuntimeWarning)
            pitched = librosa.effects.pitch_shift(x, sr = sr, n_steps = steps)
        if np.isfinite(pitched).all():
            x = pitched
    snr = rng.uniform(args.aug_snr_min, args.aug_snr_max)
    return mix_at_snr(x, background, snr), snr


def clear_old(out_dir):
    for old in (out_dir / "train").glob("*/aug_*"):
        old.unlink()


def augment_train(rows, out_dir, args, normalize, write_label_file):
    rng = random.Random(args.seed)
    train = [r for r in rows if r["split"] == "train"]
    background = [r for r in train if r["label"] == BACKGROUND]
    if not background:
        print("augment: no train background windows, skipped")
        return []

    counts = Counter(r["label"] for r in train if r["label"] != BACKGROUND)
    target = args.augment_target or max(counts.values())

    def load(row):
        audio, _ = sf.read(out_dir / row["file"], dtype = "float32")
        return audio

    new_rows = []
    for label, count in sorted(counts.items()):
        sources = [r for r in train if r["label"] == label]
        needed = min(target, count * args.augment_max_factor) - count
        for k in range(max(needed, 0)):
            src = sources[k % len(sources)]
            bg = rng.choice(background)
            audio, snr = augment_window(load(src), load(bg), args.sr, rng, args)
            name = f"aug_{Path(src['file']).stem}_{k:04d}.wav"
            rel = Path("train") / label / name
            wav_path = out_dir / rel
            sf.write(wav_path, normalize(audio, args.peak), args.sr, subtype = "PCM_16")
            if args.deepcraft_labels:
                write_label_file(wav_path, label, args.window)
            new_rows.append({
                **src,
                "file": rel.as_posix(),
                "source": "aug",
                "augment": f"from={Path(src['file']).name};bg={Path(bg['file']).name};snr={snr:.1f}",
            })
        print(f"augment: {label} {count} -> {count + max(needed, 0)}")
    return new_rows


def add_arguments(parser):
    parser.add_argument("--augment", action = "store_true", help = "augment train event classes")
    parser.add_argument("--augment-target", type = int, default = 0,
                        help = "windows per event class after augmentation (default: largest event class)")
    parser.add_argument("--augment-max-factor", type = int, default = 4,
                        help = "at most this many times the real windows of a class")
    parser.add_argument("--aug-snr-min", type = float, default = 0.0)
    parser.add_argument("--aug-snr-max", type = float, default = 20.0)
    parser.add_argument("--aug-max-shift", type = float, default = 0.3, help = "seconds")
    parser.add_argument("--aug-pitch", type = float, default = 1.0, help = "max pitch shift, semitones (0 = off)")
