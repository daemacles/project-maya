#!/usr/bin/env python3
"""Moves the line numbers in tools/intel_src_pass.py from an upstream commit to the working tree.

Upstream's Intel pass names source lines by number, so every commit this fork adds shifts them. Run this after a
rebase, from the repository's root, with upstream's commit as the only argument. It takes upstream's copy of the
pass, finds each named line again by comparing the two versions of its file, and rewrites the pass. It stops
without writing when a named line was changed or removed: that one needs a person.

    python3 fork/move_anchors.py upstream/main
"""
import ast
import difflib
import subprocess
import sys
from pathlib import Path

PASS = "tools/intel_src_pass.py"


def upstream(commit, path):
    """Returns a file's text as it is in the given commit."""
    return subprocess.run(["git", "show", f"{commit}:{path}"], check=True, capture_output=True, text=True).stdout


def main():
    commit = sys.argv[1]
    text = upstream(commit, PASS)
    changed = subprocess.run(["git", "diff", "--name-only", commit, "--", "src", "include", "tests"], check=True,
                             capture_output=True, text=True).stdout.split()
    if PASS in subprocess.run(["git", "diff", "--name-only", commit], capture_output=True, text=True).stdout.split():
        print(f"{PASS} differs from {commit}: only its line numbers should")
    lines, missing = text.split("\n"), []
    for path in changed:
        if f'"{path}"' not in text:
            continue
        old, new = upstream(commit, path).split("\n"), Path(path).read_text().split("\n")
        at = {a + k + 1: b + k + 1 for a, b, n in
              difflib.SequenceMatcher(None, old, new, autojunk=False).get_matching_blocks() for k in range(n)}
        # Each mention of the file opens a tuple; its numbers are the anchors, up to the bracket that closes it.
        for node in ast.walk(ast.parse("\n".join(lines))):
            if not isinstance(node, ast.Dict):
                continue
            for key, value in zip(node.keys, node.values):
                if not (isinstance(key, ast.Constant) and key.value == path):
                    continue
                nums = [c for c in ast.walk(value) if isinstance(c, ast.Constant) and type(c.value) is int]
                for c in sorted(nums, key=lambda c: (c.lineno, c.col_offset), reverse=True):
                    if c.value not in at:
                        missing.append(f"{path}:{c.value}")
                        continue
                    row = lines[c.lineno - 1]
                    lines[c.lineno - 1] = row[:c.col_offset] + str(at[c.value]) + row[c.end_col_offset:]
    if missing:
        sys.exit("changed or removed upstream lines: " + ", ".join(missing))
    Path(PASS).write_text("\n".join(lines))


if __name__ == "__main__":
    main()
