import json
import os
from pathlib import Path
from urllib import error, request

API_KEY = os.environ.get("OPENAI_API_KEY")
if not API_KEY:
    raise RuntimeError("Missing OPENAI_API_KEY in environment / GitHub Secrets.")

MANIFEST_PATH = Path("slides_voiceover.json")


def render_slide(slide: dict, defaults: dict) -> Path:
    out_path = Path(slide["audio_file"])
    out_path.parent.mkdir(parents=True, exist_ok=True)

    payload = {
        "model": slide.get("model", defaults.get("model", "gpt-4o-mini-tts")),
        "voice": slide.get("voice", defaults.get("voice", "onyx")),
        "input": slide["script"],
        "instructions": slide.get("style_prompt", defaults.get("style_prompt", "")),
        "response_format": slide.get("format", defaults.get("format", "mp3")),
    }

    req = request.Request(
        "https://api.openai.com/v1/audio/speech",
        data=json.dumps(payload).encode("utf-8"),
        headers={
            "Authorization": f"Bearer {API_KEY}",
            "Content-Type": "application/json",
        },
        method="POST",
    )

    try:
        with request.urlopen(req, timeout=120) as resp:
            out_path.write_bytes(resp.read())
    except error.HTTPError as exc:
        body = exc.read().decode("utf-8", errors="replace")
        raise RuntimeError(
            f"OpenAI API HTTP {exc.code} on slide {slide.get('slide_number')}: {body}"
        ) from exc

    print(f"Rendered {out_path} (Slide {slide['slide_number']}: {slide['title']})")
    return out_path


def main() -> None:
    if not MANIFEST_PATH.exists():
        raise FileNotFoundError(f"Manifest not found: {MANIFEST_PATH}")

    manifest = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
    defaults = manifest.get("defaults", {})
    slides = manifest.get("slides", [])

    if not slides:
        raise ValueError("No slides found in slides_voiceover.json")

    for slide in slides:
        render_slide(slide, defaults)


if __name__ == "__main__":
    main()
