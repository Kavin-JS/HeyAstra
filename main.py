import sounddevice as sd
import vosk
import json
import time
import queue
import threading
import subprocess
import sys
import tkinter as tk
from tkinter import font as tkfont
from datetime import datetime

# ==============================
# CONFIGURATION
# ==============================

WAKE_WORD = "astra"
WAKE_PHRASE = "hey astra"
COOLDOWN_SECONDS = 2.0
MODEL_PATH = "model"
SAMPLE_RATE = 16000
LED_ON_DURATION_MS = 2000

# ==============================
# SHARED STATE (thread-safe queue)
# ==============================

event_queue = queue.Queue()
stop_flag = threading.Event()

# ==============================
# DETECTION THREAD
# ==============================

def detection_worker(stop_flag):
    vosk.SetLogLevel(-1)
    event_queue.put(("status", "Loading model..."))

    try:
        model = vosk.Model(MODEL_PATH)
    except Exception as e:
        event_queue.put(("error", f"Model load failed: {e}"))
        event_queue.put(("mic_active", False))
        return

    grammar = '["astra", "hey astra", "[unk]"]'
    rec = vosk.KaldiRecognizer(model, SAMPLE_RATE, grammar)
    rec.SetWords(True)

    if stop_flag.is_set():  # stopped while the model was loading
        return

    audio_queue = queue.Queue()

    def audio_callback(indata, frames, time_info, status):
        if status:
            event_queue.put(("audio_status", str(status)))
        audio_queue.put(bytes(indata))

    detection_count = 0
    last_detection_time = 0

    event_queue.put(("mic_active", True))
    event_queue.put(("status", "Listening..."))

    try:
        with sd.RawInputStream(samplerate=SAMPLE_RATE, blocksize=8000, dtype="int16",
                                channels=1, callback=audio_callback):
            while not stop_flag.is_set():
                try:
                    data = audio_queue.get(timeout=0.2)
                except queue.Empty:
                    continue

                processing_start = time.time()

                if rec.AcceptWaveform(data):
                    result = json.loads(rec.Result())
                    text = result.get("text", "").lower().strip()

                    if text:
                        event_queue.put(("heard", text))

                    detected = (WAKE_WORD in text) or (WAKE_PHRASE in text)

                    if detected:
                        current_time = time.time()
                        if current_time - last_detection_time > COOLDOWN_SECONDS:
                            latency_ms = (time.time() - processing_start) * 1000

                            confidence = "N/A"
                            if "result" in result:
                                matching_words = [w for w in result["result"]
                                                   if w.get("word", "") in ["astra", "hey"]]
                                if matching_words:
                                    confs = [w.get("conf", 0) for w in matching_words]
                                    confidence = f"{sum(confs) / len(confs):.2f}"

                            detection_count += 1
                            last_detection_time = current_time

                            event_queue.put(("detection", {
                                "count": detection_count,
                                "text": text,
                                "confidence": confidence,
                                "latency_ms": latency_ms,
                                "timestamp": datetime.now().strftime("%H:%M:%S")
                            }))
                        else:
                            event_queue.put(("cooldown", True))
    except Exception as e:
        event_queue.put(("error", str(e)))
    else:
        event_queue.put(("status", "Stopped"))
    finally:
        event_queue.put(("mic_active", False))


# ==============================
# SOFTWARE ACTION
# Swap this function to change what happens on detection
# (e.g. play a sound, open a webpage) without touching detection logic.
# ==============================

def trigger_action(text):
    try:
        subprocess.Popen(["notify-send", "Voice Activation", f"Wake word detected: '{text}'"])
    except FileNotFoundError:
        print("(notify-send not found - install libnotify, or edit trigger_action() in main.py)")


# ==============================
# DASHBOARD UI
# ==============================

# Same colours as index.html
ROOM, FLOOR, SHADE, BULB_OFF = "#17233f", "#101a31", "#0c1428", "#2c3c64"
LAMP, BULB_ON, INK = "#ffc04a", "#fffbe8", "#1a2140"
TEXT, SOFT = "#eef3fb", "#a9badb"

