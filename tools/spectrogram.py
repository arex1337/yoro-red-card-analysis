"""Draw the sound of one or more clips as pictures stacked on a shared clock, to find a whistle by eye.

Usage:
    python -I tools/spectrogram.py <out.png> <first_s> <last_s> <label>=<audio.wav>@<zero_s> [more clips ...]

<zero_s> is the time in that wav at which the reference clock reads 0. Each clip is drawn from 1 to 6 kHz; brighter
is louder. A referee's whistle is a bright, thin, nearly level line some tenths of a second long; a voice is a
stack of wavering lines; crowd noise is a haze.
"""
import sys
import wave

import cv2
import numpy as np


def load(path):
    with wave.open(path, "rb") as handle:
        rate, channels, count = handle.getframerate(), handle.getnchannels(), handle.getnframes()
        samples = np.frombuffer(handle.readframes(count), dtype=np.int16).astype(np.float64)
    if channels > 1:
        samples = samples.reshape(-1, channels).mean(axis=1)
    return rate, samples


def main() -> int:
    out, first, last = sys.argv[1], float(sys.argv[2]), float(sys.argv[3])
    panels = []
    px_per_s, low, high = 150, 1000.0, 6000.0
    for item in sys.argv[4:]:
        label, rest = item.split("=", 1)
        path, zero = rest.rsplit("@", 1)
        rate, samples = load(path)
        size, hop = int(rate * 0.032), int(round(rate / px_per_s))
        window = np.hanning(size)
        freqs = np.fft.rfftfreq(size, 1.0 / rate)
        keep = (freqs >= low) & (freqs <= high)
        columns = []
        for t in np.arange(first, last, 1.0 / px_per_s):
            centre = int(round((t + float(zero)) * rate))
            piece = samples[max(centre - size // 2, 0):max(centre - size // 2, 0) + size]
            if len(piece) < size:
                piece = np.pad(piece, (0, size - len(piece)))
            columns.append(10 * np.log10(np.abs(np.fft.rfft(piece * window))[keep] ** 2 + 1e-6))
        image = np.array(columns).T[::-1]  # low frequencies at the bottom
        floor, top = np.percentile(image, 40), np.percentile(image, 99.8)
        grey = np.clip((image - floor) / (top - floor), 0, 1)
        grey = cv2.resize((grey * 255).astype(np.uint8), (grey.shape[1], 330), interpolation=cv2.INTER_AREA)
        panel = cv2.applyColorMap(grey, cv2.COLORMAP_INFERNO)
        for khz in range(2, 6):
            y = int(round(330 * (1 - (khz * 1000 - low) / (high - low))))
            cv2.line(panel, (0, y), (panel.shape[1] - 1, y), (120, 120, 120), 1)
            cv2.putText(panel, f"{khz} kHz", (4, y - 3), cv2.FONT_HERSHEY_SIMPLEX, 0.4, (255, 255, 255), 1, cv2.LINE_AA)
        for second in np.arange(np.ceil(first * 2) / 2, last, 0.5):
            x = int(round((second - first) * px_per_s))
            cv2.line(panel, (x, 0), (x, 329), (90, 90, 90) if second % 1 else (200, 200, 200), 1)
            if second % 1 == 0:
                cv2.putText(panel, f"{second:.0f} s", (x + 3, 325), cv2.FONT_HERSHEY_SIMPLEX, 0.45, (255, 255, 255), 1, cv2.LINE_AA)
        cv2.putText(panel, label, (60, 16), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 255, 255), 1, cv2.LINE_AA)
        panels.append(panel)
    cv2.imwrite(out, np.vstack(panels))
    print(out, panels[0].shape[1], "x", sum(p.shape[0] for p in panels))
    return 0


if __name__ == "__main__":
    sys.exit(main())
