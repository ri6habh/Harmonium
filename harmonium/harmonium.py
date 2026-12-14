"""
╔══════════════════════════════════════════════════════════════╗
║           HARMONIUM — Indian Classical Note Player           ║
║                                                              ║
║  Play using keyboard keys:                                   ║
║  A  S  D  F  G  H  J  K  — Sa Re Ga Ma Pa Dha Ni Sa(high)  ║
║  W  E     T  Y  U        — Komal/Tivra (black keys)         ║
║                                                              ║
║  Install:  pip install pygame numpy                         ║
║  Run:      python harmonium.py                               ║
╚══════════════════════════════════════════════════════════════╝
"""

# ── tkinter import ───────────────────────────────────────────────────────
# If tkinter itself is missing, print what to install instead of dying
# with a raw traceback (which double-clickers never get to read).
try:
    import tkinter as tk
    from tkinter import font as tkfont
except Exception as _tk_err:
    print("ERROR: tkinter (the GUI library) is not available: {}".format(_tk_err))
    print()
    print("  Windows       : reinstall Python from https://www.python.org/downloads/")
    print("                 and tick 'tcl/tk and IDLE' in the installer.")
    print("  Ubuntu/Debian : sudo apt install python3-tk")
    print("  Fedora        : sudo dnf install python3-tkinter")
    try:
        input("\nPress Enter to close...")
    except Exception:
        pass
    raise SystemExit(1)

import threading
import time
import math

# ── Audio imports ────────────────────────────────────────────────────────
# NOTE: catch *every* exception, not just ImportError. If the audio device
# can't be opened (no speakers/headphones, Bluetooth in limbo, RDP session,
# WSL without audio...), pygame.mixer.init() raises pygame.error — and that
# used to kill the script BEFORE the window was ever created.
try:
    import pygame
    import pygame.sndarray
    import numpy as np
    pygame.mixer.init(frequency=44100, size=-16, channels=1, buffer=512)
    HAS_AUDIO = True
    AUDIO_ERROR = ""
except Exception as e:                    # ImportError, pygame.error, ...
    HAS_AUDIO = False
    AUDIO_ERROR = str(e)

# ══════════════════════════  COLOURS — Warm Wood  ════════════════════════
C = {
    "wood_dark":   "#2c1a0e",   # dark mahogany
    "wood_mid":    "#4a2c1a",   # medium wood
    "wood_light":  "#7a4a28",   # light wood
    "wood_grain":  "#3a2214",   # grain lines
    "brass":       "#c8960a",   # brass accents
    "brass_dark":  "#8a6400",   # dark brass
    "brass_light": "#f0c030",   # bright brass
    "ivory":       "#f5f0e0",   # white keys
    "ivory_press": "#e0d8c0",   # white key pressed
    "ivory_shadow":"#c8c0a8",   # white key bottom shadow
    "ebony":       "#1a1208",   # black keys
    "ebony_press": "#2a1e10",   # black key pressed
    "felt_red":    "#8b1a1a",   # red felt strip
    "felt_dark":   "#5a1010",   # dark felt
    "text_brass":  "#d4a820",   # brass text
    "text_ivory":  "#3a2010",   # dark text on ivory
    "text_light":  "#f0d898",   # light text on wood
    "text_dim":    "#8a6840",   # dim text
    "bg":          "#1e1008",   # very dark bg
    "note_glow":   "#ffcc44",   # note label glow
}

# ══════════════════════════  NOTE FREQUENCIES  ═══════════════════════════
# Indian Classical — C major scale mapped to Sa Re Ga Ma Pa Dha Ni
# Starting from middle C (C4 = 261.63 Hz)

