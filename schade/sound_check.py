"""The pitchside clip's sound: is it pitch sound, and does a boot on the ball show in it?

Prints the loudness and spectral flatness of each second of the clip, then draws a spectrogram (300 Hz to 8 kHz) and
the 1 to 6 kHz energy in 2 ms steps for frames 710 to 780 (frame N is N/50 s into the 30 s section), with Schade's
touch (743.5, green) and the 15's moment (747 and 750, yellow) marked.
Usage: python -I sound_check.py <mono.wav> <out.png>
Make the wav from the club's 30 s section ("The footage is not here" in schade/README.md) with:
    ffmpeg -i <section.mkv> -vn -ac 1 -ar 48000 <mono.wav>"""
import sys

import numpy as np
from scipy.io import wavfile
from scipy.signal import spectrogram
import cv2
rate, a = wavfile.read(sys.argv[1]); a = a.astype(np.float64) / 32768.0
out = sys.argv[2]
# whole clip: loudness and spectral flatness per 0.5 s (music is tonal: low flatness; crowd noise: high)
for s in np.arange(0, 30, 1.0):
    seg = a[int(s * rate):int((s + 1) * rate)]
    if len(seg) < 1000: break
    f, p = np.fft.rfftfreq(len(seg), 1 / rate), np.abs(np.fft.rfft(seg * np.hanning(len(seg)))) ** 2
    band = (f > 100) & (f < 8000)
    flat = np.exp(np.mean(np.log(p[band] + 1e-20))) / np.mean(p[band])
    print(f"{s:5.1f}-{s + 1:4.1f} s  rms {20 * np.log10(np.sqrt(np.mean(seg ** 2)) + 1e-12):6.1f} dB  flatness {flat:.3f}")
# spectrogram 14.2 to 15.6 s (frames 710 to 780), 1 to 8 kHz, with frame marks
t0, t1 = 14.2, 15.6
seg = a[int(t0 * rate):int(t1 * rate)]
f, tt, S = spectrogram(seg, rate, nperseg=256, noverlap=224)
keep = (f >= 300) & (f <= 8000)
img = 10 * np.log10(S[keep] + 1e-14)
img = np.clip((img - np.percentile(img, 5)) / (np.percentile(img, 99.5) - np.percentile(img, 5)), 0, 1)
img = (255 * img[::-1]).astype(np.uint8)
img = cv2.resize(img, (1400, 400), interpolation=cv2.INTER_NEAREST)
img = cv2.applyColorMap(img, cv2.COLORMAP_INFERNO)
for fr in range(710, 781, 5):
    x = int((fr / 50 - t0) / (t1 - t0) * 1400)
    cv2.line(img, (x, 0), (x, 12 if fr % 10 else 24), (255, 255, 255), 1)
    if fr % 10 == 0:
        cv2.putText(img, str(fr), (x + 2, 36), cv2.FONT_HERSHEY_SIMPLEX, 0.4, (255, 255, 255), 1)
for fr, col in ((743.5, (0, 255, 0)), (747, (0, 255, 255)), (750, (0, 255, 255))):
    x = int((fr / 50 - t0) / (t1 - t0) * 1400)
    cv2.line(img, (x, 40), (x, 400), col, 1)
# envelope of 1 to 6 kHz energy in 2 ms steps, drawn under the spectrogram
env_f, env_t, E = spectrogram(seg, rate, nperseg=96, noverlap=0)
band = (env_f >= 1000) & (env_f <= 6000)
e = 10 * np.log10(E[band].sum(axis=0) + 1e-14)
plot = np.zeros((160, 1400, 3), np.uint8)
xs = (env_t / (t1 - t0) * 1400).astype(int)
ys = (150 - (e - e.min()) / (e.max() - e.min() + 1e-9) * 140).astype(int)
for i in range(1, len(xs)):
    cv2.line(plot, (xs[i - 1], ys[i - 1]), (xs[i], ys[i]), (200, 200, 200), 1)
for fr, col in ((743.5, (0, 255, 0)), (747, (0, 255, 255)), (750, (0, 255, 255))):
    x = int((fr / 50 - t0) / (t1 - t0) * 1400)
    cv2.line(plot, (x, 0), (x, 160), col, 1)
cv2.imwrite(out, np.vstack([img, plot]))
print(out)
