import argparse
import random
from collections import Counter
from pathlib import Path

import librosa
import numpy as np
import pandas as pd
import soundfile as sf

import augment
from classes import BACKGROUND, TARGET_CLASSES, esc50_label, esc50_split, us8k_label, us8k_split

LABEL_HEADER = "Time(Seconds),Length(Seconds),Label(string),Confidence(double),Comment(string)\n"


def esc50_items(root):
    meta = pd.read_csv(root / "meta" / "esc50.csv")
    for row in meta.itertuples():
        yield {
            "path": root / "audio" / row.filename,
            "source": "esc50",
            "category": row.category,
            "label": esc50_label(row.category),
            "split": esc50_split(row.fold),
        }


def us8k_items(root):
    meta = pd.read_csv(root / "metadata" / "UrbanSound8K.csv").rename(columns = {"class": "category"})
    for row in meta.itertuples():
        yield {
            "path": root / "audio" / f"fold{row.fold}" / row.slice_file_name,
            "source": "us8k",
            "category": row.category,
            "label": us8k_label(row.category),
            "split": us8k_split(row.fold),
        }


def windows(audio, sr, window_s, hop_s):
    win = int(sr * window_s)
    hop = int(sr * hop_s)
    if len(audio) < win:
        audio = np.pad(audio, (0, win - len(audio)))
    for start in range(0, len(audio) - win + 1, hop):
        yield start / sr, audio[start:start + win]


def rms_db(chunk):
    return 20 * np.log10(np.sqrt(np.mean(chunk ** 2)) + 1e-10)


def normalize(chunk, peak):
    max_abs = np.max(np.abs(chunk))
    if max_abs < 1e-6:
        return chunk
    return chunk * (peak / max_abs)


def write_label_file(wav_path, label, length_s):
    with open(wav_path.with_suffix(".label"), "w", newline = "\n") as f:
        f.write(LABEL_HEADER)
        f.write(f"0,{length_s},{label},1,\n")


def process(items, out_dir, args):
    rows = []
    for item in items:
        if not item["path"].exists():
            print(f"missing: {item['path']}")
            continue
        audio, _ = librosa.load(item["path"], sr = args.sr, mono = True)
        stem = item["path"].stem
        for idx, (offset, chunk) in enumerate(windows(audio, args.sr, args.window, args.hop)):
            if item["label"] != BACKGROUND and rms_db(chunk) < args.silence_db:
                continue
            name = f"{item['source']}_{stem}_{idx:02d}.wav"
            rel = Path(item["split"]) / item["label"] / name
            wav_path = out_dir / rel
            wav_path.parent.mkdir(parents = True, exist_ok = True)
            sf.write(wav_path, normalize(chunk, args.peak), args.sr, subtype = "PCM_16")
            if args.deepcraft_labels:
                write_label_file(wav_path, item["label"], args.window)
            rows.append({
                "file": rel.as_posix(),
                "label": item["label"],
                "split": item["split"],
                "source": item["source"],
                "category": item["category"],
                "origin": item["path"].name,
                "offset_s": round(offset, 3),
            })
    return rows


def balance_background(items, ratio, seed):
    events = [i for i in items if i["label"] != BACKGROUND]
    background = [i for i in items if i["label"] == BACKGROUND]
    rng = random.Random(seed)
    kept = []
    for split in ("train", "val", "test"):
        split_bg = [i for i in background if i["split"] == split]
        limit = ratio * sum(1 for i in events if i["split"] == split)
        rng.shuffle(split_bg)
        kept.extend(split_bg[:limit])
    return events + kept


def main():
    parser = argparse.ArgumentParser(description = "Prepare ESC-50 and UrbanSound8K for DEEPCRAFT Studio")
    parser.add_argument("--esc50", type = Path, help = "path to ESC-50-master")
    parser.add_argument("--us8k", type = Path, help = "path to UrbanSound8K")
    parser.add_argument("--out", type = Path, default = Path("data/processed"))
    parser.add_argument("--sr", type = int, default = 16000)
    parser.add_argument("--window", type = float, default = 1.0)
    parser.add_argument("--hop", type = float, default = 0.5)
    parser.add_argument("--silence-db", type = float, default = -45.0)
    parser.add_argument("--peak", type = float, default = 0.9)
    parser.add_argument("--background-ratio", type = int, default = 2)
    parser.add_argument("--seed", type = int, default = 42)
    parser.add_argument("--no-deepcraft-labels", dest = "deepcraft_labels", action = "store_false")
    augment.add_arguments(parser)
    args = parser.parse_args()

    if args.esc50 is None and args.us8k is None:
        parser.error("pass --esc50 and/or --us8k")

    items = []
    if args.esc50:
        items.extend(esc50_items(args.esc50))
    if args.us8k:
        items.extend(us8k_items(args.us8k))

    items = balance_background(items, args.background_ratio, args.seed)
    print(f"source clips: {len(items)}")

    args.out.mkdir(parents = True, exist_ok = True)
    augment.clear_old(args.out)
    rows = process(items, args.out, args)
    if args.augment:
        rows += augment.augment_train(rows, args.out, args, normalize, write_label_file)
    manifest = pd.DataFrame(rows)
    manifest.to_csv(args.out / "manifest.csv", index = False)

    counts = Counter((r["split"], r["label"]) for r in rows)
    print(f"windows: {len(rows)}")
    for split in ("train", "val", "test"):
        line = ", ".join(f"{c}={counts.get((split, c), 0)}" for c in TARGET_CLASSES)
        print(f"  {split}: {line}")
    print(f"manifest: {args.out / 'manifest.csv'}")


if __name__ == "__main__":
    main()
