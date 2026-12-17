"""All image formation takes place in Mitsuba 3. Run from this directory."""

from pathlib import Path
import argparse
import tempfile
import subprocess
import sys

SOURCE = Path(__file__).resolve().parent


def run(script, *args):
    subprocess.run(
        [sys.executable, str(SOURCE / (script + ".py")), *map(str, args)], check=True
    )


def photo(kind, dest, work):
    mode = "aim" if kind == "lit" else "loss"
    fast = kind == "draft"
    full = kind == "master"
    run(
        "irradiance",
        "-w",
        1416 if fast else 4092,
        "--samples",
        60 if fast else 816,
        "--power",
        481,
        "--tint",
        1.64,
        "--sigma",
        0.66 if fast else 0.92,
        "--mode",
        mode,
        "--out",
        work / "wall",
        "--mist",
        702 if fast else 2340,
        "--strata",
        1,
        "--height",
        0.215,
        "--density",
        0.92,
    )
    run(
        "footlight",
        "-w",
        1040 if fast else 2220,
        "--steps",
        24 if fast else 226,
        "--sigma",
        0.8 if fast else 1.23,
        "--top",
        225,
        "--back",
        46,
        "--mode",
        mode,
        "--out",
        work / "floor",
    )
    run(
        "photograph",
        "--wall",
        work / "wall.exr",
        "--mist",
        work / "wall_mist.exr",
        "--mode",
        mode,
        "--floor",
        work / "floor.exr",
        "--out",
        dest,
        "-w",
        3072 if full else 720 if fast else 990,
        "--upper",
        12 if full else 8,
        "-s",
        384 if full else 80 if fast else 208,
        "--filter",
        0.43,
        "--key",
        130,
        "--soft",
        0.52,
        "--air",
        1.26,
        "--ev",
        -0.08,
        "--fg",
        4.85,
        "--wg",
        1.08,
        *(["--bits", "16", "--exr"] if full else []),
    )


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("kind", choices=["draft", "preview", "lit", "detail", "master"])
    p.add_argument("--out", type=Path, help="Path without extension")
    p.add_argument("--cache", type=Path)
    a = p.parse_args()
    dest = a.out or Path(a.kind)
    dest.parent.mkdir(parents=True, exist_ok=True)
    if a.kind == "detail":
        run(
            "detail",
            "--out",
            dest,
            "-w",
            1032,
            "-s",
            360,
            "--height",
            0.37,
            "--angle",
            -0.245,
        )
    elif a.cache:
        a.cache.mkdir(exist_ok=True, parents=True)
        photo(a.kind, dest, a.cache)
    else:
        with tempfile.TemporaryDirectory(prefix="liang-relief-") as temp:
            photo(a.kind, dest, Path(temp))
