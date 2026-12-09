#!/usr/bin/env python3
"""Validate Noctalia staging data and atomically publish optional CV accents."""
import argparse
import colorsys
import contextlib
import fcntl
import json
import os
from pathlib import Path
import re
import sys
import tempfile
import time

MAIN = "#2780e6"
HOVER = "#1e63b3"
# Runtime output belongs in the installed config, even when Stow resolves this
# script into a Git checkout. Keep generated colors out of the repository.
THEMES = Path(os.environ.get("XDG_CONFIG_HOME", str(Path.home() / ".config"))) / "vesktop/themes"
STATE = Path(os.environ.get("NOCTALIA_STATE_HOME") or
             Path(os.environ.get("XDG_STATE_HOME", str(Path.home() / ".local/state"))) / "noctalia") / "clearvision"
OUTPUT = THEMES / "ClearVision-Noctalia.theme.css"


def rgb(value):
    if not isinstance(value, str) or not re.fullmatch(r"#[0-9a-fA-F]{6}", value):
        raise ValueError("expected an opaque six-digit hex color")
    return tuple(int(value[i:i + 2], 16) / 255 for i in (1, 3, 5))


def luminance(channels):
    linear = [v / 12.92 if v <= .04045 else ((v + .055) / 1.055) ** 2.4 for v in channels]
    return sum(v * w for v, w in zip(linear, (.2126, .7152, .0722)))


def recolor(hue, original):
    base = rgb(original)
    _, _, saturation = colorsys.rgb_to_hls(*base)
    target = luminance(base)
    low, high = 0., 1.
    for _ in range(48):
        middle = (low + high) / 2
        if luminance(colorsys.hls_to_rgb(hue, middle, saturation)) < target:
            low = middle
        else:
            high = middle
    channels = colorsys.hls_to_rgb(hue, (low + high) / 2, saturation)
    result = "#" + "".join(f"{round(v * 255):02x}" for v in channels)
    if abs(luminance(rgb(result)) - target) > .003:
        raise ValueError("quantized accent exceeds luminance tolerance")
    return result


def accents(data):
    if not isinstance(data, dict) or set(data) != {"primary", "mode", "image"}:
        raise ValueError("unexpected staging schema")
    if data["mode"] not in ("dark", "light") or not isinstance(data["image"], str):
        raise ValueError("invalid template metadata")
    if "{{" in data["image"] or len(data["image"]) > 16384:
        raise ValueError("unresolved or oversized image metadata")
    hue, _, saturation = colorsys.rgb_to_hls(*rgb(data["primary"]))
    if saturation < .05:
        raise ValueError("primary has no meaningful hue")
    return recolor(hue, MAIN), recolor(hue, HOVER)


def stylesheet(main=MAIN, hover=HOVER):
    rgb(main)
    rgb(hover)
    return ("/**\n * @name ClearVision (noctalia)\n"
            " * @author leo22\n"
            " * @description A Discord theme with noctalia wallpaper generated accents.\n */\n"
            f"@supports (color: {main}) and (color: {hover}) {{\n"
            f"  :root {{ --cv-noctalia-main: {main}; --cv-noctalia-hover: {hover}; }}\n"
            "}\n")


def atomic_write(path, content):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    # Reject symlinks rather than replacing an unexpected target.
    if path.is_symlink():
        raise OSError(f"refusing symlink output: {path}")
    if path.exists() and path.read_text() == content:
        return
    fd, name = tempfile.mkstemp(prefix=f".{path.name}.", dir=path.parent)
    try:
        with os.fdopen(fd, "w") as stream:
            os.fchmod(stream.fileno(), path.stat().st_mode & 0o777 if path.exists() else 0o600)
            stream.write(content)
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(name, path)
    finally:
        with contextlib.suppress(FileNotFoundError):
            os.unlink(name)


def run(action, state=STATE, output=OUTPUT):
    state = Path(state)
    state.mkdir(parents=True, exist_ok=True)
    with (state / "publish.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        staging, pending = state / "palette.json", state / "pending.json"
        if action in ("begin", "fallback"):
            atomic_write(output, stylesheet())
            for path in (staging, pending):
                path.unlink(missing_ok=True)
            if action == "begin":
                atomic_write(pending, json.dumps({"started_ns": time.time_ns()}))
            return 0
        try:
            started = json.loads(pending.read_text())["started_ns"]
            now = time.time_ns()
            stat = staging.stat()
            if not 0 <= now - started <= 120_000_000_000 or stat.st_mtime_ns < started:
                raise ValueError("stale staging output")
            if stat.st_size > 32768:
                raise ValueError("oversized staging output")
            pair = accents(json.loads(staging.read_text()))
            atomic_write(output, stylesheet(*pair))
            return 0
        except (OSError, ValueError, KeyError, TypeError) as error:
            atomic_write(output, stylesheet())
            print(f"Warning: ClearVision using original blue: {error}", file=sys.stderr)
            return 1
        finally:
            pending.unlink(missing_ok=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("begin", "publish", "fallback"))
    args = parser.parse_args()
    try:
        sys.exit(run(args.action))
    except OSError as error:
        print(f"Warning: ClearVision could not publish colors: {error}", file=sys.stderr)
        sys.exit(1)
