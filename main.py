"""Entrypoint for the Astral Age Sprint entry (program/v1).

Copies keyframes.jpg (the sheet of 8 stills from video.mp4, made with
the exact ffmpeg commands in RULES.txt) to /output/entry.png and
prints that path. Standard library only, so it runs in the grader's
plain Python 3.13 image with no third-party packages and no network.
"""
import os
import shutil

MAX_BYTES = 1_048_576  # RULES.txt gate: entry.png must stay under 1 MiB

src = os.path.join(os.path.dirname(os.path.abspath(__file__)), "keyframes.jpg")
with open(src, "rb") as fh:
    magic = fh.read(2)
if magic != b"\xff\xd8":
    raise SystemExit("keyframes.jpg is not a JPEG (bad magic bytes)")
size = os.path.getsize(src)
if size > MAX_BYTES:
    raise SystemExit(f"keyframes.jpg is {size} bytes, over the 1 MiB gate")

out = os.path.join(os.environ.get("MAKEFUN_OUTPUT_DIR", "/output"), "entry.png")
os.makedirs(os.path.dirname(out), exist_ok=True)
shutil.copyfile(src, out)
print(out, size, "bytes")