NOTES = {
    # White keys (main octave)
    "a": {"name": "Sa",  "hindi": "स",  "freq": 261.63, "octave": 4, "black": False, "pos": 0},
    "s": {"name": "Re",  "hindi": "रे", "freq": 293.66, "octave": 4, "black": False, "pos": 1},
    "d": {"name": "Ga",  "hindi": "ग",  "freq": 329.63, "octave": 4, "black": False, "pos": 2},
    "f": {"name": "Ma",  "hindi": "म",  "freq": 349.23, "octave": 4, "black": False, "pos": 3},
    "g": {"name": "Pa",  "hindi": "प",  "freq": 392.00, "octave": 4, "black": False, "pos": 4},
    "h": {"name": "Dha", "hindi": "ध",  "freq": 440.00, "octave": 4, "black": False, "pos": 5},
    "j": {"name": "Ni",  "hindi": "नि", "freq": 493.88, "octave": 4, "black": False, "pos": 6},
    "k": {"name": "Sa'", "hindi": "सा", "freq": 523.25, "octave": 5, "black": False, "pos": 7},
    # Black keys (komal/tivra)
    "w": {"name": "Komal Re", "hindi": "रे॒", "freq": 277.18, "octave": 4, "black": True,  "pos": 0.5},
    "e": {"name": "Komal Ga", "hindi": "ग॒",  "freq": 311.13, "octave": 4, "black": True,  "pos": 1.5},
    "t": {"name": "Tivra Ma", "hindi": "म॑",  "freq": 369.99, "octave": 4, "black": True,  "pos": 3.5},
    "y": {"name": "Komal Dha","hindi": "ध॒",  "freq": 415.30, "octave": 4, "black": True,  "pos": 4.5},
    "u": {"name": "Komal Ni", "hindi": "नि॒", "freq": 466.16, "octave": 4, "black": True,  "pos": 5.5},
    # Extra lower octave
    "z": {"name": "Ni (low)", "hindi": "नि",  "freq": 246.94, "octave": 3, "black": False, "pos": -1},
    "x": {"name": "Dha (low)","hindi": "ध",   "freq": 220.00, "octave": 3, "black": False, "pos": -2},
}

WHITE_KEYS = ["x", "z", "a", "s", "d", "f", "g", "h", "j", "k"]
BLACK_KEYS = ["w", "e", "t", "y", "u"]

# ══════════════════════════  AUDIO ENGINE  ════════════════════════════════
class HarmoniumSynth:
    """Generates harmonium-like tones using pygame + numpy."""

    SAMPLE_RATE = 44100
    DURATION    = 3.0      # seconds per note buffer
    VOLUME      = 0.5

    def __init__(self):
        self._sounds  = {}   # freq -> pygame.Sound
        self._playing = {}   # freq -> channel
        self.build_error = ""
        if HAS_AUDIO:
            self._prebuild_notes()

    def _make_wave(self, freq):
        """Harmonium timbre: fundamental + 3 harmonics."""
        n = int(self.SAMPLE_RATE * self.DURATION)
        t = np.linspace(0, self.DURATION, n, endpoint=False)
        wave = (
            0.60 * np.sin(2 * np.pi * freq * 1 * t) +
            0.25 * np.sin(2 * np.pi * freq * 2 * t) +
            0.10 * np.sin(2 * np.pi * freq * 3 * t) +
            0.05 * np.sin(2 * np.pi * freq * 4 * t)
        )
        # Normalize and apply short fade-in to avoid click
        wave = wave / np.max(np.abs(wave))
        fade_samples = int(self.SAMPLE_RATE * 0.01)
        wave[:fade_samples] *= np.linspace(0, 1, fade_samples)
        # Convert to int16
        samples = (wave * 32767 * self.VOLUME).astype(np.int16)
        return samples

    def _prebuild_notes(self):
        """Pre-generate all note sounds at startup."""
        freqs = set(n["freq"] for n in NOTES.values())
        failures = 0
        for freq in freqs:
            try:
                samples = self._make_wave(freq)
                sound   = pygame.sndarray.make_sound(samples)
                sound.set_volume(self.VOLUME)
                self._sounds[freq] = sound
            except Exception as e:
                failures += 1
                print(f"Could not build note {freq}: {e}")
        # pygame < 2.6 cannot build sounds with numpy 2.x -> silent app
        if freqs and failures == len(freqs):
            self.build_error = ("note buffers could not be built "
                                f"(pygame {pygame.version.ver} + numpy {np.__version__}) "
                                "— run:  pip install --upgrade pygame")
        else:
            self.build_error = ""

    def note_on(self, freq):
        if not HAS_AUDIO: return
        if freq in self._playing: return
        sound = self._sounds.get(freq)
        if sound:
            ch = sound.play(-1)   # loop indefinitely
            if ch:
                self._playing[freq] = ch

    def note_off(self, freq):
        if not HAS_AUDIO: return
        ch = self._playing.pop(freq, None)
        if ch:
            ch.fadeout(200)   # 200ms fade out

    def close(self):
        if HAS_AUDIO:
            pygame.mixer.quit()

# ══════════════════════════  HARMONIUM UI  ═══════════════════════════════

