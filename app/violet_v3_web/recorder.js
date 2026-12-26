"use strict";

async function microphoneWave(blob) {
  const rate = 16000;
  const decoder = new OfflineAudioContext(1, 1, rate);
  const decoded = await decoder.decodeAudioData(await blob.arrayBuffer());
  const renderer = new OfflineAudioContext(1, decoded.length, rate);
  const source = renderer.createBufferSource();
  source.buffer = decoded;
  source.connect(renderer.destination);
  source.start();
  const samples = (await renderer.startRendering()).getChannelData(0);
  const buffer = new ArrayBuffer(44 + samples.length * 2);
  const bytes = new DataView(buffer);
  function tag(offset, text) {
    for (let i = 0; i < text.length; i++) bytes.setUint8(offset + i, text.charCodeAt(i));
  }
  tag(0, "RIFF");
  bytes.setUint32(4, buffer.byteLength - 8, true);
  tag(8, "WAVEfmt ");
  bytes.setUint32(16, 16, true);
  bytes.setUint16(20, 1, true);
  bytes.setUint16(22, 1, true);
  bytes.setUint32(24, rate, true);
  bytes.setUint32(28, rate * 2, true);
  bytes.setUint16(32, 2, true);
  bytes.setUint16(34, 16, true);
  tag(36, "data");
  bytes.setUint32(40, samples.length * 2, true);
  samples.forEach((sample, i) => {
    const value = Math.max(-1, Math.min(1, sample));
    bytes.setInt16(44 + i * 2, Math.round(value * (value < 0 ? 32768 : 32767)), true);
  });
  return new Blob([buffer], {type: "audio/wav"});
}

// Each recording owns its stream so switching chats discards late permission or network results.
class VioletRecorder {
  constructor() {
    this.cancelled = false;
    this.controller = new AbortController();
  }

  async start() {
    try {
      const inputs = document.getElementById("voice-input");
      const audio = {channelCount: 1, echoCancellation: false, noiseSuppression: false, autoGainControl: false};
      if (inputs.value) audio.deviceId = {exact: inputs.value};
      const stream = await navigator.mediaDevices.getUserMedia({audio});
      this.stream = stream;
      if (this.cancelled) {
        this.release();
        return;
      }
      const recorder = new MediaRecorder(stream);
      this.recorder = recorder;
      const chunks = [];
      recorder.ondataavailable = event => {
        if (event.data.size) chunks.push(event.data);
      };
      recorder.onstop = async () => {
        this.release();
        if (this.cancelled) return;
        this.onprocessing();
        try {
          const recording = await microphoneWave(new Blob(chunks, {type: recorder.mimeType}));
          if (this.cancelled) return;
          const response = await fetch("/api/dictate?language=" + this.lang.split("-")[0], {
            method: "POST", body: recording, signal: this.controller.signal
          });
          const data = await response.json();
          if (!response.ok) throw new Error(data.error || "Local transcription failed.");
          if (this.cancelled) return;
          if (data.text) this.onresult({results: [[{transcript: data.text}]]});
          this.onend();
        } catch (error) {
          if (!this.cancelled) this.onerror({message: error.message});
        }
      };
      recorder.onerror = () => {
        this.abort();
        this.onerror({error: "audio-capture"});
      };
      recorder.start();
      this.timer = setTimeout(() => this.stop(), 30000);
      this.onstart();
      this.updateInputs(inputs).catch(() => {});
    } catch (error) {
      this.release();
      if (error.name === "OverconstrainedError") document.getElementById("voice-input").value = "";
      if (!this.cancelled) this.onerror({error: error.name === "NotAllowedError" ? "not-allowed" : "audio-capture"});
    }
  }

  async updateInputs(select) {
    const devices = await navigator.mediaDevices.enumerateDevices();
    if (this.cancelled) return;
    const microphones = devices.filter(device => device.kind === "audioinput" && device.deviceId);
    const selected = select.value;
    select.replaceChildren(new Option("Default microphone", ""));
    microphones.forEach((device, index) => select.add(
      new Option(device.label || "Microphone " + (index + 1), device.deviceId)
    ));
    select.value = microphones.some(device => device.deviceId === selected) ? selected : "";
    select.hidden = microphones.length < 2;
  }

  release() {
    clearTimeout(this.timer);
    this.stream?.getTracks().forEach(track => track.stop());
  }

  stop() {
    if (this.recorder?.state === "recording") this.recorder.stop();
    else if (!this.recorder) {
      this.abort();
      this.onend();
    }
  }

  abort() {
    this.cancelled = true;
    this.controller.abort();
    if (this.recorder?.state === "recording") this.recorder.stop();
    this.release();
  }
}

window.VioletRecorder = VioletRecorder;
