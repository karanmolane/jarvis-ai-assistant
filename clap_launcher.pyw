"""
clap_launcher.pyw — ULTRA VERSION
No window. Runs silently in background. ONE clap = Jarvis opens.
─────────────────────────────────────────────────────────────────
UPGRADES vs previous version:
✅ Stream crash recovery — reopens mic if audio driver dies/USB unplugged
✅ Adaptive threshold — auto-calibrates to room noise level
✅ 5-second cooldown prevents double-trigger (preserved)
✅ Rising-edge detection (preserved)
"""

import pyaudio, struct, math, subprocess, os, time

CHUNK          = 1024
FORMAT         = pyaudio.paInt16
CHANNELS       = 1
RATE           = 44100
BASE_THRESHOLD = 2000       # Minimum threshold floor
COOLDOWN       = 5.0        # Seconds between trigger events
CALIBRATE_SECS = 3          # Seconds to measure ambient noise on startup
MAX_RETRIES    = 20         # Retry attempts to open mic stream

JARVIS_EXE = os.path.join(
    os.path.dirname(os.path.abspath(__file__)), "Jarvis.exe")


def rms(block):
    n = len(block) // 2
    try:
        s = struct.unpack(f"{n}h", block)
        return math.sqrt(sum(x * x for x in s) / n) if n > 0 else 0
    except Exception:
        return 0


def jarvis_running():
    try:
        out = subprocess.check_output(
            'tasklist /FI "IMAGENAME eq Jarvis.exe" /NH',
            shell=True, stderr=subprocess.DEVNULL
        ).decode(errors="ignore")
        return "Jarvis.exe" in out
    except Exception:
        return False


def launch():
    if os.path.exists(JARVIS_EXE) and not jarvis_running():
        subprocess.Popen(
            [JARVIS_EXE],
            creationflags=subprocess.DETACHED_PROCESS
        )


def open_stream(p: pyaudio.PyAudio, retries: int = MAX_RETRIES):
    """Try to open mic stream, retrying on failure."""
    for attempt in range(retries):
        try:
            stream = p.open(format=FORMAT, channels=CHANNELS,
                            rate=RATE, input=True,
                            frames_per_buffer=CHUNK)
            return stream
        except Exception:
            time.sleep(3)
    return None


def calibrate_threshold(stream) -> float:
    """
    Read a few seconds of ambient audio and set threshold as:
    ambient_rms * 4 (clap is roughly 4-10x ambient level).
    Floor: BASE_THRESHOLD.
    """
    samples = []
    deadline = time.time() + CALIBRATE_SECS
    while time.time() < deadline:
        try:
            block = stream.read(CHUNK, exception_on_overflow=False)
            samples.append(rms(block))
        except Exception:
            break
    if samples:
        ambient = sum(samples) / len(samples)
        threshold = max(BASE_THRESHOLD, ambient * 4)
        return threshold
    return BASE_THRESHOLD


def main():
    time.sleep(10)  # Wait for Windows to fully start

    p      = pyaudio.PyAudio()
    stream = open_stream(p)

    if stream is None:
        return  # No mic available at all — exit silently

    # Calibrate to room noise
    threshold = calibrate_threshold(stream)

    last_clap = 0.0
    was_loud  = False

    while True:
        try:
            block = stream.read(CHUNK, exception_on_overflow=False)
            level = rms(block)
            now   = time.time()
            is_loud = level > threshold

            # Rising edge only — first moment sound exceeds threshold
            if is_loud and not was_loud:
                if (now - last_clap) > COOLDOWN:
                    last_clap = now
                    launch()

            was_loud = is_loud

        except OSError:
            # ── STREAM RECOVERY ── mic died (USB unplugged / driver crash)
            try:
                stream.stop_stream()
                stream.close()
            except Exception:
                pass
            stream = None
            time.sleep(5)
            # Try to reopen
            stream = open_stream(p)
            if stream is None:
                # Still can't open — wait longer and retry indefinitely
                time.sleep(15)
                continue
            # Re-calibrate after reconnect
            threshold = calibrate_threshold(stream)
            was_loud  = False

        except Exception:
            time.sleep(0.5)


if __name__ == "__main__":
    main()
