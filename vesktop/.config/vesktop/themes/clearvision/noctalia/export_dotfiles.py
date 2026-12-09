#!/usr/bin/env python3
"""Copy portable ClearVision sources into an existing GNU Stow dotfiles repo."""
import argparse
from pathlib import Path
import shutil
import subprocess

import publish

FILES = (
    ".gitignore", "ClearVision.theme.css", "clearvision/main.css",
    "clearvision/vencord.css", "clearvision/betterdiscord.css", "clearvision/discord.svg",
    "clearvision/LICENSE", "clearvision/README.txt",
    "clearvision/noctalia/publish.py", "clearvision/noctalia/install.py",
    "clearvision/noctalia/palette.json.template", "clearvision/noctalia/test_publish.py",
    "clearvision/noctalia/README.txt", "clearvision/noctalia/export_dotfiles.py",
)
IGNORE = """
# ClearVision: generated files and personal machine settings (sources live in vesktop/).
/noctalia/.config/noctalia/clearvision-template.toml
/noctalia/.config/noctalia/templates/clearvision-palette.json
/vesktop/.config/vesktop/themes/ClearVision-Noctalia.theme.css
/vesktop/.config/vesktop/themes/clearvision/local.css
"""


def export(repo, source, apply=False):
    repo, source = Path(repo).expanduser().resolve(), Path(source)
    root = subprocess.check_output(["git", "-C", str(repo), "rev-parse", "--show-toplevel"], text=True).strip()
    if Path(root).resolve() != repo:
        raise ValueError("destination must be the dotfiles repository root")
    package = repo / "vesktop/.config/vesktop/themes"
    for relative in FILES:
        src, dst = source / relative, package / relative
        if src.is_symlink() or not src.is_file():
            raise ValueError(f"expected a regular source file: {relative}")
        if dst.is_symlink() or (dst.exists() and dst.read_bytes() != src.read_bytes()):
            raise ValueError(f"destination differs; review manually: {dst}")
        if str(Path.home()) in src.read_text():
            raise ValueError(f"personal absolute path in portable source: {relative}")
    tracked = subprocess.check_output(["git", "-C", str(repo), "ls-files"], text=True).splitlines()
    sensitive = [p for p in tracked if p in (
        "noctalia/.config/noctalia/clearvision-template.toml",
        "noctalia/.config/noctalia/templates/clearvision-palette.json",
    ) or (p.startswith("vesktop/.config/vesktop/themes/") and p not in
          {"vesktop/.config/vesktop/themes/" + f for f in FILES})]
    if sensitive:
        raise ValueError("review existing tracked files before export: " + ", ".join(sensitive))
    ignore_path = repo / ".gitignore"
    ignore_text = ignore_path.read_text() if ignore_path.exists() else ""
    new_ignore = ignore_text + ("\n" if ignore_text and not ignore_text.endswith("\n") else "") + IGNORE
    if IGNORE.strip() in ignore_text:
        new_ignore = ignore_text
    print(f"{'Copying' if apply else 'Would copy'} {len(FILES)} portable files into {package}")
    if not apply:
        return
    for relative in FILES:
        dst = package / relative
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(source / relative, dst)
    publish.atomic_write(ignore_path, new_ignore)
    print("Backup prepared. Review: git -C ~/dotfiles status --short")
    print("No stow, commit, or push was performed. Existing live configuration was preserved.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo", type=Path, default=Path.home() / "dotfiles")
    parser.add_argument("--apply", action="store_true")
    args = parser.parse_args()
    try:
        export(args.repo, Path(__file__).resolve().parents[2], args.apply)
    except (OSError, ValueError, subprocess.CalledProcessError) as error:
        parser.exit(1, f"Export stopped: {error}\n")
