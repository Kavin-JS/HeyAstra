<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset=".github/readme/dark/hero.svg">
    <img src=".github/readme/light/hero.svg" alt="ASTRA: Say the name. The light comes on. No cloud involved." width="100%">
  </picture>
</p>

I built this working, offline, real-time voice wake-word detection prototype with a live
dashboard, virtual LED, latency measurement, and a triggerable software action.
It is my laptop-based validation environment for a future ESP32-S3 deployment.

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset=".github/readme/dark/stats.svg">
    <img src=".github/readme/light/stats.svg" alt="100% offline recognition; ~40 MB speech model; 2 wake phrases; 0 API keys" width="100%">
  </picture>
</p>

<p align="center">
  <a href="docs/demo.mp4"><img src="docs/demo.gif" alt="The dashboard ignores other speech, then its lamp comes on when it hears hey astra" width="100%"></a>
</p>

<p align="center"><sub><a href="docs/demo.mp4">Watch the full demo with sound</a> (36 seconds). The voice is synthesized; the detections are a real recorded run. It shows the earlier web design.</sub></p>

<p align="center">
  <img src="docs/screenshots/dashboard.png" alt="Web dashboard: hanging lamp, voice history, log-mel spectrogram and MFCC" width="68%">
  <img src="docs/screenshots/desktop.png" alt="Desktop window with the lamp lit" width="29%">
</p>

<p align="center"><sub>The web dashboard (replaying the demo audio) and the desktop window.</sub></p>

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset=".github/readme/dark/card-1.svg">
    <img src=".github/readme/light/card-1.svg" alt="Restricted grammar: Vosk listens only for &quot;astra&quot; and &quot;hey astra&quot;, which made the short name reliable in testing." width="49%">
  </picture>
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset=".github/readme/dark/card-2.svg">
    <img src=".github/readme/light/card-2.svg" alt="Real confidence: Scores come from the decoder, one per recognised word." width="49%">
  </picture>
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset=".github/readme/dark/card-3.svg">
    <img src=".github/readme/light/card-3.svg" alt="Visible response: A virtual LED, a desktop notification and a live dashboard." width="49%">
  </picture>
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset=".github/readme/dark/card-4.svg">
    <img src=".github/readme/light/card-4.svg" alt="Headed for ESP32-S3: The laptop proves the pipeline before it moves to hardware." width="49%">
  </picture>
</p>

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset=".github/readme/dark/flow.svg">
    <img src=".github/readme/light/flow.svg" alt="From sound to response: Microphone, then Vosk, then Match, then LED + action, then Dashboard" width="100%">
  </picture>
</p>

<a id="how-it-works"></a>

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset=".github/readme/dark/h-01.svg">
    <img src=".github/readme/light/h-01.svg" alt="How it works" width="100%">
  </picture>
</p>

```
Laptop Microphone
      |
sounddevice (live audio capture)
      |
Vosk (offline speech recognition, restricted grammar)
      |
Wake-word text match ("astra" / "hey astra")
      |
Confidence + latency measured
      |
Virtual LED ON, notification triggered
      |
Tkinter dashboard updates
```

**Why Vosk instead of a "real" wake-word engine (Porcupine / microWakeWord):**
Vosk is fully offline, needs no API key or account, installs with a single
`pip install`, and ships small pre-trained models with no training step.
It does continuous speech-to-text; the wake word is detected by restricting
its recognition grammar to `["astra", "hey astra", "[unk]"]`, which made
detection of the short name reliable in testing (unrestricted recognition
frequently misheard "astra" as similar-sounding words).

Confidence scores shown in the dashboard are **real per-word confidence
values from Vosk's decoder** (`SetWords(True)`), not invented numbers.

The latency figure shown is **recognition processing time** (time from
final audio chunk to result parsed) - not full microphone-to-GPIO latency.
I say the same in the code.

<a id="project-structure"></a>

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset=".github/readme/dark/h-02.svg">
    <img src=".github/readme/light/h-02.svg" alt="Project structure" width="100%">
  </picture>
</p>

```
voice_wake_system/
|-- main.py            <- Desktop window (run this for the demo)
|-- server.py          <- Web dashboard server
|-- index.html         <- Web dashboard page
|-- astra_detector.py  <- Detector that feeds the web dashboard
|-- wake_test.py        <- Terminal-only detection test (no GUI, for debugging)
|-- mic_test.py          <- Raw microphone hardware test (no speech recognition)
|-- download_model.py     <- One-time script to fetch the offline model
|-- requirements.txt
|-- README.md
```

A flat structure was used deliberately instead of splitting into audio/
detection/ui/utils packages, since a single-file core is more reliable to
debug quickly before a live demo.

<a id="setup"></a>

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset=".github/readme/dark/h-03.svg">
    <img src=".github/readme/light/h-03.svg" alt="Setup" width="100%">
  </picture>
</p>

```bash
cd HeyAstra

# create and activate a virtual environment
python3 -m venv venv
source venv/bin/activate          # bash/zsh
# or: source venv/bin/activate.fish   (fish shell)

# install dependencies
pip install -r requirements.txt

# download the offline speech model (~40MB, one-time)
python download_model.py
```

