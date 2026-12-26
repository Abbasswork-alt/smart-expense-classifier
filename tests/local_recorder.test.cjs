const assert = require("node:assert/strict");
const {readFileSync} = require("node:fs");
const vm = require("node:vm");
const test = require("node:test");

function setup() {
  const tracks = [{stop() { this.ended = true; }}];
  const input = {value: "usb"};
  const uploads = [];
  let grant;
  const media = {
    getUserMedia(options) {
      assert.equal(options.audio.deviceId.exact, "usb");
      return new Promise(resolve => { grant = () => resolve({getTracks: () => tracks}); });
    },
    async enumerateDevices() {return [];}
  };
  class Recorder {
    start() {this.state = "recording";}
    stop() {
      this.state = "inactive";
      this.ondataavailable({data: new Blob(["audio"])});
      this.onstop();
    }
  }
  class OfflineAudioContext {
    async decodeAudioData() {return {length: 2};}
    createBufferSource() {return {connect() {}, start() {}};}
    async startRendering() {return {getChannelData: () => [0.25, -0.5]};}
  }
  const context = {window: {}, navigator: {mediaDevices: media}, document: {getElementById: () => input},
    MediaRecorder: Recorder, OfflineAudioContext, AbortController, Blob, setTimeout, clearTimeout,
    async fetch(url, options) {
      uploads.push({url, options});
      return {ok: true, json: async () => ({text: "coffee for five dollars"})};
    }};
  vm.runInNewContext(readFileSync("app/violet_v3_web/recorder.js", "utf8"), context);
  const session = new context.window.VioletRecorder();
  session.lang = "en-US";
  session.onstart = session.onprocessing = () => {};
  return {session, grant: () => grant(), tracks, uploads};
}

test("finishing a recording releases the microphone and returns the transcript", async () => {
  const {session, grant, tracks, uploads} = setup();
  const finished = new Promise(resolve => {session.onend = resolve;});
  let transcript;
  session.onresult = event => {transcript = event.results[0][0].transcript;};
  const started = session.start();
  grant();
  await started;
  session.stop();
  await finished;
  assert.equal(uploads[0].url, "/api/dictate?language=en");
  assert.equal(uploads[0].options.body.size, 48);
  assert.equal(tracks[0].ended, true);
  assert.equal(transcript, "coffee for five dollars");
});

test("leaving the chat before permission is granted releases the late stream", async () => {
  const {session, grant, tracks, uploads} = setup();
  const started = session.start();
  session.abort();
  grant();
  await started;
  assert.equal(tracks[0].ended, true);
  assert.equal(uploads.length, 0);
});