class HarmoniumApp(tk.Tk):
    KEY_W   = 64    # white key width
    KEY_H   = 180   # white key height
    BKEY_W  = 40    # black key width
    BKEY_H  = 110   # black key height
    KEY_GAP = 3     # gap between white keys

    def __init__(self):
        super().__init__()
        self.title("Harmonium — Indian Classical")
        self.configure(bg=C["bg"])
        self.resizable(False, False)

        self._synth       = HarmoniumSynth()
        self._pressed     = set()
        self._press_time  = {}
        self._last_note   = ""
        self._notes_played= 0

        self._build_ui()
        self.bind("<KeyPress>",   self._on_key_press)
        self.bind("<KeyRelease>", self._on_key_release)
        self.focus_set()

    # ── Build UI ──────────────────────────────────────────────────────────
    def _build_ui(self):
        # ── Outer wood frame ──────────────────────────────────────────────
        outer = tk.Frame(self, bg=C["wood_dark"], padx=18, pady=18)
        outer.pack()

        # ── Top brass nameplate ───────────────────────────────────────────
        nameplate = tk.Canvas(outer, width=780, height=60,
                               bg=C["wood_dark"], highlightthickness=0)
        nameplate.pack()
        # Brass plate
        nameplate.create_rectangle(140, 8, 640, 52,
                                    fill=C["brass_dark"], outline=C["brass_light"], width=2)
        nameplate.create_rectangle(144, 12, 636, 48,
                                    fill=C["brass"], outline="", width=0)
        # Engraved text
        nameplate.create_text(390, 30,
                               text="❧  HARMONIUM  ❧",
                               font=("Georgia", 16, "bold"),
                               fill=C["wood_dark"])
        nameplate.create_text(390, 30,
                               text="❧  HARMONIUM  ❧",
                               font=("Georgia", 16, "bold"),
                               fill=C["brass_dark"])
        # Screws
        for x in [155, 625]:
            nameplate.create_oval(x-6, 22, x+6, 34,
                                   fill=C["brass_dark"], outline=C["brass_light"])
            nameplate.create_line(x-3, 28, x+3, 28, fill=C["brass_light"], width=1)

        # ── Wood grain panel ──────────────────────────────────────────────
        grain = tk.Canvas(outer, width=780, height=32,
                           bg=C["wood_mid"], highlightthickness=0)
        grain.pack()
        for i in range(0, 780, 18):
            alpha = 0.3 + 0.4 * math.sin(i * 0.15)
            grain.create_line(i, 0, i + 8, 32, fill=C["wood_grain"], width=1)

        # ── Felt strip (red) ──────────────────────────────────────────────
        felt = tk.Frame(outer, bg=C["felt_red"], height=12)
        felt.pack(fill="x")
        tk.Frame(outer, bg=C["felt_dark"], height=3).pack(fill="x")

        # ── Keys canvas ───────────────────────────────────────────────────
        n_white = len(WHITE_KEYS)
        canvas_w = n_white * (self.KEY_W + self.KEY_GAP) + self.KEY_GAP
        canvas_h = self.KEY_H + 40

        self._canvas = tk.Canvas(outer, width=canvas_w, height=canvas_h,
                                  bg=C["wood_dark"], highlightthickness=0)
        self._canvas.pack()

        # Draw keys
        self._key_items = {}   # key_char -> canvas item id
        self._draw_keys(canvas_w, canvas_h)

        # ── Lower felt strip ──────────────────────────────────────────────
        tk.Frame(outer, bg=C["felt_dark"], height=3).pack(fill="x")
        tk.Frame(outer, bg=C["felt_red"], height=8).pack(fill="x")

        # ── Lower wood panel ──────────────────────────────────────────────
        lower = tk.Canvas(outer, width=780, height=70,
                           bg=C["wood_mid"], highlightthickness=0)
        lower.pack()

        # Note display
        self._lower = lower   # store ref for updates

        self._note_display = lower.create_text(
            390, 20, text="— —",
            font=("Georgia", 18, "bold"),
            fill=C["text_brass"])

        self._hindi_display = lower.create_text(
            390, 46, text="press a key to play",
            font=("Georgia", 13),
            fill=C["text_dim"])

        # ── Keyboard guide ────────────────────────────────────────────────
        guide = tk.Canvas(outer, width=780, height=56,
                           bg=C["wood_dark"], highlightthickness=0)
        guide.pack()

        guide.create_text(390, 14,
            text="WHITE KEYS:  X  Z  A  S  D  F  G  H  J  K",
            font=("Courier New", 9), fill=C["text_dim"])
        guide.create_text(390, 30,
            text="BLACK KEYS:  W  E     T  Y  U",
            font=("Courier New", 9), fill=C["text_dim"])
        guide.create_text(390, 46,
            text="Hold multiple keys to play chords  ·  Release to stop",
            font=("Courier New", 8), fill=C["brass_dark"])

        # ── No audio warning ─────────────────────────────────────────────
        if not HAS_AUDIO:
            if "No module named" in AUDIO_ERROR:
                why = "pip install pygame numpy  — packages missing"
            else:
                why = f"no usable audio device  —  {AUDIO_ERROR[:60]}"
        elif self._synth.build_error:
            why = self._synth.build_error
        else:
            why = None
        if why:
            warn = tk.Label(outer,
                text=f"  ⚠  audio disabled:  {why}  ⚠  ",
                font=("Courier New", 9, "bold"),
                bg="#5a1010", fg="#ffaaaa",
                pady=6, wraplength=740, justify="center")
            warn.pack(fill="x")

    def _draw_keys(self, canvas_w, canvas_h):
        """Draw all white then black keys on the canvas."""
        gap = self.KEY_GAP
        kw  = self.KEY_W
        kh  = self.KEY_H

        # ── White keys ────────────────────────────────────────────────────
        for i, key in enumerate(WHITE_KEYS):
            x = gap + i * (kw + gap)
            y = 20
            note = NOTES[key]

            # Shadow (bottom depth)
            shadow = self._canvas.create_rectangle(
                x+3, y+kh-6, x+kw+3, y+kh+6,
                fill=C["ivory_shadow"], outline="")

            # Main key body
            rect = self._canvas.create_rectangle(
                x, y, x+kw, y+kh,
                fill=C["ivory"], outline=C["wood_grain"], width=1)

            # Key highlight (top shine)
            self._canvas.create_rectangle(
                x+2, y+2, x+kw-2, y+12,
                fill="#ffffff", outline="")

            # Note name label
            self._canvas.create_text(
                x + kw//2, y + kh - 32,
                text=note["name"],
                font=("Georgia", 9, "bold"),
                fill=C["text_ivory"])

            # Hindi label
            self._canvas.create_text(
                x + kw//2, y + kh - 16,
                text=note["hindi"],
                font=("Georgia", 11),
                fill=C["wood_light"])

            # Keyboard letter
            self._canvas.create_rectangle(
                x + kw//2 - 10, y + kh - 68,
                x + kw//2 + 10, y + kh - 48,
                fill=C["brass_dark"], outline=C["brass"], width=1)
            self._canvas.create_text(
                x + kw//2, y + kh - 58,
                text=key.upper(),
                font=("Courier New", 9, "bold"),
                fill=C["brass_light"])

            self._key_items[key] = rect

            # Bind mouse
            self._canvas.tag_bind(rect,   "<ButtonPress-1>",
                                   lambda e, k=key: self._mouse_press(k))
            self._canvas.tag_bind(rect,   "<ButtonRelease-1>",
                                   lambda e, k=key: self._mouse_release(k))
            self._canvas.tag_bind(shadow, "<ButtonPress-1>",
                                   lambda e, k=key: self._mouse_press(k))
            self._canvas.tag_bind(shadow, "<ButtonRelease-1>",
                                   lambda e, k=key: self._mouse_release(k))

        # ── Black keys ────────────────────────────────────────────────────
        # Map: position offset between white keys
        black_positions = {
            "w": 1,   # between X(0) and Z(1) ... actually between Z and A
            "e": 2,   # between A and S
            "t": 4,   # between D and F
            "y": 5,   # between F and G ... actually G and H
            "u": 6,   # between H and J
        }
        # Recalculate: black key sits between white keys at index i and i+1
        # W=w(between z=1 and a=2), e(between s=3 and d=4),
        # t(between f=5 and g=6... wait, no Ga-Ma gap)
        # Let me map explicitly by white key index
        black_after = {
            "w": 1,   # after WHITE_KEYS[1] = z
            "e": 2,   # after WHITE_KEYS[2] = a
            "t": 4,   # after WHITE_KEYS[4] = d ... Ma has no komal, Tivra Ma after Ga
            "y": 6,   # after WHITE_KEYS[6] = g
            "u": 7,   # after WHITE_KEYS[7] = h
        }

        bkw = self.BKEY_W
        bkh = self.BKEY_H

        for key, after_idx in black_after.items():
            note = NOTES[key]
            # Centre black key in the gap between white keys
            x_white = gap + after_idx * (kw + gap)
            x = x_white + kw//2 - bkw//2 + gap//2
            y = 20

            # Shadow
            self._canvas.create_rectangle(
                x+3, y, x+bkw+3, y+bkh+4,
                fill="#000000", outline="")

            # Main black key
            rect = self._canvas.create_rectangle(
                x, y, x+bkw, y+bkh,
                fill=C["ebony"], outline=C["wood_dark"], width=1)

            # Top shine
            self._canvas.create_rectangle(
                x+3, y+2, x+bkw-3, y+10,
                fill="#2a1e14", outline="")

            # Note name
            self._canvas.create_text(
                x + bkw//2, y + bkh - 28,
                text=note["name"].split()[0],
                font=("Georgia", 7),
                fill=C["text_dim"])

            # Keyboard letter
            self._canvas.create_rectangle(
                x + bkw//2 - 9, y + bkh - 60,
                x + bkw//2 + 9, y + bkh - 44,
                fill=C["brass_dark"], outline=C["brass"], width=1)
            self._canvas.create_text(
                x + bkw//2, y + bkh - 52,
                text=key.upper(),
                font=("Courier New", 8, "bold"),
                fill=C["brass_light"])

            self._key_items[key] = rect

            self._canvas.tag_bind(rect, "<ButtonPress-1>",
                                   lambda e, k=key: self._mouse_press(k))
            self._canvas.tag_bind(rect, "<ButtonRelease-1>",
                                   lambda e, k=key: self._mouse_release(k))

    # ── Key press / release ───────────────────────────────────────────────
    def _on_key_press(self, event):
        key = event.keysym.lower()
        if key in NOTES and key not in self._pressed:
            self._pressed.add(key)
            self._play_note(key)

    def _on_key_release(self, event):
        key = event.keysym.lower()
        if key in NOTES and key in self._pressed:
            self._pressed.discard(key)
            self._stop_note(key)

    def _mouse_press(self, key):
        if key not in self._pressed:
            self._pressed.add(key)
            self._play_note(key)

    def _mouse_release(self, key):
        self._pressed.discard(key)
        self._stop_note(key)

    def _play_note(self, key):
        note = NOTES[key]
        freq = note["freq"]
        self._synth.note_on(freq)
        self._highlight_key(key, True)
        self._update_display(note)
        self._notes_played += 1

    def _stop_note(self, key):
        note = NOTES[key]
        self._synth.note_off(note["freq"])
        self._highlight_key(key, False)
        if not self._pressed:
            self._lower.itemconfig(self._note_display,
                                    text="— —", fill=C["text_brass"])
            self._lower.itemconfig(self._hindi_display,
                                    text="press a key to play",
                                    fill=C["text_dim"])

    def _highlight_key(self, key, pressed):
        item = self._key_items.get(key)
        if not item: return
        is_black = NOTES[key]["black"]
        if pressed:
            color = C["ebony_press"] if is_black else C["ivory_press"]
        else:
            color = C["ebony"] if is_black else C["ivory"]
        self._canvas.itemconfig(item, fill=color)

    def _update_display(self, note):
        display = f"{note['name']}  ({note['octave']})"
        self._lower.itemconfig(self._note_display,
                                text=display, fill=C["note_glow"])
        self._lower.itemconfig(self._hindi_display,
                                text=note["hindi"], fill=C["text_light"])
        # Flash back to normal
        self.after(400, lambda: self._lower.itemconfig(
            self._note_display, fill=C["text_brass"]))

    # ── Cleanup ───────────────────────────────────────────────────────────
    def on_close(self):
        self._synth.close()
        self.destroy()


# ══════════════════════════  ENTRY  ══════════════════════════════════════
if __name__ == "__main__":
    try:
        app = HarmoniumApp()
        app.protocol("WM_DELETE_WINDOW", app.on_close)
        app.mainloop()
    except Exception:
        # Never die silently: log, show, and keep the console open.
        import os
        import traceback
        err = traceback.format_exc()
        try:
            log_path = os.path.join(
                os.path.dirname(os.path.abspath(__file__)), "harmonium_error.log")
            with open(log_path, "w") as f:
                f.write(err)
        except Exception:
            log_path = "(could not write log file)"
        print(err)
        print("This error was also saved to:", log_path)
        try:
            from tkinter import messagebox
            _r = tk.Tk()
            _r.withdraw()
            messagebox.showerror("Harmonium failed to start",
                                 err + "\nSaved to: " + log_path)
            _r.destroy()
        except Exception:
            pass
        try:
            input("\nPress Enter to close...")
        except Exception:
            pass
