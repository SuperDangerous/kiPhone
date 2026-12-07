"""Local audio and inference adapters. UTF-8 text and mono 16 kHz PCM WAV."""

import io
from array import array
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import urllib.request
import wave
from paths import env_setting


def model_path():
    filename = "ggml-base.en.bin"
    if configured := env_setting("MODELS"):
        return Path(configured).expanduser() / filename
    cache = Path.home() / ".cache"
    current = cache / "kiphone/models" / filename
    previous = cache / "pocket-relay/models" / filename
    return previous if previous.is_file() and not current.is_file() else current


MODEL = model_path()


def pcm(data):
    with wave.open(io.BytesIO(data), "rb") as w:
        if (w.getnchannels(), w.getsampwidth(), w.getframerate()) != (
            1,
            2,
            16000,
        ) or not 1600 <= w.getnframes() <= 480000:
            raise ValueError("Use a mono 16 kHz voice note of up to 30 seconds.")
        if len(w.readframes(w.getnframes())) != w.getnframes() * 2:
            raise ValueError("Incomplete voice note")
    return data


def speech_engine():
    return shutil.which("say") or shutil.which("espeak-ng")


def voice(text):
    with tempfile.TemporaryDirectory() as d:
        speech = Path(d) / "note.aiff"
        wav = Path(d) / "note.wav"
        engine = speech_engine()
        if not engine:
            raise RuntimeError("Install a system speech synthesizer (say or espeak-ng)")
        if Path(engine).name == "say":
            command = [engine, "-r", "171", "-o", speech, "--", text]
        else:
            speech = Path(d) / "speech.wav"
            command = [engine, "-s", "171", "-w", speech, "--stdin"]
        subprocess.run(
            command,
            input=text.encode() if command[-1] == "--stdin" else None,
            check=True,
            timeout=40,
            capture_output=True,
        )
        subprocess.run(
            [
                "ffmpeg",
                "-nostdin",
                "-loglevel",
                "error",
                "-i",
                speech,
                "-ar",
                "16000",
                "-ac",
                "1",
                "-t",
                "30",
                wav,
            ],
            check=True,
            timeout=30,
        )
        return pcm(wav.read_bytes())


def words(data):
    # Silence from a muted input must not become a hallucinated spoken message.
    with wave.open(io.BytesIO(pcm(data)), "rb") as recording:
        frames = array("h", recording.readframes(recording.getnframes()))
        if max((abs(v) for v in frames), default=0) < 18:
            raise ValueError("No speech recognized")
    if not MODEL.is_file() or not shutil.which("whisper-cli"):
        raise RuntimeError("Local speech model unavailable")
    with tempfile.TemporaryDirectory() as d:
        sample = Path(d) / "note.wav"
        sample.write_bytes(data)
        subprocess.run(
            [
                "whisper-cli",
                "-m",
                MODEL,
                "-f",
                sample,
                "-l",
                "en",
                "-nt",
                "-otxt",
                "-of",
                str(sample),
                "-t",
                "3",
            ],
            check=True,
            timeout=100,
            capture_output=True,
        )
        result = Path(str(sample) + ".txt").read_text().strip()
        if not result or result.startswith("[BLANK_AUDIO]"):
            raise ValueError("No speech recognized")
        return result[:1000]


def answer(text, context=None):
    body = {
        "messages": [
            {
                "role": "system",
                "content": "You are kiPhone, the family voice messenger. Answer the child's question directly in one or two short, accurate sentences suitable for a young child. If you do not know, say so. Never pretend to be a parent, send messages or contact anyone.",
            },
            *(context or []),
            {"role": "user", "content": text},
        ],
        "max_tokens": 90,
        "temperature": 0.22,
        "stream": False,
    }
    request = urllib.request.Request(
        "http://127.0.0.1:"
        + env_setting("AI_PORT", "18774")
        + "/v1/chat/completions",
        data=json.dumps(body).encode(),
        headers={"Content-Type": "application/json"},
    )
    with urllib.request.urlopen(request, timeout=100) as res:
        reply = json.load(res)["choices"][0]["message"]["content"].strip()
    if not reply:
        raise RuntimeError("Empty model reply")
    return reply[:700]


