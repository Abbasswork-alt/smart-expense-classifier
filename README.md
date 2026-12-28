# Smart Expense Classifier

## Engineering review and deployment budget

Open [Violet’s review and cost calculator](reports/deployment_review/index.html) in a browser from a local checkout. The page works offline and includes model benchmarks, launch recommendations and adjustable hosting estimates. Keep the two JSON files beside it to access the measurement details.

To serve the report locally from the repository root, run `python -m http.server 8550 --bind 127.0.0.1 --directory reports/deployment_review` and visit [the cost calculator](http://127.0.0.1:8550/#cost).

## Project overview

Violet chat can collect opt-in corrections, recommendations, and notes. See [Feedback and reinforcement learning setup](docs/feedback-learning.md) for the review queue and offline accept-or-ask experiment.


Individual classifiers predict one category per description. Violet's experimental
Multiple Unified mode splits first and classifies each segment; see the [handoff](HANDOFF.md)
for its later end-to-end audits and limitations. Existing datasets and models are preserved.

## Open Violet Studio after pulling updates

Stop any previous Studio process on port 8544 with Ctrl+C in its terminal. Run these commands from the repository root with your project Python environment active.

```powershell
git switch main
git pull --ff-only origin main
python -m uvicorn app.violet_v3:app --host 127.0.0.1 --port 8544
```

Open [Violet Studio](http://127.0.0.1:8544/) on the same computer. A new chat shows the receipt illustration and a **Shuffle** button. If an older tab still shows the previous layout, copy any temporary notes you need before pressing **Ctrl+F5**. The server loads the interface directly from `app/violet_v3_web/` without a frontend build.

The Streamlit classifier in `app/main.py` and the engineering report on port 8550 are separate from Studio.

## Run Violet on Android Studio

1. In Android Studio, choose **File → Open** and select `mobile/studio`. Let Gradle sync. This project uses JDK 17, Android SDK Platform 35, Build Tools 35.0.0 and an Android 8.0 (API 26) or newer device. Use SDK Manager to install missing SDK components.
2. In a PowerShell terminal at the **repository root**, start the full studio with the project environment. If the website is already running on port 8544, keep that process running.

   ```powershell
   .\.venv\Scripts\python.exe -m uvicorn app.violet_v3:app --host 127.0.0.1 --port 8544
   ```

3. Start an emulator in **Device Manager**, or connect your Android phone by USB, enable **USB debugging**, and accept the computer authorization on the phone. In a second PowerShell terminal, connect the device to the studio.

   ```powershell
   $adb = "$env:LOCALAPPDATA\Android\Sdk\platform-tools\adb.exe"
   & $adb devices
   & $adb reverse tcp:8544 tcp:8544
   ```

   If several devices are listed, run `& $adb -s DEVICE_SERIAL reverse tcp:8544 tcp:8544` using the serial of the device selected in Studio. Repeat after reconnecting or restarting the device. If the connection fails, first open http://127.0.0.1:8544 on the PC to check the server.
4. Select **app** and your device in the Android Studio toolbar, then press **Run ▶**. Keep the PC server and the device connection active.
5. **Purchase ensemble** is selected on launch. Tap its name to view standby models. With **Groq assistance** enabled, the server uses its configured `GROQ_API_KEY` from the project `.env`. To dictate, select the language, tap the mic, allow audio recording, speak, and tap again. Review the draft and press the send button. For emulator speech, enable **Extended controls → Microphone → Virtual microphone uses host audio input**. See **Local voice input** below for multilingual Whisper setup.
6. For recommendations or notes, turn on **Save as feedback**, select **Recommendation** or **Note**, enter the message and tap the send button. Use the navigation menu to open review. The Android and desktop browser profiles have separate histories.

An existing installation can keep its app data when updated with the same signing key. If Android reports `INSTALL_FAILED_UPDATE_INCOMPATIBLE`, use the original signing key for an in-place upgrade, or use a fresh emulator to try the build. Uninstalling clears the local chat history and the profile used to access saved feedback.

## Local voice input

The studio records up to 30 seconds per note. Select the language, tap the microphone, speak the whole purchase note and tap again. Review the draft and choose Analyze to extract each item and price.

To enable local Whisper Small, run these commands from the project root with the studio's Python environment active, then restart the studio.

```powershell
python -m pip install faster-whisper==1.2.1
python -c "from huggingface_hub import snapshot_download; snapshot_download('Systran/faster-whisper-small', local_dir='models/speech/whisper-small', allow_patterns=['model.bin','config.json','tokenizer.json','vocabulary.txt'])"
```
