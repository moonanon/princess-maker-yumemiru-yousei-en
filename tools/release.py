#!/usr/bin/env python3
"""Build the patched disc, make its xdelta patch against the original Track 1, and publish it as a GitHub release
with docs/release-notes.md as its text.

    python3 -I tools/release.py --patch-only        # build and write dist/ only, no release
    python3 -I tools/release.py v1.0                # tag v1.0 on the pushed HEAD, publish
    python3 -I tools/release.py v1.0 --draft        # a draft release, published by hand on GitHub

Needs xdelta3, and for a release the GitHub CLI (`gh`, logged in) and a clean tree whose HEAD is pushed.
"""

import argparse
import hashlib
import subprocess
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
ORIGINAL = REPO / 'roms' / 'Princess Maker - Yumemiru Yousei (Japan) (Track 1).bin'
BUILT = REPO / 'build' / 'Princess Maker - Yumemiru Yousei (English) (Track 1).bin'
PATCH = REPO / 'dist' / 'princess-maker-yumemiru-yousei-en.xdelta'
NOTES = REPO / 'docs' / 'release-notes.md'
ORIGINAL_MD5 = '50a5a6ee60075e34ae02744db3de085b'


def git(*args: str) -> str:
    return subprocess.run(['git', *args], cwd=REPO, check=True, capture_output=True, text=True).stdout.strip()


def md5(path: Path) -> str:
    h = hashlib.md5()
    with path.open('rb') as f:
        for block in iter(lambda: f.read(1 << 20), b''):
            h.update(block)
    return h.hexdigest()


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument('tag', nargs='?', help='the release tag, e.g. v1.0')
    ap.add_argument('--draft', action='store_true', help='create a draft release')
    ap.add_argument('--patch-only', action='store_true', help='build and write the patch, publish nothing')
    args = ap.parse_args()
    if not args.patch_only and not args.tag:
        ap.error('give a tag, or --patch-only')
    if md5(ORIGINAL) != ORIGINAL_MD5:
        raise SystemExit(f'{ORIGINAL.name} is not the expected dump (md5 {ORIGINAL_MD5})')
    if not args.patch_only:
        if git('status', '--porcelain', '--untracked-files=no'):
            raise SystemExit('the tree has uncommitted changes: commit them first, the release is built from HEAD')
        head = git('rev-parse', 'HEAD')
        if not git('branch', '-r', '--contains', head):
            raise SystemExit('HEAD is not pushed: push it first, the tag is made on that commit')
    subprocess.run([sys.executable, '-I', str(REPO / 'tools' / 'build.py')], check=True)
    PATCH.parent.mkdir(exist_ok=True)
    subprocess.run(['xdelta3', '-e', '-9', '-f', '-s', str(ORIGINAL), str(BUILT), str(PATCH)], check=True)
    print(f'-> {PATCH.relative_to(REPO)} ({PATCH.stat().st_size // 1024} KiB)')
    if args.patch_only:
        return
    subprocess.run(['gh', 'release', 'create', args.tag, str(PATCH), '--target', head, '--title', args.tag,
                    '--notes-file', str(NOTES), *(['--draft'] if args.draft else [])], cwd=REPO, check=True)


if __name__ == '__main__':
    main()