def canonical(data):
    """Emit a 44-byte PCM header for the embedded player even if input has metadata."""
    pcm(data)
    with wave.open(io.BytesIO(data), "rb") as w:
        frames = w.readframes(w.getnframes())
    buf = io.BytesIO()
    with wave.open(buf, "wb") as out:
        out.setparams((1, 2, 16000, 0, "NONE", "not compressed"))
        out.writeframes(frames)
    return buf.getvalue()


def opus(data):
    """Return the actual Ogg/Opus upload, including its container overhead."""
    return subprocess.run(
        ["ffmpeg", "-nostdin", "-hide_banner", "-loglevel", "error", "-f", "wav",
         "-i", "pipe:0", "-map_metadata", "-1", "-ar", "16000", "-ac", "1",
         "-c:a", "libopus", "-application", "voip", "-b:a", "16k", "-f", "ogg", "pipe:1"],
        input=canonical(data), capture_output=True, check=True, timeout=15
    ).stdout


def unpack_voice(data):
    """Decode the handset's 256-sample IMA blocks into the canonical playback WAV."""
    import struct
    if data[:4] != b'LIMA':
        return canonical(data)
    if len(data)<8: raise ValueError("Incomplete voice packet")
    count=int.from_bytes(data[4:8],'little')
    if not 1600<=count<=480000: raise ValueError("Invalid voice duration")
    steps=(7,8,9,10,11,12,13,14,16,17,19,21,23,25,28,31,34,37,41,45,50,55,60,66,73,80,88,97,107,118,130,143,157,173,190,209,230,253,279,307,337,371,408,449,494,544,598,658,724,796,876,963,1060,1166,1282,1411,1552,1707,1878,2066,2272,2499,2749,3024,3327,3660,4026,4428,4871,5358,5894,6484,7132,7845,8630,9493,10442,11487,12635,13899,15289,16818,18500,20350,22385,24623,27086,29794,32767)
    samples=bytearray(count*2);pos=8
    for offset in range(0,count,256):
        n=min(256,count-offset);end=pos+4+n//2
        if end>len(data):raise ValueError("Truncated voice block")
        prediction,index,reserved=struct.unpack_from('<hBB',data,pos)
        if index>88 or reserved:raise ValueError("Invalid voice block")
        struct.pack_into('<h',samples,2*offset,prediction)
        for i in range(1,n):
            code=(data[pos+4+(i-1)//2]>>(4*((i-1)%2)))&15
            step=steps[index]
            delta=(step>>3)+(step if code&4 else 0)+(step>>1 if code&2 else 0)+(step>>2 if code&1 else 0)
            prediction=max(-32768,min(32767,prediction+(-delta if code&8 else delta)))
            struct.pack_into('<h',samples,2*(offset+i),prediction)
            index=max(0,min(88,index+(-1,-1,-1,-1,2,4,6,8)[code&7]))
        pos=end
    if pos!=len(data): raise ValueError("Trailing voice packet data")
    out=io.BytesIO()
    with wave.open(out,'wb') as f:
        f.setparams((1,2,16000,0,'NONE','NONE'));f.writeframes(samples)
    return out.getvalue()


def import_voice(data):
    """Normalise a parent voice memo; reject oversize duration rather than clipping a sentence."""
    with tempfile.TemporaryDirectory() as directory:
        path=Path(directory)/'voice.wav'
        subprocess.run(["ffmpeg","-nostdin","-loglevel","error","-protocol_whitelist","pipe",
                        "-i","pipe:0","-map","0:a:0","-t","30.1","-ac","1","-ar","16000",str(path)],
                       input=data,capture_output=True,timeout=18,check=True)
        return canonical(path.read_bytes())
