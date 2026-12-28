"""Install a pinned Eshkol Lite distribution only in the GitHub job's temporary directory."""
from pathlib import Path
from hashlib import sha256
import os
import subprocess
import sys
import tarfile
import zipfile

DIGESTS = {
    "linux-arm64": "2140b4f4bcd53ce9fb40fe41a14f9293b620423e495e8bdb9518903cb9d3277f",
    "linux-x64": "fcbd5352cf0189e146cf0b635065ce364cef0f5bfd9f08d955a645a25efc3e7b",
    "macos-arm64": "63dc32138bb78aeea15d6a2f99bca91dc4235605ee8870d0709ce3d11ecdc1f5",
    "macos-x64": "5b597c41e124dd3af55b2d7e59156122167fa0eafe0b3da3c79974bd724255cd",
    "windows-arm64": "0004b9924efa41c5d5b76742e291adebfb8b964fad299b26392e14f4c0528912",
    "windows-x64": "5f240ce0da51b1a913a9f7f28ea3b46b25ee49dd1c751e5dfb0a537b53b74918"
}

target = sys.argv[1]
folder = Path(os.environ["RUNNER_TEMP"]) / "study-compiler"
folder.mkdir()
suffix = ".zip" if target.startswith("windows-") else ".tar.gz"
name = f"eshkol-v1.4.0-connection-{target}-lite{suffix}"
archive = folder / name
url = f"https://github.com/tsotchke/eshkol/releases/download/v1.4.0-connection/{name}"
subprocess.run(["curl", "-fsSL", "--retry", "4", "--retry-all-errors", "--connect-timeout", "20",
                "--max-time", "250", url, "-o", str(archive)], check=True, timeout=610)
if sha256(archive.read_bytes()).hexdigest() != DIGESTS[target]:
    raise ValueError(f"unexpected bytes for {name}")
if suffix == ".zip":
    with zipfile.ZipFile(archive) as z:
        z.extractall(folder)
else:
    with tarfile.open(archive) as z:
        z.extractall(folder, filter="data")
runners = list(folder.rglob("bin/eshkol-run.exe" if target.startswith("windows-") else "bin/eshkol-run"))
if len(runners) != 1:
    raise ValueError("expected one native compiler")
runner = runners[0]
subprocess.run([str(runner), "--version"], check=True)
with open(os.environ["GITHUB_PATH"], "a", encoding="utf-8") as stream:
    print(runner.parent, file=stream)
with open(os.environ["GITHUB_ENV"], "a", encoding="utf-8") as stream:
    print(f"ESHKOL_HOME={runner.parent.parent}", file=stream)
    print(f"ESHKOL_PREFIX={runner.parent.parent}", file=stream)
