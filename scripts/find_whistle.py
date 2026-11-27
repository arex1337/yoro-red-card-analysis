"""Look for the referee's whistle in a clip's sound.

Usage:
    python -I scripts/find_whistle.py <audio.wav> --zero <seconds in the wav at which the reference clock reads 0>
                                      [--band 2500,4600] [--plot out.png]

A referee's whistle is a loud, narrow tone between about 2.5 and 4.5 kHz, far narrower than crowd noise or a
commentator's voice. For every 20 ms of sound this prints how much of the sound's energy sits in the strongest
100 Hz of that band, compared with the band's average: crowd noise scores about 3 to 6, a whistle 20 or more.
"""
import argparse
import sys
import wave

import numpy as np


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("wav")
    parser.add_argument("--zero", type=float, required=True)
    parser.add_argument("--band", default="2500,4600")
    parser.add_argument("--threshold", type=float, default=12.0)
    args = parser.parse_args()

    with wave.open(args.wav, "rb") as handle:
        rate, channels, count = handle.getframerate(), handle.getnchannels(), handle.getnframes()
        samples = np.frombuffer(handle.readframes(count), dtype=np.int16).astype(np.float64)
    if channels > 1:
        samples = samples.reshape(-1, channels).mean(axis=1)
    low, high = (float(v) for v in args.band.split(","))
    size, hop = int(rate * 0.04), int(rate * 0.01)
    window = np.hanning(size)
    freqs = np.fft.rfftfreq(size, 1.0 / rate)
    inside = (freqs >= low) & (freqs <= high)
    bins = max(1, int(round(100.0 / (freqs[1] - freqs[0]))))
    rows = []
    for start in range(0, len(samples) - size, hop):
        power = np.abs(np.fft.rfft(samples[start:start + size] * window)) ** 2
        band = power[inside]
        smooth = np.convolve(band, np.ones(bins) / bins, mode="same")
        peak = int(smooth.argmax())
        rows.append((start / rate + 0.02 - args.zero, float(smooth[peak] / (np.median(band) + 1e-9)),
                     float(freqs[inside][peak]), float(10 * np.log10(band.sum() + 1e-9))))
    rows = np.array(rows)
    loud = rows[:, 1] > args.threshold
    print(f"{len(rows)} slices of 40 ms every 10 ms; rate {rate} Hz; median tone score {np.median(rows[:, 1]):.1f}")
    print("stretches where one narrow tone dominates the band (reference seconds, peak score, pitch in Hz, band level dB):")
    start = None
    for index, on in enumerate(np.append(loud, False)):
        if on and start is None:
            start = index
        elif not on and start is not None:
            part = rows[start:index]
            if index - start >= 4:  # at least 40 ms
                best = part[part[:, 1].argmax()]
                print(f"  {part[0, 0]:7.2f} to {part[-1, 0]:7.2f} s  ({(index - start) * 10:4d} ms)  score {best[1]:6.1f}  "
                      f"{np.median(part[:, 2]):6.0f} Hz  {part[:, 3].max():5.1f} dB")
            start = None
    return 0


if __name__ == "__main__":
    sys.exit(main())
