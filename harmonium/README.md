# 🎹 Harmonium — Indian Classical Note Player

A desktop harmonium simulator for Indian classical music, built with Python,
tkinter and pygame. Play sargam (Sa Re Ga Ma Pa Dha Ni) on your computer
keyboard — hold a key to sustain the note, press several together for chords.

![Harmonium](screenshot.png)

## Features

- Full sargam octave (C4–C5) plus two lower notes (Dha, Ni)
- Komal (flat) and Tivra (sharp) black keys
- Hold multiple keys to play chords; notes sustain while held
- Clickable keys in a wood-and-brass harmonium design
- Additive synthesis (fundamental + 3 harmonics) — no audio files needed
- Works with keyboard or mouse

## Requirements

- Python 3.6+
- pygame 2.6+
- numpy

pygame 2.6 or newer is required: older pygame releases cannot build sound
buffers with numpy 2.x, which would leave the app silent.

## Installation

```bash
git clone https://github.com/<your-username>/harmonium.git
cd harmonium
pip install -r requirements.txt
python harmonium.py
```

On Windows you can also simply double-click `run_harmonium_windows.bat`.

> **Tip:** keep the file named `harmonium.py`. A name with spaces or brackets
> (for example `harmonium (1).py`) breaks the `python <file>` command and
> some launchers.

## Key map

White keys:

| Key | Note | Swara | Frequency |
|-----|--------------|-------|-----------|
| X | Dha (low) | ध | 220.00 Hz |
| Z | Ni (low) | नि | 246.94 Hz |
| A | Sa | स | 261.63 Hz |
| S | Re | रे | 293.66 Hz |
| D | Ga | ग | 329.63 Hz |
| F | Ma | म | 349.23 Hz |
| G | Pa | प | 392.00 Hz |
| H | Dha | ध | 440.00 Hz |
| J | Ni | नि | 493.88 Hz |
| K | Sa' (high) | सा | 523.25 Hz |

Black keys:

| Key | Note | Frequency |
|-----|-----------|-----------|
| W | Komal Re (रे॒) | 277.18 Hz |
| E | Komal Ga (ग॒) | 311.13 Hz |
| T | Tivra Ma (म॑) | 369.99 Hz |
| Y | Komal Dha (ध॒) | 415.30 Hz |
| U | Komal Ni (नि॒) | 466.16 Hz |

## How it works

Each key press synthesizes a 3-second looping tone — the fundamental plus
three harmonics at decreasing amplitudes (0.60 / 0.25 / 0.10 / 0.05). The
wave is normalized, given a 10 ms fade-in to avoid clicks, converted to
int16 and turned into a `pygame.sndarray` sound; releasing a key fades the
channel out over 200 ms. The interface is a single tkinter canvas that draws
the wooden case, brass nameplate, felt strips and every key individually,
so the app is one self-contained Python file with no image assets.

## Troubleshooting

**The window never appears / closes instantly** — run
`python harmonium_diagnostic.py` (from this folder). It checks Python,
tkinter, pygame, numpy and the audio device, and writes
`harmonium_report.txt` showing exactly which stage failed.

**Red banner: "no usable audio device"** — select a real output device in
your system sound settings, replug headphones or reconnect Bluetooth
speakers, and close other apps that may hold the device. RDP and WSL
sessions often have no audio redirection.

**Red banner: "packages missing"** — run `pip install -r requirements.txt`.

**`ModuleNotFoundError: No module named 'tkinter'`** — tkinter is not a pip
package. Windows: reinstall Python from [python.org](https://www.python.org/downloads/)
and tick *tcl/tk and IDLE* in the installer. Debian/Ubuntu:
`sudo apt install python3-tk`. Fedora: `sudo dnf install python3-tkinter`.

**`no display name and no $DISPLAY environment variable`** — you are in a
terminal session without a GUI (WSL, SSH). Run the app from a real desktop
session, or install an X server / use WSLg.

## Reporting issues

Run `python harmonium_diagnostic.py` and open an issue with the generated
`harmonium_report.txt` attached, plus what you expected and what happened.

## License

MIT — see [LICENSE](LICENSE).