class Dashboard:
    def __init__(self, root):
        self.root = root
        self.root.title("Astra")
        self.root.geometry("520x720")
        self.root.configure(bg=ROOM)
        self.root.protocol("WM_DELETE_WINDOW", self.on_close)

        self.thread = None
        self.led_reset_job = None

        title_font = tkfont.Font(family="Helvetica", size=26, weight="bold")
        label_font = tkfont.Font(family="Helvetica", size=12)
        value_font = tkfont.Font(family="Helvetica", size=12, weight="bold")

        # The hanging lamp is the LED: set_led() switches the bulb and the room.
        self.room = tk.Canvas(root, width=520, height=270, bg=ROOM, highlightthickness=0)
        self.room.pack(fill="x")
        # keep the lamp centred when the window is resized
        self.room.bind("<Configure>", lambda e: self.room.config(scrollregion=(260 - e.width // 2, 0, 260 + e.width // 2, 270)))
        self.room.create_line(260, 0, 260, 62, fill=SHADE, width=3)
        self.bulb = self.room.create_oval(236, 112, 284, 160, fill=BULB_OFF, outline="")
        self.room.create_rectangle(248, 60, 272, 74, fill=SHADE, outline="")
        self.room.create_arc(180, 72, 340, 200, start=0, extent=180, fill=SHADE, outline="")
        self.led_text = self.room.create_text(260, 206, text="Say \u201chey astra\u201d", font=title_font, fill=TEXT)
        self.heard_text = self.room.create_text(260, 242, text="", font=label_font, fill=SOFT, width=460)

        info_frame = tk.Frame(root, bg=FLOOR, padx=28, pady=18)
        info_frame.pack(fill="both", expand=True)

        self.rows = {}
        fields = [
            ("mic", "Microphone", "Off"),
            ("listening", "Listening", "Stopped"),
            ("wake_word", "Wake word", f"{WAKE_WORD} or {WAKE_PHRASE}"),
            ("detection_status", "Detection", "Waiting"),
            ("latency", "Latency", "-- ms"),
            ("confidence", "Confidence", "--"),
            ("count", "Times heard", "0"),
            ("last", "Last heard", "--"),
        ]

        for key, label_text, default in fields:
            row = tk.Frame(info_frame, bg=FLOOR)
            row.pack(fill="x", pady=5)
            tk.Label(row, text=label_text, font=label_font, bg=FLOOR,
                     fg=SOFT, anchor="w").pack(side="left")
            val_label = tk.Label(row, text=default, font=value_font,
                                 bg=FLOOR, fg=TEXT, anchor="e")
            val_label.pack(side="right")
            self.rows[key] = val_label

        btn_frame = tk.Frame(root, bg=FLOOR, padx=28)
        btn_frame.pack(fill="x", ipady=20)

        self.start_btn = tk.Button(btn_frame, text="Start listening", font=value_font,
                                   bg=LAMP, fg=INK, activebackground="#ffd27d", activeforeground=INK,
                                   disabledforeground="#8a6a2c", padx=20, pady=10, bd=0, highlightthickness=0,
                                   command=self.start_listening, relief="flat", cursor="hand2")
        self.start_btn.pack(side="left")

        self.stop_btn = tk.Button(btn_frame, text="Stop listening", font=value_font,
                                  bg=ROOM, fg=TEXT, activebackground="#24345a", activeforeground=TEXT,
                                  disabledforeground="#5f7096", padx=20, pady=10, bd=0, highlightthickness=0,
                                  command=self.stop_listening, relief="flat", state="disabled",
                                  cursor="hand2")
        self.stop_btn.pack(side="right")

        self.poll_queue()

    def start_listening(self):
        global stop_flag  # a fresh flag, so an earlier worker stays stopped
        stop_flag = threading.Event()
        self.rows["detection_status"].config(text="Waiting", fg=TEXT)
        self.rows["latency"].config(text="-- ms")
        self.thread = threading.Thread(target=detection_worker, args=(stop_flag,), daemon=True)
        self.thread.start()
        self.start_btn.config(state="disabled")
        self.stop_btn.config(state="normal")

    def stop_listening(self):
        stop_flag.set()
        self.start_btn.config(state="normal")
        self.stop_btn.config(state="disabled")
        self.rows["listening"].config(text="Stopped")
        self.rows["mic"].config(text="Off", fg=TEXT)

    def set_led(self, on):
        self.room.config(bg=LAMP if on else ROOM)
        self.room.itemconfig(self.bulb, fill=BULB_ON if on else BULB_OFF)
        self.room.itemconfig(self.led_text, text="Heard you" if on else "Say \u201chey astra\u201d", fill=INK if on else TEXT)
        self.room.itemconfig(self.heard_text, fill=INK if on else SOFT)

    def poll_queue(self):
        try:
            while True:
                kind, payload = event_queue.get_nowait()

                if kind == "status":
                    self.rows["listening"].config(text=payload)
                elif kind == "mic_active":
                    if payload:
                        self.rows["mic"].config(text="On", fg=LAMP)
                    else:
                        self.rows["mic"].config(text="Off", fg=TEXT)
                elif kind == "heard":
                    self.room.itemconfig(self.heard_text, text=f"Last words: {payload}")
                elif kind == "cooldown":
                    pass
                elif kind == "error":
                    self.rows["listening"].config(text=f"ERROR: {payload}")
                    print(f"ERROR: {payload}", file=sys.stderr)
                    self.start_btn.config(state="normal")
                    self.stop_btn.config(state="disabled")
                elif kind == "detection":
                    self.rows["detection_status"].config(text="Heard", fg=LAMP)
                    self.rows["latency"].config(text=f"{payload['latency_ms']:.1f} ms")
                    self.rows["confidence"].config(text=payload["confidence"])
                    self.rows["count"].config(text=str(payload["count"]))
                    self.rows["last"].config(text=payload["timestamp"])

                    self.set_led(True)
                    trigger_action(payload["text"])

                    if self.led_reset_job:
                        self.root.after_cancel(self.led_reset_job)
                    self.led_reset_job = self.root.after(LED_ON_DURATION_MS, self.reset_after_detection)

        except queue.Empty:
            pass

        self.root.after(50, self.poll_queue)

    def reset_after_detection(self):
        self.set_led(False)
        self.rows["detection_status"].config(text="Waiting", fg=TEXT)

    def on_close(self):
        stop_flag.set()
        self.root.after(150, self.root.destroy)


if __name__ == "__main__":
    root = tk.Tk()
    app = Dashboard(root)
    root.mainloop()
