#!/usr/bin/env python3
# -*- coding: ascii -*-
"""
HARMONIUM STARTUP DIAGNOSTIC
Run this on the machine where the harmonium does not load:

    python harmonium_diagnostic.py

(double-click it if .py is associated with Python).
It checks Python, tkinter, pygame, numpy and the audio device,
prints PASS/FAIL for each stage, and writes harmonium_report.txt.
Send that report back so the exact cause can be pinpointed.

Written to run on any Python (2 or 3) and print pure ASCII, so it
can never fail to load itself.
"""
from __future__ import print_function

import os
import sys
import glob
import platform

LINES = []
CHECKS = []


def log(msg=""):
    try:
        print(msg)
    except Exception:
        pass
    LINES.append(str(msg))


def section(title):
    log("")
    log("=" * 62)
    log(title)
    log("=" * 62)


def check(name, ok, detail=""):
    CHECKS.append((name, ok))
    line = "[%s] %s" % ("PASS" if ok else "FAIL", name)
    if detail:
        line += "  --  " + detail
    log(line)


def pause():
    try:
        input_fn = raw_input       # Python 2
    except NameError:
        input_fn = input            # Python 3
    try:
        input_fn("\nPress Enter to close...")
    except Exception:
        pass


# ---------------------------------------------------------------- 1. Python
section("1. Python")
log("version    : %s" % sys.version.replace("\n", " "))
log("executable : %s" % sys.executable)
log("system     : %s %s (%s)" % (platform.system(), platform.release(),
                                 platform.machine()))
v = sys.version_info
check("Python 3.6 or newer", v >= (3, 6),
      "you are running %d.%d.%d" % (v.major, v.minor, v.micro))
if v < (3, 6):
    log("  fix -> install Python 3 from https://www.python.org/downloads/")
    log("        then run:  py -3 harmonium.py     (on Windows)")

here = os.path.dirname(os.path.abspath(__file__))
log("script dir : %s" % here)

section("1b. Harmonium files found here")
found = sorted(glob.glob(os.path.join(here, "harmonium*.py"))) + \
        sorted(glob.glob(os.path.join(here, "Harmonium*.py")))
if not found:
    check("a harmonium .py file sits next to this diagnostic", False,
          "put this diagnostic in the same folder as harmonium.py")
for path in found:
    base = os.path.basename(path)
    log("  found: %s" % base)
    if " " in base or "(" in base:
        check("filename '%s' has no spaces/brackets" % base, False,
              "rename it to harmonium.py and run: python harmonium.py")

# -------------------------------------------------------------- 2. tkinter
section("2. tkinter (the GUI library)")
tk_ok = False
try:
    import tkinter as tk
    check("import tkinter", True, "Tk %s" % tk.TkVersion)
    if platform.system() != "Windows":
        log("DISPLAY    : %s" % os.environ.get("DISPLAY", "(not set)"))
    try:
        root = tk.Tk()
        root.withdraw()
        root.update()
        root.destroy()
        check("open a Tk window", True)
        tk_ok = True
    except Exception as e:
        hint = "no display: run from a real desktop; on WSL/SSH install " \
               "an X server (or use WSLg); export DISPLAY=:0"
        check("open a Tk window", False, "%s: %s (%s)" %
              (type(e).__name__, e, hint))
except Exception as e:
    check("import tkinter", False, "%s: %s" % (type(e).__name__, e))
    log("  fix -> Windows      : reinstall Python from python.org and")
    log("         tick 'tcl/tk and IDLE' in the installer")
    log("  fix -> Ubuntu/Debian: sudo apt install python3-tk")
    log("  fix -> Fedora       : sudo dnf install python3-tkinter")

# ---------------------------------------------------------------- 3. numpy
section("3. numpy")
np_major = None
try:
    import numpy as np
    np_major = int(np.__version__.split(".")[0])
    check("import numpy", True, "version %s" % np.__version__)
except Exception as e:
    check("import numpy", False, "%s: %s" % (type(e).__name__, e))
    log("  fix -> pip install numpy")

# --------------------------------------------------------------- 4. pygame
section("4. pygame (the audio engine)")
pg_ver = None
try:
    import pygame
    pg_ver = pygame.version.ver
    check("import pygame", True, "version %s" % pg_ver)
except Exception as e:
    check("import pygame", False, "%s: %s" % (type(e).__name__, e))
    log("  fix -> pip install pygame")

if pg_ver and np_major is not None:
    if pygame.version.vernum < (2, 6) and np_major >= 2:
        check("pygame/numpy combination", False,
              "pygame %s is incompatible with numpy %s" % (pg_ver, np.__version__))
        log("  fix -> pip install --upgrade pygame    (needs 2.6 or newer)")
    else:
        check("pygame/numpy combination", True)

    # -------------------------------------------------------- 5. audio
    section("5. audio device")
    try:
        import pygame.sndarray
        try:
            pygame.mixer.init(frequency=44100, size=-16, channels=1, buffer=512)
            check("open the audio device", True, str(pygame.mixer.get_init()))
            try:
                import numpy as np
                t = np.linspace(0, 0.1, 4410, endpoint=False)
                buf = (np.sin(2 * np.pi * 440.0 * t) * 10000).astype(np.int16)
                pygame.sndarray.make_sound(buf)
                check("build a note buffer", True)
            except Exception as e:
                check("build a note buffer", False,
                      "%s: %s" % (type(e).__name__, e))
            pygame.mixer.quit()
        except Exception as e:
            check("open the audio device", False, "%s: %s" % (type(e).__name__, e))
            log("  fix -> select a real output device in system sound settings;")
            log("         replug headphones / reconnect Bluetooth speakers;")
            log("         close other apps that may hold the audio device;")
            log("         RDP or WSL sessions often have no audio redirection.")
    except Exception as e:
        check("import pygame.sndarray", False, "%s: %s" % (type(e).__name__, e))

# -------------------------------------------------------------- 6. summary
section("SUMMARY")
fails = [n for n, ok in CHECKS if not ok]
if fails:
    log("Problems found:")
    for f in fails:
        log("  - " + f)
    log("Fix the items marked FAIL above (each has a 'fix ->' line),")
    log("then run the harmonium again.")
else:
    log("All %d checks passed." % len(CHECKS))
    log("The harmonium app should start on this machine.")
    log("If it still does not, run:  python harmonium.py")
    log("and send back the file harmonium_error.log it creates.")

report_path = os.path.join(here, "harmonium_report.txt")
try:
    with open(report_path, "w") as f:
        f.write("\n".join(LINES) + "\n")
    log("")
    log("Report saved to: " + report_path)
except Exception as e:
    log("Could not write report file: %s" % e)

# A modal messagebox would block until clicked, which can hang unattended
# runs; the console output and report file above are the real deliverable.

pause()
