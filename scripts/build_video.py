import json
import subprocess
from pathlib import Path

MANIFEST_PATH = Path("slides_voiceover.json")
SLIDES_DIR = Path("slides")
OUT_DIR = Path("output")
PAUSE_BUFFER_SEC = 0.5


def get_audio_duration(audio_path: Path) -> float:
    cmd = [
        "ffprobe",
        "-v",
        "error",
        "-show_entries",
        "format=duration",
        "-of",
        "default=noprint_wrappers=1:nokey=1",
        str(audio_path),
    ]
    res = subprocess.run(cmd, capture_output=True, text=True, check=True)
    return float(res.stdout.strip())


def main() -> None:
    if not MANIFEST_PATH.exists():
        raise FileNotFoundError(f"Missing {MANIFEST_PATH}")

    manifest = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
    slides = manifest.get("slides", [])
    if not slides:
        raise ValueError("No slides in manifest.")

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    temp_dir = OUT_DIR / "segments"
    temp_dir.mkdir(parents=True, exist_ok=True)

    concat_list_path = temp_dir / "concat.txt"
    concat_entries = []

    for slide in slides:
        idx = int(slide["slide_number"])
        img_path = SLIDES_DIR / f"slide{idx}.png"
        audio_path = Path(slide["audio_file"])

        if not img_path.exists():
            raise FileNotFoundError(f"Missing slide image: {img_path}")
        if not audio_path.exists():
            raise FileNotFoundError(f"Missing audio file: {audio_path}")

        audio_dur = get_audio_duration(audio_path)
        clip_dur = audio_dur + PAUSE_BUFFER_SEC
        seg_path = temp_dir / f"seg_{idx:02d}.mp4"

        cmd = [
            "ffmpeg",
            "-y",
            "-loop",
            "1",
            "-i",
            str(img_path),
            "-i",
            str(audio_path),
            "-c:v",
            "libx264",
            "-tune",
            "stillimage",
            "-pix_fmt",
            "yuv420p",
            "-c:a",
            "aac",
            "-b:a",
            "192k",
            "-t",
            f"{clip_dur:.3f}",
            "-shortest",
            str(seg_path),
        ]
        subprocess.run(cmd, check=True)
        concat_entries.append(f"file '{seg_path.resolve()}'")

    concat_list_path.write_text("\n".join(concat_entries) + "\n", encoding="utf-8")

    final_video = OUT_DIR / "clairity_pitch_deck.mp4"
    stitch_cmd = [
        "ffmpeg",
        "-y",
        "-f",
        "concat",
        "-safe",
        "0",
        "-i",
        str(concat_list_path),
        "-c",
        "copy",
        str(final_video),
    ]
    subprocess.run(stitch_cmd, check=True)
    print(f"Successfully rendered {final_video}")


if __name__ == "__main__":
    main()
  
