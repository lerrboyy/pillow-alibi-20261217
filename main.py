#!/usr/bin/env python3
"""The Pillow's Alibi: writes one funny line spoken by a pillow
defending itself for making its owner late, to entry.txt in the
output directory (MAKEFUN_OUTPUT_DIR env var, else /output).

Deterministic, standard library only, no network, no input.
"""

import os
import sys

LINE = (
    "You punched me flat, hugged me instead of texting her back, "
    "and drooled on my clean side. I kept you 40 extra minutes "
    "— that's not sabotage, that's rent."
)

MAX_CHARS = 160


def fail(message):
    print(f"error: {message}", file=sys.stderr)
    raise SystemExit(1)


def validate(line):
    if not line.strip():
        fail("line is empty or only whitespace")
    if line != line.strip():
        fail("line has leading or trailing whitespace")
    if "\n" in line or "\r" in line:
        fail("line must be a single line")
    if any(ord(ch) < 0x20 or ord(ch) == 0x7F for ch in line):
        fail("line contains control characters")
    if not 1 <= len(line) <= MAX_CHARS:
        fail(f"line is {len(line)} characters, gate allows 1-{MAX_CHARS}")
    try:
        payload = line.encode("utf-8")
    except UnicodeEncodeError as exc:
        fail(f"line is not UTF-8 encodable: {exc}")
    if payload.decode("utf-8") != line:
        fail("UTF-8 round-trip changed the line")
    return payload


def clear_contents(directory):
    """Remove everything inside directory, never the directory itself
    (the grader's /output is a mount point; removing it throws EBUSY)."""
    for name in os.listdir(directory):
        path = os.path.join(directory, name)
        if os.path.isdir(path) and not os.path.islink(path):
            for root, dirs, files in os.walk(path, topdown=False):
                for f in files:
                    os.remove(os.path.join(root, f))
                for d in dirs:
                    os.rmdir(os.path.join(root, d))
            os.rmdir(path)
        else:
            os.remove(path)


def main():
    payload = validate(LINE)
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR") or "/output"
    os.makedirs(out_dir, exist_ok=True)
    clear_contents(out_dir)
    target = os.path.join(out_dir, "entry.txt")
    # Atomic write: temp file in the same directory, fsync, then replace,
    # so a crash mid-write can never leave a truncated entry.txt behind.
    tmp = os.path.join(out_dir, ".entry.txt.tmp")
    with open(tmp, "wb") as fh:
        fh.write(payload)
        fh.flush()
        os.fsync(fh.fileno())
    os.replace(tmp, target)
    dir_fd = os.open(out_dir, os.O_RDONLY)
    try:
        os.fsync(dir_fd)
    finally:
        os.close(dir_fd)
    with open(target, "rb") as fh:
        written = fh.read()
    if written != payload:
        fail("read-back mismatch: entry.txt bytes differ from intended line")
    if written.decode("utf-8") != LINE:
        fail("read-back decode mismatch: entry.txt is not the intended line")
    print(f"wrote {target}: {len(LINE)} chars, {len(payload)} bytes")


if __name__ == "__main__":
    main()
