"""Transcribe short mono PCM recordings on the Violet server."""
import base64
from functools import lru_cache
from io import BytesIO
from importlib.util import find_spec
import os
from pathlib import Path
import re
import subprocess
import unicodedata
import wave

MODEL = Path(__file__).resolve().parents[1] / "models" / "speech" / "whisper-small"
PROMPTS = {
    "en": "I paid for groceries. I bought, for ten dollars, some fruit and a loaf of bread.",
    "ar": "مصاريف بلبنان. دفعت بالليرة أو بالدولار. حساب المطعم، البنزين، التاكسي، الخبز، الدواء، المشتريات، فنجان القهوة.",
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
    if result.returncode == 3:
        raise ValueError("The recording was unclear. Check the selected microphone and repeat the full note.")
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
    peak = np.max(np.abs(waveform.astype(np.int32)))
    if peak < 10:
        return ""
    if small_available():
        samples = waveform.astype(np.float32) / 32768
        if language in {"ar", "mixed"}:
            # Give quiet speech enough level for VAD. Cap gain on background noise.
            samples *= min(32, max(1, 4096 / peak))
        engine = recognizer()
        phrases = [(samples, language)]
        if language == "mixed":
            from faster_whisper.vad import get_speech_timestamps
            spans = get_speech_timestamps(samples, min_silence_duration_ms=250, speech_pad_ms=100)
            phrases = []
            for span in spans:
                phrase = samples[span["start"]:span["end"]]
                _, _, scores = engine.detect_language(phrase)
                base = max((s for s in scores if s[0] in {"ar", "en"}), key=lambda s: s[1])[0]
                phrases.append((phrase, base))
        words = []
        for phrase, base in phrases:
            segments, _ = engine.transcribe(
                phrase, language=base, task="transcribe", vad_filter=language != "mixed",
                condition_on_previous_text=False, temperature=0, initial_prompt=PROMPTS[base],
            )
            words.extend(segment.text.strip() for segment in segments)
        text = " ".join(words).strip()
        if language == "en":
            # Whisper occasionally spells a standalone English price with a CJK numeral.
            text = re.sub(r"\b[零一二三四五六七八九十百千]\b(?=\s+(?:dollars?|pounds?|cents?)\b)",
                          lambda m: str(int(unicodedata.numeric(m[0]))), text, flags=re.I)
        return text
    if os.name == "nt" and language == "en":
        return windows_transcript(audio, language)
    raise RuntimeError("Install Whisper Small for multilingual dictation.")
