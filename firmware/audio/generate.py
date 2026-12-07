"""Generate the English menu prompts for the handset's PCM player."""

from pathlib import Path
import subprocess
import tempfile
import wave

CUES = ("ask", "mom", "dad", "messages", "sent", "back", "more", "tools", "where-am-i", "stop-looking")
SPOKEN = {"where-am-i": "Where am I?"}
OUTPUT = Path(__file__).resolve().parents[1] / "data" / "cues"


def generate():
    OUTPUT.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as work:
        source = Path(work) / "speech.wav"
        for cue in CUES:
            subprocess.run(
                ["espeak-ng", "-v", "en-us", "-s", "150", "-p", "48",
                 "-a", "90", "-w", source, SPOKEN.get(cue, cue.replace("-", " "))],
                check=True,
            )
            pcm = subprocess.check_output(
                ["ffmpeg", "-v", "error", "-i", source, "-ar", "16000", "-ac", "1",
                 "-codec:a", "pcm_s16le", "-f", "s16le", "pipe:1"]
            )
            with wave.open(str(OUTPUT / (cue + ".wav")), "wb") as out:
                out.setparams((1, 2, 16000, 0, "NONE", "not compressed"))
                out.writeframes(pcm)


if __name__ == "__main__":
    generate()
