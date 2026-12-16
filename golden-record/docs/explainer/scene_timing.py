"""Scene start times for the explainer, from the narration audio.

  python docs/explainer/scene_timing.py narration.mp3

Each paragraph of narration.txt is one scene. A scene's expected start is the
audio length times the share of the text before it. The actual start is the
middle of the longest pause within WINDOW seconds of that point: breaks
between paragraphs are longer than those between sentences (about 0.6 to
0.75 s against 0.3 to 0.55 s here). Prints the scene times and writes
scenes.json next to this script.
"""

from __future__ import annotations

import json
import re
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
FFMPEG = "ffmpeg"
WINDOW = 4.5


def duration(audio: str) -> float:
    out = subprocess.run([FFMPEG.replace("ffmpeg", "ffprobe"), "-v", "error", "-show_entries", "format=duration",
                          "-of", "csv=p=0", audio], capture_output=True, text=True, check=True).stdout
    return float(out.strip())


def pauses(audio: str, noise_db: int = -35, min_len: float = 0.25) -> list[tuple[float, float]]:
    """(midpoint, length) of each silence in the audio."""
    log = subprocess.run([FFMPEG, "-hide_banner", "-i", audio, "-af",
                          f"silencedetect=noise={noise_db}dB:d={min_len}", "-f", "null", "-"],
                         capture_output=True, text=True).stderr
    starts = [float(x) for x in re.findall(r"silence_start: ([\d.]+)", log)]
    ends = [float(x) for x in re.findall(r"silence_end: ([\d.]+)", log)]
    return [((s + e) / 2, e - s) for s, e in zip(starts, ends)]


def main(audio: str) -> int:
    paragraphs = [p.strip() for p in (HERE / "narration.txt").read_text(encoding="utf-8").split("\n\n") if p.strip()]
    total = duration(audio)
    gaps = pauses(audio)
    chars = [len(p) for p in paragraphs]
    starts = [0.0]
    for i in range(1, len(paragraphs)):
        expected = total * sum(chars[:i]) / sum(chars)
        near = [(mid, length) for mid, length in gaps if mid > starts[-1] + 2 and abs(mid - expected) <= WINDOW]
        if not near:
            raise SystemExit(f"no pause within {WINDOW}s of scene {i + 1}'s expected start ({expected:.1f}s)")
        starts.append(round(max(near, key=lambda g: g[1])[0], 2))
    scenes = [{"scene": i + 1, "start": s, "end": round(e, 2), "seconds": round(e - s, 2), "first_words": p[:40]}
              for i, (s, e, p) in enumerate(zip(starts, starts[1:] + [total], paragraphs))]
    (HERE / "scenes.json").write_text(json.dumps({"audio_seconds": round(total, 2), "scenes": scenes}, indent=2) + "\n",
                                      encoding="utf-8")
    print(f"audio {total:.2f}s, {len(gaps)} pauses")
    for s, p in zip(scenes, paragraphs):
        rate = len(p.split()) / s["seconds"]
        print(f"  {s['scene']}: {s['start']:6.2f} to {s['end']:6.2f} ({s['seconds']:5.2f}s, {rate:.1f} words/s)  "
              f"{s['first_words']}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1]))
