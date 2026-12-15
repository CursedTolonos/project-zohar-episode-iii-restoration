"""Builds the Episode III restoration from the user's own US and Japanese discs."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import restore
import title as title_mark

here = Path(__file__).resolve().parent
suffix = ".exe" if os.name == "nt" else ""
VERSION = "1.1.0"

MOVIES = ["s060300", "s060700", "s072900", "s073120", "s081600", "s094600",
          "s094820", "s095200", "s100010", "s100120"]
EVENTS = [f"evt/{name}.{kind}" for name, kinds in (
    ("s071610", "pv"), ("s071620", "pv"), ("s071800", "p"), ("s072000", "p"), ("s072100", "p"),
    ("s072600", "pv"), ("s072800", "pv"), ("s073100", "pv"), ("s080600", "pv"), ("s092300", "pv"))
    for kind in ("xe" + k for k in kinds)]
SCENERY = ([f"mdl/map/cf/E3_{m}.map" for m in ("HOS03", "HOS07", "HOS08", "HOS14", "HOS16", "DYU02", "DYU03",
                                                 "DYU04", "DYU05", "DYU06", "DYU11", "KYO06")] +
           ["mdl/map/bat/KYO_B02.map"] +
           [f"mdl/obj/E3obj{n}.chr" for n in (136, 298, 299, 300, 301, 302)] +
           [f"jpg/mcimg_{n}.jpg" for n in (7255, 7270, 8745, 8755, 8840)] +
           ["ef/map/ef9140.esp"])
PARTS = {
    "movies": "Japanese movie pictures",
    "events": "Japanese event scenes",
    "scenery": "original blood and scenery in places",
}
EFFECTS = ["s072900", "s095200", "s093500"]   # movies whose sound gets Japanese effects

toolnames = ("zconv" + suffix, "zmod" + suffix)
tool_label = "Folder containing " + " and ".join(toolnames)
PACKS = ("main.zpk", "disc1.zpk", "disc2.zpk")
RELEASES = {"us": ("US", "SLUS-21389 and SLUS-21417"), "jp": ("Japanese", "SLPS-25640 and SLPS-25641")}


def digest(data):
    return hashlib.sha256(data).hexdigest()


def find_tools(folder):
    dirs = [folder, folder / "bin", folder / "Contents/MacOS", folder / "Contents/Resources"]
    if sys.platform == "darwin":
        dirs.extend(sorted(folder.glob("*.app/Contents/MacOS")))
    for d in dirs:
        pair = tuple(d / name for name in toolnames)
        if all(p.is_file() for p in pair):
            if not all(os.access(p, os.X_OK) for p in pair):
                raise ValueError(f"Check executable permissions on the tools in {d}")
            return pair
    raise ValueError("Choose the " + tool_label[0].lower() + tool_label[1:])


def environment():
    env = os.environ.copy()
    if getattr(sys, "frozen", False) and sys.platform.startswith("linux"):
        env.pop("LD_LIBRARY_PATH", None)
        if "LD_LIBRARY_PATH_ORIG" in env:
            env["LD_LIBRARY_PATH"] = env["LD_LIBRARY_PATH_ORIG"]
    return env


def game_copy(paths, region):
    """What the user chose for one game: the folder of a converted copy, or its two disc images."""
    name, serials = RELEASES[region]
    paths = [Path(p).expanduser().resolve() for p in paths]
    for path in paths:
        if not path.exists():
            raise ValueError(f"Missing {name} game file: {path}")
    if len(paths) == 1:
        folder = paths[0] if paths[0].is_dir() else paths[0].parent
        if paths[0].is_dir() or paths[0].suffix.lower() == ".zpk":
            if all((folder / p).is_file() for p in PACKS):
                return folder, []
            if paths[0].suffix.lower() == ".zpk" or any((folder / p).is_file() for p in PACKS):
                raise ValueError(f"The converted {name} game needs main.zpk, disc1.zpk and disc2.zpk in one folder: {folder}")
            paths = sorted(p for p in folder.iterdir() if p.suffix.lower() == ".iso")
    if len(paths) != 2 or any(p.suffix.lower() != ".iso" for p in paths) or paths[0].samefile(paths[1]):
        raise ValueError(f"Choose both {name} disc images ({serials}) or the folder of the converted game.")
    return None, paths


def build(argv=None, report=lambda message, fraction=None: None):
    parser = argparse.ArgumentParser(description=__doc__, epilog="Created by CursedTolonos")
    parser.add_argument("--tools", required=True, help="folder with zconv and zmod")
    parser.add_argument("--us", required=True, nargs="+", help="the two US disc images, or the folder of the converted game")
    parser.add_argument("--jp", required=True, nargs="+", help="the two Japanese disc images, or the folder of the converted game")
    parser.add_argument("--output", default="episode3-restoration.zpk")
    parser.add_argument("--original-audio", action="store_true", help="keep the untouched US sound in every movie")
    parser.add_argument("--no-title-mark", action="store_true", help="leave the title screen as it is")
    for name in PARTS:
        parser.add_argument("--skip-" + name, action="store_true", help="leave out: " + PARTS[name])
    parser.add_argument("--write-checks", action="store_true", help=argparse.SUPPRESS)
    args = parser.parse_args(argv)
    conv, mod = find_tools(Path(args.tools).expanduser().resolve())
    parts = [p for p in PARTS if not getattr(args, "skip_" + p)]
    effects = not args.original_audio
    mark = not args.no_title_mark
    if not parts and not effects:
        raise ValueError("Select at least one restoration option.")
    output = Path(args.output).expanduser().resolve()
    if output.suffix.lower() != ".zpk":
        raise ValueError("Output must end in .zpk")
    if output.exists():
        raise ValueError(f"{output} already exists. Move it before building again.")
    copies = {region: game_copy(getattr(args, region), region) for region in RELEASES}
    if copies["us"] == copies["jp"]:
        raise ValueError("Choose two different game copies, one US and one Japanese.")
    output.parent.mkdir(parents=True, exist_ok=True)
    checkfile = here / "checks.json"
    checks = {} if args.write_checks else json.loads(checkfile.read_text())

    def run(*cmd):
        done = subprocess.run([str(c) for c in cmd], capture_output=True, text=True, encoding="utf8", errors="replace",
                              stdin=subprocess.DEVNULL, env=environment(),
                              creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        if done.returncode:
            raise ValueError(f"{Path(cmd[0]).stem} {cmd[1]} failed. " + (done.stdout + done.stderr)[-800:])
        return done.stdout

    # Every disc is identified before the first long conversion.
    for region, (folder, discs) in copies.items():
        name, serials = RELEASES[region]
        found = set()
        for disc in discs:
            report(f"Checking {disc.name}")
            for line in run(conv, "identify", disc).splitlines():
                if line.startswith("release:"):
                    found.add(line.split()[1])
        if discs and found != set(serials.split(" and ")):
            raise ValueError(f"These are not the two {name} discs ({serials}). Found: {', '.join(sorted(found)) or 'nothing known'}.")

    movies = sorted(set(MOVIES if "movies" in parts else []) | set(EFFECTS if effects else []))
    files = (EVENTS if "events" in parts else []) + (SCENERY if "scenery" in parts else [])
    discs = sum(len(c[1]) for c in copies.values())
    total, done = 6 * discs + len(movies) + 2, 0      # a conversion takes about as long as six movies
    with tempfile.TemporaryDirectory(dir=output.parent) as temp:
        root = Path(temp)
        packs = {}
        for region, (folder, images) in copies.items():
            packs[region] = folder or root / (region + "-data")
            for number, disc in enumerate(images, 1):
                report(f"Converting {RELEASES[region][0]} disc {number} of 2. This can take several minutes.", done / total)
                run(conv, "convert", disc, packs[region])
                done += 6

        def known(region, key, data):
            """Compares one file of a game copy with its known hash."""
            found, hashes = digest(data), checks.setdefault(key, {})
            if args.write_checks:
                hashes[region] = found
            elif hashes.get(region) != found:
                raise ValueError(f"Wrong or unsupported {RELEASES[region][0]} edition at {key}")
            return data

        def extract(region, keys):
            """The original bytes of game files, checked against their known hashes."""
            out = root / region
            run(mod, "extract", out, *keys, "--raw", "--game", "x3", "--pack", packs[region] / "main.zpk",
                "--data-dir", root / "empty", "--quiet")
            data = {}
            for key in keys:
                path = out / "files" / key
                if not path.is_file():
                    raise ValueError(f"{RELEASES[region][0]} game has no {key}")
                data[key] = known(region, key, path.read_bytes())
            shutil.rmtree(out)
            return data

        tree = root / "mod"
        (tree / "files").mkdir(parents=True)
        chosen = [PARTS[p] for p in parts] + (["Japanese sound effects in three movies"] if effects else [])
        (tree / "mod.toml").write_text((here / "mod.toml").read_text(encoding="utf8").replace(
            "@PARTS@", "Restores " + (", ".join(chosen[:-1]) + " and " if len(chosen) > 1 else "") + chosen[-1] +
            ". English voices and subtitles stay enabled." +
            (" The title screen shows a Restored mark under the logo." if mark else "")), encoding="utf8")

        def save(key, data):
            dest = tree / "files" / key
            dest.parent.mkdir(parents=True, exist_ok=True)
            dest.write_bytes(data)

        if mark:
            report("Marking the title screen", done / total)
            save(title_mark.KEY, title_mark.marked(extract("us", [title_mark.KEY])[title_mark.KEY]))
        if files:
            report("Restoring event scenes and places", done / total)
            extract("us", files)
            for key, data in extract("jp", files).items():
                save(key, data)
        done += 1
        for name in movies:
            key = f"mov/{name}.sfd"
            report(f"Restoring movie {name}", done / total)
            us = extract("us", [key])[key]
            jp = extract("jp", [key])[key]
            sound, us_video, pictures = restore.streams(us)
            movie = restore.japanese_picture(us, jp) if name in MOVIES and "movies" in parts else us
            if effects and name in EFFECTS:
                jp_sound = restore.streams(jp)[0]
                if name == "s072900":
                    new, windows = restore.hospital(sound, jp_sound)
                else:
                    new, windows = restore.crossfade(sound, jp_sound, *restore.CROSSFADES[name])
                if not restore.same_outside(sound, new, windows):
                    raise ValueError(f"Sound check failed in {name}")
                movie = restore.with_sound(movie, new)
            got, video, count = restore.streams(movie)
            if count != pictures or video not in (us_video, restore.streams(jp)[1]):
                raise ValueError(f"Picture check failed in {name}")
            save(key, movie)
            done += 1
        report("Packing and checking the mod", done / total)
        result = root / "episode3-restoration.zpk"
        run(mod, "pack", tree, result, "--game", "x3")
        run(mod, "check", result, "--game", "x3", "--pack", packs["us"] / "main.zpk", "--data-dir", root / "empty")
        if args.write_checks:
            checkfile.write_text(json.dumps(checks, indent=1, sort_keys=True) + "\n")
        if output.exists():
            raise ValueError(f"{output} appeared during the build. Choose a new filename.")
        result.rename(output)
    return output


def command_line(argv=None):
    print("Episode III Restoration Builder by CursedTolonos", flush=True)
    last = None

    def report(message, fraction=None):
        nonlocal last
        if message != last:
            print(message, flush=True)
        last = message
    try:
        print("Ready:", build(argv, report))
    except (OSError, ValueError, subprocess.CalledProcessError) as error:
        raise SystemExit(f"Build failed: {error}")


if __name__ == "__main__":
    command_line()
