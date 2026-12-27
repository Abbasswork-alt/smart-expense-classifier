# Voice input check — 27 December 2026

English dictation passed in headless Microsoft Edge against the local Violet studio on port 8543, using generated speech as simulated microphone input.

- Spoken sample: `Coffee for five dollars` (Windows speech synthesis, 16 kHz mono PCM).
- Browser draft: `Coffee for $5.00`; Analyze became enabled and the draft remained editable.
- The real browser MediaRecorder captured the sample, converted it to WAV and posted it to `/api/dictate?language=en`. The server used the installed Windows English recognizer.
- One second of silence returned HTTP 200 with an empty transcript.
- All three Node voice/recorder checks and all three Python dictation checks passed in the project virtual environment.

The initial real-audio request returned HTTP 503. `app/windows_dictation.ps1` successfully recognized the sentence but called `Recognize()` again after Windows detached the completed WAV input. This raised “No audio input is supplied” and discarded the transcript. The loop now stops when the recognizer audio state is Stopped; the real browser test passed after the fix.

The restricted execution environment cannot access the Windows speech engine, so the successful real-engine/browser test ran outside that restriction. No physical microphone or human speech was tested. Whisper Small/faster-whisper is absent; Arabic still depends on browser speech recognition and was not verified. This is a functional smoke test, not an accuracy benchmark.

Temporary browser driver, synthesized WAV, logs and machine-readable result: `tmp/voice-check-20261227/`. The isolated headless browser was closed after testing. The local studio remains running at http://127.0.0.1:8543 for a physical microphone check.
