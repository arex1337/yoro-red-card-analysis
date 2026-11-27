"""The ball in flight: gravity and air drag between events (bounces and touches).

One camera sees only a direction to the ball, not its distance. Two things supply the missing dimension. At a
bounce the ball is on the grass, so its position there is known exactly. Between two events the ball follows a
ballistic arc whose height is set by the time it takes: an arc that lasts T seconds between two bounces rises
g T^2 / 8. Comparing that with the filmed arc tests the film's time base (a clip that was not in real time would
need a different gravity).
"""
from __future__ import annotations

import math

import numpy as np

G = 9.81            # m/s^2
MASS = 0.43         # kg (Law 2: 410 to 450 g)
RADIUS = 0.11       # m (Law 2: circumference 68 to 70 cm)
AIR_DENSITY = 1.25  # kg/m^3, about 8 degrees C at sea level
AREA = math.pi * RADIUS ** 2


def drag_factor(cd: float) -> float:
    """k in a = -k |v| v."""
    return 0.5 * AIR_DENSITY * cd * AREA / MASS


def _accel(v, k, g):
    speed = math.sqrt(v[0] * v[0] + v[1] * v[1] + v[2] * v[2])
    return (-k * speed * v[0], -k * speed * v[1], -g - k * speed * v[2])


def _step(p, v, dt, k, g):
    """One Runge-Kutta step."""
    a1 = _accel(v, k, g)
    v2 = (v[0] + 0.5 * dt * a1[0], v[1] + 0.5 * dt * a1[1], v[2] + 0.5 * dt * a1[2])
    a2 = _accel(v2, k, g)
    v3 = (v[0] + 0.5 * dt * a2[0], v[1] + 0.5 * dt * a2[1], v[2] + 0.5 * dt * a2[2])
    a3 = _accel(v3, k, g)
    v4 = (v[0] + dt * a3[0], v[1] + dt * a3[1], v[2] + dt * a3[2])
    a4 = _accel(v4, k, g)
    p = (p[0] + dt * (v[0] + 2 * v2[0] + 2 * v3[0] + v4[0]) / 6.0,
         p[1] + dt * (v[1] + 2 * v2[1] + 2 * v3[1] + v4[1]) / 6.0,
         p[2] + dt * (v[2] + 2 * v2[2] + 2 * v3[2] + v4[2]) / 6.0)
    v = (v[0] + dt * (a1[0] + 2 * a2[0] + 2 * a3[0] + a4[0]) / 6.0,
         v[1] + dt * (a1[1] + 2 * a2[1] + 2 * a3[1] + a4[1]) / 6.0,
         v[2] + dt * (a1[2] + 2 * a2[2] + 2 * a3[2] + a4[2]) / 6.0)
    return p, v


def advance(p, v, duration, k, g=G, max_step=0.02):
    """The state after `duration` seconds of free flight (duration may be negative)."""
    steps = max(1, int(math.ceil(abs(duration) / max_step)))
    dt = duration / steps
    for _ in range(steps):
        p, v = _step(p, v, dt, k, g)
    return p, v


def launch(pa, pb, duration, cd, g=G):
    """The velocity that takes the ball from pa to pb in `duration` seconds of free flight."""
    k = drag_factor(cd)
    pa, pb = tuple(float(c) for c in pa), tuple(float(c) for c in pb)
    v = [(pb[i] - pa[i]) / duration for i in range(3)]
    v[2] += 0.5 * g * duration
    for _ in range(6):  # drag is a small correction, so shooting converges in a few rounds
        end, _ = advance(pa, tuple(v), duration, k, g)
        miss = [pb[i] - end[i] for i in range(3)]
        v = [v[i] + miss[i] / duration for i in range(3)]
        if max(abs(m) for m in miss) < 1e-7:
            break
    return tuple(v)


def arc(times, ta, pa, tb, pb, cd, g=G):
    """Positions at `times` (within ta..tb) on the free-flight arc from pa at ta to pb at tb, and the velocities
    at its two ends."""
    k = drag_factor(cd)
    v0 = launch(pa, pb, tb - ta, cd, g)
    out = np.empty((len(times), 3))
    p, v, now = tuple(float(c) for c in pa), v0, ta
    for index, t in enumerate(times):
        p, v = advance(p, v, t - now, k, g)
        now = t
        out[index] = p
    _, v_end = advance(p, v, tb - now, k, g)
    return out, v0, v_end
