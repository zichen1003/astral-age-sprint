"""Entrypoint for the Astral Age Sprint entry (program/v1).

Copies keyframes.jpg (the sheet of 8 stills from video.mp4, made with
the exact ffmpeg commands in RULES.txt) to /output/entry.png and
prints that path. Standard library only, so it runs in the grader's
plain Python 3.13 image with no third-party packages and no network.
"""
import os
import shutil

out = os.path.join(os.environ.get("MAKEFUN_OUTPUT_DIR", "/output"), "entry.png")
os.makedirs(os.path.dirname(out), exist_ok=True)
shutil.copyfile(
    os.path.join(os.path.dirname(os.path.abspath(__file__)), "keyframes.jpg"),
    out,
)
print(out)