<a id="verifying-each-layer-recommended-before-the-demo"></a>

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset=".github/readme/dark/h-04.svg">
    <img src=".github/readme/light/h-04.svg" alt="Verifying each layer (recommended before the demo)" width="100%">
  </picture>
</p>

```bash
# 1. Confirm the microphone captures audio at all
python mic_test.py

# 2. Confirm wake-word detection works in the terminal (no GUI)
python wake_test.py
# Say "astra" or "hey astra" a few times, Ctrl+C to stop

# 3. Run the full dashboard
python main.py
```

<a id="using-the-dashboard"></a>

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset=".github/readme/dark/h-05.svg">
    <img src=".github/readme/light/h-05.svg" alt="Using the dashboard" width="100%">
  </picture>
</p>

1. Run `python main.py`
2. Click **Start listening**
3. Say **"Hey Astra"** (or just "Astra")
4. The lamp comes on, latency and confidence are displayed, and a desktop
   notification fires
5. The lamp goes off again after ~2 seconds; the system keeps listening
6. Click **Stop listening** to end the session cleanly

For the web dashboard, install three more packages and run the server and the
detector in two terminals:

```bash
pip install flask requests scipy
python server.py             # then open http://127.0.0.1:5000
python astra_detector.py     # second terminal, uses the microphone
```

<a id="changing-the-wake-word"></a>

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset=".github/readme/dark/h-06.svg">
    <img src=".github/readme/light/h-06.svg" alt="Changing the wake word" width="100%">
  </picture>
</p>

Edit the two constants near the top of `main.py` (and `wake_test.py` if you
want the terminal test to match):

```python
WAKE_WORD = "astra"
WAKE_PHRASE = "hey astra"
```

Also update the `grammar` line to include your new word(s):

```python
grammar = '["astra", "hey astra", "[unk]"]'
```

Short or unusual words may need testing - Vosk's small model can misrecognize
uncommon short words even with a restricted grammar.

<a id="changing-the-software-action"></a>

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset=".github/readme/dark/h-07.svg">
    <img src=".github/readme/light/h-07.svg" alt="Changing the software action" width="100%">
  </picture>
</p>

The action triggered on detection lives in one function in `main.py`:

```python
def trigger_action(text):
    subprocess.Popen(["notify-send", "Voice Activation", f"Wake word detected: '{text}'"])
```

It currently fires a Linux desktop notification via `notify-send`. To swap it
for a sound or a webpage, replace the body of this function only - nothing
else in the detection or UI code needs to change. If `notify-send` isn't
available on a machine, install `libnotify` (`sudo pacman -S libnotify` on
Arch/CachyOS, `sudo apt install libnotify-bin` on Debian/Ubuntu), or just
swap the action.

<a id="troubleshooting"></a>

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset=".github/readme/dark/h-08.svg">
    <img src=".github/readme/light/h-08.svg" alt="Troubleshooting" width="100%">
  </picture>
</p>

- **`ModuleNotFoundError: No module named '_tkinter'`** - install the OS
  package: `sudo pacman -S tk` (Arch/CachyOS) or `sudo apt install python3-tk`
  (Debian/Ubuntu).
- **`externally-managed-environment` pip error** - you're not inside the venv.
  Run `source venv/bin/activate` (or `.fish` variant) first.
- **No detections despite speaking clearly** - run `mic_test.py` first to
  confirm the hardware mic level isn't near zero (check for OS-level mute).
- **Wake word never triggers / wrong text recognized** - run `wake_test.py`
  and watch the `Heard: '...'` lines to see exactly what Vosk transcribes,
  then adjust `WAKE_WORD`/`WAKE_PHRASE`/`grammar` to match.
- **Vosk model errors on load** - confirm `python download_model.py` was run
  and a `model/` folder exists in the project directory with files inside it.

<a id="path-to-esp32-s3"></a>

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset=".github/readme/dark/h-09.svg">
    <img src=".github/readme/light/h-09.svg" alt="Path to ESP32-S3" width="100%">
  </picture>
</p>

My prototype validates the detection and response pipeline on a laptop.
For the ESP32-S3 target, the same "wake word detected" event would trigger
a GPIO write (physical LED) instead of the virtual LED and desktop
notification used here. The detection engine itself (Vosk) is not meant to
run on the ESP32-S3 - a lightweight on-device model (e.g. microWakeWord)
would replace it for the embedded deployment; this repo's job is to prove
out the surrounding pipeline logic (capture -> detect -> confidence ->
latency -> action -> dashboard) before that hardware integration work.

---

<p align="center">
  The light answers to Astra. The bugs answer to <a href="https://github.com/Kavin-JS">Kavin J S</a>, for team Signal Seekers, Smart India Hackathon 2026.<br>
  <a href="https://kavinjs.me">Portfolio</a> · <a href="https://www.linkedin.com/in/kavinjs/">LinkedIn</a> · <a href="https://leetcode.com/u/kavinjs/">LeetCode</a> · <a href="mailto:kavinjs.dev@gmail.com">Email</a>
</p>
