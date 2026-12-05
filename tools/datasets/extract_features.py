import argparse
from pathlib import Path

import librosa
import numpy as np
import pandas as pd

from classes import TARGET_CLASSES


def features(audio, sr, n_fft, hop, n_mels, n_mfcc):
    mel = librosa.feature.melspectrogram(y = audio, sr = sr, n_fft = n_fft, hop_length = hop, n_mels = n_mels)
    log_mel = librosa.power_to_db(mel, ref = np.max)
    mfcc = librosa.feature.mfcc(S = log_mel, n_mfcc = n_mfcc)
    return log_mel.astype(np.float32), mfcc.astype(np.float32)


def main():
    parser = argparse.ArgumentParser(description = "Compute log-mel spectrograms and MFCC for processed windows")
    parser.add_argument("--data", type = Path, default = Path("data/processed"))
    parser.add_argument("--out", type = Path, default = Path("data/features.npz"))
    parser.add_argument("--sr", type = int, default = 16000)
    parser.add_argument("--n-fft", type = int, default = 512)
    parser.add_argument("--hop", type = int, default = 256)
    parser.add_argument("--n-mels", type = int, default = 40)
    parser.add_argument("--n-mfcc", type = int, default = 13)
    args = parser.parse_args()

    manifest = pd.read_csv(args.data / "manifest.csv")
    mels, mfccs = [], []
    for rel in manifest["file"]:
        audio, _ = librosa.load(args.data / rel, sr = args.sr, mono = True)
        log_mel, mfcc = features(audio, args.sr, args.n_fft, args.hop, args.n_mels, args.n_mfcc)
        mels.append(log_mel)
        mfccs.append(mfcc)

    labels = np.array([TARGET_CLASSES.index(l) for l in manifest["label"]], dtype = np.int64)
    args.out.parent.mkdir(parents = True, exist_ok = True)
    np.savez_compressed(
        args.out,
        log_mel = np.stack(mels),
        mfcc = np.stack(mfccs),
        y = labels,
        split = manifest["split"].to_numpy(dtype = str),
        classes = np.array(TARGET_CLASSES),
    )
    print(f"saved {len(labels)} samples to {args.out}")
    print(f"log_mel shape: {np.stack(mels).shape}, mfcc shape: {np.stack(mfccs).shape}")


if __name__ == "__main__":
    main()
