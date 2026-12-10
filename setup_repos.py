#!/usr/bin/env python3
"""Clone or update the three upstream AI-slop detection engines into repos/."""

import os
import subprocess
import sys

ROOT = os.path.dirname(os.path.abspath(__file__))
REPOS_DIR = os.path.join(ROOT, "repos")

UPSTREAMS = [
    ("anti-ai-slop", "https://github.com/misbahsy/anti-ai-slop.git"),
    ("avoid-ai-writing", "https://github.com/conorbronsdon/avoid-ai-writing.git"),
    ("humanizer", "https://github.com/brandonwise/humanizer.git"),
]


def main():
    os.makedirs(REPOS_DIR, exist_ok=True)
    for name, url in UPSTREAMS:
        dest = os.path.join(REPOS_DIR, name)
        if os.path.isdir(os.path.join(dest, ".git")):
            print(f"[skip] {name} already exists at {dest}")
            continue
        print(f"[clone] {url} -> {dest}")
        subprocess.run(["git", "clone", "--depth", "1", url, dest], check=True)
    print("Done. All three upstream engines are ready.")


if __name__ == "__main__":
    sys.exit(main() or 0)
