import argparse
import io
import zipfile
from pathlib import Path

import requests

ESC50_URL = "https://github.com/karoldvl/ESC-50/archive/refs/heads/master.zip"


def main():
    parser = argparse.ArgumentParser(description = "Download and unpack ESC-50")
    parser.add_argument("--out", type = Path, default = Path("data/raw"))
    args = parser.parse_args()

    target = args.out / "ESC-50-master"
    if (target / "meta" / "esc50.csv").exists():
        print(f"ESC-50 already present: {target}")
        return

    args.out.mkdir(parents = True, exist_ok = True)
    print(f"Downloading {ESC50_URL}")
    response = requests.get(ESC50_URL, timeout = 600)
    response.raise_for_status()
    with zipfile.ZipFile(io.BytesIO(response.content)) as archive:
        archive.extractall(args.out)
    print(f"ESC-50 unpacked to {target}")


if __name__ == "__main__":
    main()
