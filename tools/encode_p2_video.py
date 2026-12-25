"""Encode P2 captured UI frames + intro/outro cards into docs/media/p2-demo.mp4."""
from __future__ import annotations

import shutil
import subprocess
from pathlib import Path

import imageio_ffmpeg

ROOT = Path(__file__).resolve().parents[1]
FRAMES = ROOT / "captures" / "p2_video_frames"
CARDS = ROOT / "captures" / "cards_p2"
TMP = ROOT / "captures" / "tmp_p2"
MEDIA = ROOT / "docs" / "media"
FFMPEG = imageio_ffmpeg.get_ffmpeg_exe()
FPS = 15


def run(args: list[str]) -> None:
    print("+", " ".join(args[:5]), "...")
    subprocess.run([FFMPEG, "-hide_banner", "-loglevel", "error", "-y", *args], check=True)


def card(src: Path, out: Path, seconds: float, fade: bool = True) -> None:
    vf = "scale=1440:900,format=yuv420p"
    if fade:
        vf = f"scale=1440:900,format=yuv420p,fade=t=in:st=0:d=0.45,fade=t=out:st={seconds - 0.5:.2f}:d=0.5"
    run(["-loop", "1", "-framerate", str(FPS), "-t", f"{seconds}", "-i", str(src),
         "-vf", vf, "-r", str(FPS), "-c:v", "libx264", "-preset", "medium", "-crf", "19",
         "-pix_fmt", "yuv420p", "-movflags", "+faststart", str(out)])


def main() -> None:
    TMP.mkdir(parents=True, exist_ok=True)
    MEDIA.mkdir(parents=True, exist_ok=True)
    frames = sorted(FRAMES.glob("f_*.jpg"))
    if len(frames) < 300:
        raise SystemExit(f"Not enough P2 video frames in {FRAMES}")
    body = TMP / "body.mp4"
    run(["-framerate", str(FPS), "-i", str(FRAMES / "f_%05d.jpg"), "-vf", "scale=1440:900,format=yuv420p",
         "-c:v", "libx264", "-preset", "medium", "-crf", "19", "-pix_fmt", "yuv420p",
         "-movflags", "+faststart", str(body)])
    intro = TMP / "intro.mp4"
    outro = TMP / "outro.mp4"
    card(CARDS / "intro.png", intro, 3.6)
    card(CARDS / "outro.png", outro, 5.2)
    lst = TMP / "concat.txt"
    lst.write_text("\n".join(f"file '{p.as_posix()}'" for p in (intro, body, outro)) + "\n", encoding="utf-8")
    final = MEDIA / "p2-demo.mp4"
    run(["-f", "concat", "-safe", "0", "-i", str(lst), "-c", "copy", "-movflags", "+faststart", str(final)])
    # Poster: seated/released end-state still (fallback to a video frame).
    still = MEDIA / "p2-final-1440.png"
    if still.exists():
        from PIL import Image
        Image.open(still).convert("RGB").save(MEDIA / "p2-poster.jpg", quality=90)
        poster = still.name
    else:
        mid = frames[min(len(frames) - 1, int(FPS * 27.0))]
        shutil.copyfile(mid, MEDIA / "p2-poster.jpg")
        poster = mid.name
    print("wrote", final, final.stat().st_size, "bytes; frames", len(frames), "poster", poster)


if __name__ == "__main__":
    main()
