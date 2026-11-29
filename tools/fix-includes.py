#!/usr/bin/env python3
"""Rewrite #include directives in the EightyOne sources for a case-sensitive,
forward-slash filesystem.

C++ Builder on Windows accepts  #include "z80\z80.h"  even when the file is
z80/Z80.H.  GCC on Linux does not.  For every quoted include this script looks
the header up case-insensitively, in the same order the Borland project did
(the including file's directory, then the project INCLUDEPATH), and rewrites
the directive with the real on-disk spelling and forward slashes.
Angle-bracket includes only get their backslashes turned into slashes.

Headers that cannot be found (third-party VCL components, DirectX, ...) are
left untouched; the compat layer or the build file list deals with them.

Usage: fix-includes.py <src-dir>
"""
import os
import re
import sys

# INCLUDEPATH from EightyOne.bpr, minus Borland/component directories.
INCLUDE_DIRS = [
    "Keypad", "Joystick", "Digitalker", "SP0256", "Display",
    "peripherals/zxprinter", "BasicLoader", "BasicLister", "ProgramLister",
    "Chroma", "Spectra", "RomCartridge", "zxpand", "cr81", "1541", "IECBus",
    "rzx", "zlib/minizip", "zlib", "1772", "ide", "libdsk", "lib765",
    "Spectrum", "Ace", "tzx", "peripherals", "Timer", "sound", "DebugWin",
    "wavtape", "zxprinter", "TapeMan", "zx81", "z80", ".",
]

SRC_EXT = (".c", ".cpp", ".h", ".hpp", ".inc")
INC_RE = re.compile(r'^(\s*#\s*include\s*)([<"])([^>"]+)([>"])', re.M)


def build_index(root):
    """Map lower-cased relative path -> real relative path (with '/')."""
    index = {}
    for dirpath, _dirs, files in os.walk(root):
        for name in files:
            rel = os.path.relpath(os.path.join(dirpath, name), root)
            rel = rel.replace(os.sep, "/")
            index.setdefault(rel.lower(), rel)
    return index


def norm(path):
    """'path' with '.', '..' and empty parts resolved ('a/./b/../c' -> 'a/c')."""
    parts = []
    for p in path.split("/"):
        if p in ("", "."):
            continue
        if p == ".." and parts:
            parts.pop()
        else:
            parts.append(p)
    return "/".join(parts)


def resolve(index, src_rel_dir, inc):
    """Finds include 'inc' of a file in 'src_rel_dir' (its own directory
    first, then INCLUDE_DIRS), case-insensitively.  Returns (the include
    spelled as on disk relative to where it was found, that base directory),
    or (None, None) if it is not in the source tree."""
    inc = inc.replace("\\", "/")
    for base in [src_rel_dir] + INCLUDE_DIRS:
        cand = norm(base + "/" + inc).lower()
        if cand in index:
            real = index[cand]
            # Spell the include relative to the directory it was found from.
            prefix = norm(base)
            if prefix and real.lower().startswith(prefix.lower() + "/"):
                return real[len(prefix) + 1:], base
            return real, "."
    return None, None


def main():
    """Rewrites the includes of every source file under the given directory
    in place, then reports how many files changed and what was not found."""
    root = sys.argv[1]
    index = build_index(root)
    changed = 0
    unresolved = set()
    for rel_lower, rel in sorted(index.items()):
        if not rel_lower.endswith(SRC_EXT):
            continue
        path = os.path.join(root, rel)
        src_dir = os.path.dirname(rel)
        with open(path, encoding="latin-1") as f:
            text = f.read()

        def repl(m):
            """The corrected text of one #include directive (match 'm')."""
            lead, open_, inc, close = m.groups()
            if open_ == "<":
                return lead + "<" + inc.replace("\\", "/") + ">"
            real, base = resolve(index, src_dir, inc)
            if real is None:
                unresolved.add(inc)
                return lead + '"' + inc.replace("\\", "/") + '"'
            if base == src_dir or base == ".":
                # Same directory or project root: keep it simple.
                if base == src_dir and src_dir:
                    real = os.path.relpath(os.path.join(root, base, real),
                                           os.path.join(root, src_dir))
                    real = real.replace(os.sep, "/")
            return lead + '"' + real + '"'

        new = INC_RE.sub(repl, text)
        if new != text:
            with open(path, "w", encoding="latin-1") as f:
                f.write(new)
            changed += 1
    print(f"rewrote includes in {changed} files")
    if unresolved:
        print("unresolved (left as-is):", " ".join(sorted(unresolved)))


if __name__ == "__main__":
    main()
