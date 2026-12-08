#!/usr/bin/env python3
"""Build video.mp4 for the Astral Age Sprint pilot.

Pipeline (all original material, made on this machine):
  1. The 8 shots in assets/ (AI-generated stills, 1152x2048 webp) are
     normalised to 1080x1920 JPEGs.
  2. Each shot becomes an 8 s clip with a slow Ken Burns zoom/pan
     (ffmpeg zoompan), so every frame of the film is a moving shot,
     never a frozen still.
  3. The 8 clips are joined with 1 s crossfades -> 57 s total.
  4. The original synthesised score from make_music.py (music.wav)
     is muxed in as AAC.
  5. A short fade in/out is applied at both ends.

Run from the repository root:  python3 build/build_video.py
Requires: ffmpeg (with libx264 + aac), Python 3 + Pillow + numpy
(only to *build* the video; the entrypoint main.py is stdlib-only).
"""
import os
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ASSETS = os.path.join(ROOT, "assets")
WORK = os.path.join(ROOT, ".build")
FPS = 30
SHOT_S = 8          # seconds per shot
FADE_S = 1          # crossfade seconds
W, H = 1080, 1920

SHOTS = [f"shot-{i}" for i in range(1, 9)]


def run(cmd, **kw):
    print("+", " ".join(cmd))
    subprocess.run(cmd, check=True, **kw)


def main():
    os.makedirs(WORK, exist_ok=True)
    from PIL import Image

    # 1. Normalise shots to 1080x1920 JPEG.
    jpgs = []
    for name in SHOTS:
        src = None
        for ext in ("webp", "jpg", "jpeg", "png"):
            p = os.path.join(ASSETS, name + "." + ext)
            if os.path.exists(p):
                src = p
                break
        if src is None:
            sys.exit(f"missing shot: {name}")
        dst = os.path.join(WORK, name + ".jpg")
        im = Image.open(src).convert("RGB")
        # 1152x2048 is already 9:16; resize to exactly 1080x1920.
        im = im.resize((W, H), Image.LANCZOS)
        im.save(dst, "JPEG", quality=92)
        jpgs.append(dst)

    # 2. One 8 s zoompan clip per shot (alternate in / out).
    clips = []
    for idx, jpg in enumerate(jpgs):
        clip = os.path.join(WORK, f"clip-{idx}.mp4")
        if idx % 2 == 0:
            zoom = "min(zoom+0.00045,1.12)"      # slow push in
            x = "iw/2-(iw/zoom/2)"
            y = "ih/2-(ih/zoom/2)"
        else:
            zoom = "max(1.12-0.00045*on,1.0)"    # slow pull out
            x = "iw/2-(iw/zoom/2)"
            y = "ih/2-(ih/zoom/2)"
        vf = (
            f"scale=2160:3840,"
            f"zoompan=z='{zoom}':x='{x}':y='{y}':d={SHOT_S * FPS}:s={W}x{H}:fps={FPS},"
            f"format=yuv420p"
        )
        run([
            "ffmpeg", "-v", "error", "-y", "-loop", "1", "-i", jpg,
            "-vf", vf, "-t", str(SHOT_S), "-c:v", "libx264",
            "-preset", "medium", "-crf", "20", "-pix_fmt", "yuv420p",
            "-an", clip,
        ])
        clips.append(clip)

    # 3. Crossfade chain: 8 x 8 s with 1 s fades -> 57 s.
    inputs = []
    for c in clips:
        inputs += ["-i", c]
    filt = ""
    last = "0:v"
    total = SHOT_S
    for i in range(1, len(clips)):
        out = f"x{i}" if i < len(clips) - 1 else "vout"
        filt += (
            f"[{last}][{i}:v]xfade=transition=fade:duration={FADE_S}:"
            f"offset={total - FADE_S}[{out}];"
        )
        last = out
        total += SHOT_S - FADE_S
    filt += f"[{last}]fade=t=in:st=0:d=1,fade=t=out:st={total - 1}:d=1,format=yuv420p[vfinal]"
    silent = os.path.join(WORK, "silent.mp4")
    run([
        "ffmpeg", "-v", "error", "-y", *inputs,
        "-filter_complex", filt, "-map", "[vfinal]",
        "-c:v", "libx264", "-preset", "medium", "-crf", "20",
        "-pix_fmt", "yuv420p", "-r", str(FPS), "-an", silent,
    ])

    # 4. Score + mux.
    music = os.path.join(ROOT, "build", "music.wav")
    if not os.path.exists(music):
        run([sys.executable, os.path.join(ROOT, "build", "make_music.py")],
            cwd=os.path.join(ROOT, "build"))
    out = os.path.join(ROOT, "video.mp4")
    run([
        "ffmpeg", "-v", "error", "-y", "-i", silent, "-i", music,
        "-map", "0:v", "-map", "1:a",
        "-c:v", "copy", "-c:a", "aac", "-b:a", "160k",
        "-af", "afade=t=in:st=0:d=2,afade=t=out:st=54:d=3",
        "-shortest", "-movflags", "+faststart", out,
    ])
    print("wrote", out, "duration ~", total, "s")


if __name__ == "__main__":
    main()
