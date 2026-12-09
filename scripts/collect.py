"""Download the exact source revisions and check raw content before replacing files."""
import argparse
import gzip
import hashlib
import json
from pathlib import Path
from urllib.request import urlopen

RAW = Path("data/raw")
UD = "https://raw.githubusercontent.com/UniversalDependencies"
KRCS = "https://raw.githubusercontent.com/madrugado/KRCS/9f4fea488bd85490c23ba33ebecc9362d901a21e"
WIKI = "kaz_wikipedia_2021_30K.tar.gz"
SOURCES = {
    "KRCS.csv": f"{KRCS}/KRCS.csv",
    "KRCS.LICENSE": f"{KRCS}/LICENSE",
    "kk.conllu.gz": f"{UD}/UD_Kazakh-KTB/r2.17/kk_ktb-ud-test.conllu",
    "KTB.LICENSE": f"{UD}/UD_Kazakh-KTB/r2.17/LICENSE.txt",
    "SynTagRus.LICENSE": f"{UD}/UD_Russian-SynTagRus/r2.17/LICENSE.txt",
    WIKI: f"https://downloads.wortschatz-leipzig.de/corpora/{WIKI}",
}
for label, part in (("ru", "a"), ("ru-b", "b"), ("ru-c", "c")):
    SOURCES[label + ".conllu.gz"] = f"{UD}/UD_Russian-SynTagRus/r2.17/ru_syntagrus-ud-train-{part}.conllu"


def hash_bytes(data):
    return hashlib.sha256(data).hexdigest()


def collect(check_only=False):
    RAW.mkdir(parents=True, exist_ok=True)
    checksums = json.loads(Path("data/source_sha256.json").read_text())
    for name, url in SOURCES.items():
        path = RAW / name
        compress = name.endswith(".conllu.gz")
        if path.is_file():
            content = path.read_bytes()
            original = gzip.decompress(content) if compress else content
            if hash_bytes(original) == checksums[name]:
                print("Verified", path)
                continue
        if check_only:
            raise ValueError(f"Open data missing or changed: {path}")
        with urlopen(url, timeout=120) as response:
            original = response.read()
        if hash_bytes(original) != checksums[name]:
            raise ValueError(f"Upstream content changed: {url}")
        payload = gzip.compress(original, mtime=0) if compress else original
        temp = path.with_suffix(path.suffix + ".part")
        temp.write_bytes(payload)
        temp.replace(path)
        print("Downloaded", path)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="Verify local raw data without networking")
    collect(parser.parse_args().check)
