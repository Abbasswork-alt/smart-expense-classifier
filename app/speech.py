"""Transcribe short mono PCM recordings on the Violet server."""
import base64
from functools import lru_cache
from io import BytesIO
from importlib.util import find_spec
import os
from pathlib import Path
import subprocess
import wave

MODEL = Path(__file__).resolve().parents[1] / "models" / "speech" / "whisper-small"
PROMPTS = {
    "ar": "مصاريف بلبنان. دفعت بالليرة أو بالدولار. حساب المطعم، البنزين، التاكسي، الخبز، الدواء، المشتريات، فنجان القهوة.",
    "mixed": "دفعت بالدولار عال shopping و عال coffee و عال gas. I paid in dollars.",
}


def small_available():
    files = ("model.bin", "config.json", "tokenizer.json", "vocabulary.txt")
    return all((MODEL / name).is_file() for name in files) and find_spec("faster_whisper") is not None


@lru_cache(maxsize=1)
def recognizer():
    from faster_whisper import WhisperModel
    return WhisperModel(str(MODEL), device="cpu", compute_type="int8", cpu_threads=4)


def windows_transcript(audio, language):
    script = Path(__file__).with_name("windows_dictation.ps1")
    try:
        result = subprocess.run(
            ["powershell.exe", "-NoProfile", "-NonInteractive", "-File", str(script), language],
            input=base64.b64encode(audio), capture_output=True, timeout=45,
            creationflags=subprocess.CREATE_NO_WINDOW,
        )
    except subprocess.TimeoutExpired:
        raise RuntimeError("Windows dictation timed out.") from None
    if result.returncode == 2:
        raise ValueError("This language needs the multilingual speech model or a matching Windows speech pack.")
    if result.returncode:
        raise RuntimeError("Windows dictation failed.")
    return result.stdout.decode("utf-8").strip()


def transcribe(audio, language):
    import numpy as np
    try:
        with wave.open(BytesIO(audio)) as recording:
            if (recording.getnchannels(), recording.getsampwidth(), recording.getframerate()) != (1, 2, 16000):
                raise ValueError("Record using 16 kHz mono audio.")
            count = recording.getnframes()
            if not 0 < count <= 32 * 16000:
                raise ValueError("Record up to 30 seconds at a time.")
            raw = recording.readframes(count)
            if len(raw) != 2 * count:
                raise ValueError("The audio recording is incomplete.")
    except (wave.Error, EOFError):
        raise ValueError("Violet couldn’t read the recording. Try again.") from None
    waveform = np.frombuffer(raw, dtype="<i2")
    if np.max(np.abs(waveform.astype(np.int32))) < 10:
        return ""
    if small_available():
        # Keep Arabic as the base language for Lebanese speech with English insertions.
        segments, _ = recognizer().transcribe(
            waveform.astype(np.float32) / 32768,
            language="ar" if language == "mixed" else language,
            task="transcribe",
            vad_filter=True,
            condition_on_previous_text=False,
            temperature=0,
            initial_prompt=PROMPTS.get(language),
        )
        return " ".join(segment.text.strip() for segment in segments).strip()
    if os.name == "nt" and language == "en":
        return windows_transcript(audio, language)
    raise RuntimeError("Install Whisper Small for multilingual dictation.")
