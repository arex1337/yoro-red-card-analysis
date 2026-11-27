# Method

How the figures in [README.md](README.md) were measured, what was assumed, and how far each can be trusted.
Every file named here is in this repository; the broadcast frames are not (see the README for where they come
from).

## Conventions

- **Pitch coordinates**, in metres. X is the distance from the goal line Liverpool attack (the left goal on
  screen), 0 at the back edge of that goal line. Y runs across the pitch, 0 at the middle of that goal, positive
  away from the main camera. Z is up.
- **Time.** Reference frame rN is frame N of the live shot (the first upload, 50 frames a second), and
  t = N / 50 s. Frames 0 to 474 are one unbroken real-time shot from the main camera.
- **The pitch.** Anfield is taken as 101 x 68 m; the camera fit prefers a length of 101 m to 100 or 102. The
  calibration rests on the markings whose sizes Law 1 fixes: the penalty area, the goal area, the penalty mark
  and arc. Law 1 measures each figure to the outside of its lines, so a painted line's centre sits half a line
  width inside the figure. The line width is taken as 12 cm, the Law's maximum (`analysis/pitch.py`).
- **Who is who.** Liverpool in red (Isak 9), Manchester United in white (Yoro 15), Lammens in yellow. The ball
  is yellow too, which matters at the end.

## The main camera

The model is a camera on a fixed mount: one position, with pan, tilt, roll, focal length and one radial
distortion term, and the principal point at the picture's centre (`analysis/camera.py`).

1. A key frame is fitted from a few landmarks read off the picture by eye (`scripts/fit_keyframe.py`; the
   landmarks are in `data/keyframes/`).
2. `analysis/lines.py` then locks the pitch model onto the painted lines: along each model line it reads the
   picture across the line and finds the centre of the white stripe to a fraction of a pixel, moves the camera
   to bring the model onto those centres, and repeats with a tighter window.
3. A single frame cannot tell a long lens far away from a shorter lens nearby. Several frames at different pans
   and zooms, forced to share one position, can (`scripts/joint_fit.py`). The shared values are in
   `data/cams/joint_C_101.shared.json`: position about (48.80, -64.94, 15.05) m, roll -0.64°, distortion 1.02.
   That is 15 m up, 31 m behind the touchline and almost level with the halfway line.
4. `scripts/track_camera.py` follows the camera through the shot from there. `data/cams/pass2.json` has pan,
   tilt and focal length for frames 0 to 474, fitted to the markings with a typical error of 0.75 to 1.3 pixels.
   Frames 188 to 200 are the weakest.

What a pixel is worth near the incident: about 1.8 cm across the picture, but about 10 cm along the camera's
line of sight on the grass. Anything in the air is ambiguous along that line: 10 cm of height looks like 50 cm
of distance. That is the reason for the second camera.

## The ball from the main camera

`scripts/track_ball.py` finds the ball's centre in every frame from 150 to 346 (`data/tracks/ball_raw.json`):
candidate blobs are where "yellowness" (the smaller of red and green, minus blue) is high and the blob is
ball-sized.

One camera gives only a direction to the ball. Two things supply the missing dimension (`analysis/ball.py`,
`scripts/fit_ball.py`). At a bounce the ball is on the grass, so its place is known. Between two events it flies
under gravity and air drag along the one arc that joins them in the time available; an arc that lasts T seconds
between two bounces rises g T² / 8, which also tests that the clip runs in real time. The one-camera path is
`data/tracks/ball_3d.json` (0.6 pixels typical error).

## The second camera and its clock

The high replay angle is on the same side as the main camera, level with the 18-yard line and higher: about
(15.9, -77.2, 24.0) m (`data/cams/l3_joint_a.shared.json`; per frame in `data/cams/l3_pass2.json`, typical error
1.1 to 1.35 pixels). Its distance is poorly fixed, since a single frame fits nearly as well with the camera 12 m
nearer and 4 m lower, but that changes heights above the grass by only 4%.

A replay has no clock of its own. `scripts/two_camera.py` places its frames on the live shot's clock:

- The two bounces before Isak's touch are seen by both cameras, at replay frames 4928.54 and 4956.74 and live
  frames 180.0 and 236.5. So while the replay runs at true speed, live frame = 2 x replay frame - 9677.0.
- From replay frame 4971 the replay is slowed. Its source still has 50 pictures a second, so each replay frame
  moves on by one or two fiftieths. Which, is found from the two lines of sight themselves: at the right moment
  the two cameras' lines to the ball cross; a fiftieth early or late they miss by 10 to 30 cm, because the ball
  has moved. The sequence with the smallest total miss is found exactly (dynamic programming). It uses only the
  two pixel tracks, not the rebuilt path.

The result is `data/tracks/ball_two_camera.json`. After Isak's touch the two lines of sight pass within 0 to
3 cm of each other, and their crossing point agrees with the one-camera path to 1 to 5 cm in every direction
from the first landing on. Before the touch, further from the penalty area's markings, they pass within 4 to
17 cm, and the two cameras place the same bounce 25 to 40 cm apart on the grass.

## The ball's path

One path fitted to what both cameras saw (`data/tracks/ball_final.json`; 0.53 pixels typical error in the main
camera, 0.95 in the second):

| Event | Frame | Time | Place (X, Y) | Speed over the grass, in and out |
|---|---|---|---|---|
| Isak's touch, 0.50 m up | r265.80 | 5.316 s | (20.84, 7.47) | 6.1 and 14.4 m/s |
| bounce | r277.44 | 5.549 s | (18.56, 5.13) | 13.7 and 12.1 |
| bounce | r295.92 | 5.918 s | (15.54, 2.03) | 11.3 and 9.9 |
| bounce | r313.67 | 6.273 s | (13.14, -0.40) | 9.4 and 8.2 |
| bounce | r328.33 | 6.567 s | (11.49, -2.09) | 7.9 and 6.9 |
| bounce | r343.50 | 6.870 s | (10.02, -3.50) | 6.6 and 6.5 |

The hops are 10 to 20 cm high, too low to see by eye at broadcast size. Across five ways of running the fit the
touch stays within X 20.79 to 20.86, Y 7.42 to 7.51, height 0.49 to 0.53 m, time r265.79 to r265.94, and the
speed out within 14.35 to 14.63 m/s.

Before the touch the ball bounces at r180 (3.60 s) and r236.5 (4.73 s). Nobody touches it between those bounces
and Isak's touch: in the second camera its track is smooth through both hops, and at the r236.5 bounce both
cameras put it on the grass about 2.5 m from Isak's planted foot. So there is one touch by Isak, at 5.316 s. It
turns a ball arriving at 6.1 m/s (22 km/h) into one leaving at 14.4 m/s (52 km/h) in nearly the same direction.

## The players

`analysis/figure.py` separates a player from the grass (the grass has two mown tones; anything else differs from
both in colour or brightness) and finds his kit patch and outline. `scripts/track_player.py` follows him by the
colour of his kit in each camera (`data/tracks/*_raw.json`). `scripts/find_steps.py` finds planted feet: low
points of the outline that stay put on the pitch while the camera pans (`data/tracks/*_steps.json`).

`scripts/two_camera_player.py` then crosses the two cameras' lines of sight to the centre of his kit patch,
which gives the place and height of his trunk with no assumption about how tall he is or how he leans
(`data/tracks/isak_two_camera.json`, `yoro_two_camera.json`, `lammens_two_camera.json`). The two lines mostly
pass within 15 cm of each other. Planted feet agree between the cameras to 2 to 20 cm.

Single positions scatter by 5 to 20 cm, far too much to difference frame by frame: 20 cm in a fiftieth of a
second is 10 m/s. So `scripts/player_speed.py` fits a straight line to the positions inside a window of time;
its slope is the velocity and the scatter about it gives the error.

### Isak's speed

Each figure is from the 0.3 s before the moment given.

| Time | Speed | | Time | Speed |
|---|---|---|---|---|
| 4.3 s | 9.05 m/s | | 5.0 s | **9.48 m/s (34.1 km/h)** |
| 4.5 s | 8.52 | | 5.1 s | 9.18 |
| 4.6 s | 7.97 | | 5.2 s | 8.72 |
| 4.7 s | 8.56 | | 5.3 s | 8.49 |
| 4.8 s | 8.81 | | 5.4 s | 8.39 |
| 4.9 s | 8.91 | | 5.5 s | **8.58 ± 0.10 m/s (30.9 km/h)** |

He slows by about a metre a second as he takes his touch (5.316 s) and is holding about 8.5 m/s when the contact
comes 0.18 s later. He has not stopped running, and he has not yet sped up again. That he did 9.5 m/s half a
second earlier is the reason the model lets him get back above 9.2.

### The contact

The distance between the two trunks is 2.38 m at Isak's touch, 1.41 m at 5.50 s, 1.0 m at 5.54 to 5.56 s and
0.72 m at 5.66 s. So there is no contact at the touch, and an outstretched arm can first reach at about 5.50 to
5.56 s. By eye in the main camera the bodies overlap from r274 to r276, there is clear body contact from r278,
and Yoro's arm is across Isak's back from r281 to r285. The what-if starts at 5.50 s, the last moment before the
arm can reach.

### Lammens

Until about 5.9 s he moves back towards his line and across his goal at 3 to 4.5 m/s. From about 5.9 s, which is
0.6 s after Isak's touch and 0.4 s after the contact, he comes out at the ball at up to 5.9 m/s (21 km/h), with
his trunk dropping from 6.86 s. The film cannot say whether he would have come the same way with Isak still on
his feet.

## The goalkeeper's first touch

The ball and Lammens' kit are both yellow. The ordinary tracker loses the ball at r347, when the two merge in
the picture, and that frame was first taken for the touch. It is not: the ball is brighter than the kit, and
with a stricter threshold the two stay apart. `scripts/time_gather.py` follows it that way, fits the free flight
after the last bounce to both cameras, and compares every later frame with where free flight would have put the
ball (`data/tracks/gather.json`).

- Main camera, seen minus free flight, in pixels across the picture: r344 to r349 within 0.6; r350 +0.6; r351
  +1.9; r352 +8.1, where the ball has stopped. One pixel is 1.6 cm there and free flight covers 8 pixels a frame.
- The second camera's replay frames 5022 to 5025 fall on live frames 345, 346, 348 and 350. They are part of the
  fit, so they do not time the touch; what the second camera adds is that the ball has stopped by its next frame.
- **First touch: between r349.7 and r350.8, 6.994 to 7.016 s**, by his gloves. At 7.005 s the ball is at
  (9.40, -4.12), 0.19 m up, moving at 6.4 m/s.

## The whistle

`scripts/find_whistle.py` and `tools/spectrogram.py` look for a loud, narrow tone between 2.5 and 4.5 kHz on the
clips' sound. Manchester United's clip has a clean three-tone whistle from 7.65 to 8.47 s on the reference
clock; in Liverpool's the commentator covers it. So the whistle is heard about 0.6 s after Lammens has the ball
and about 2.3 s after Isak's touch. Nothing Lammens did before he had the ball was a reaction to it. No
correction is made for the time the sound takes to reach a microphone, about 0.1 s over 35 m, or for the
broadcast's own sound delay.

## The others at the contact (5.50 s)

Feet read by eye from the frame and turned into pitch positions with `tools/pixel_to_pitch.py`.

| Who | Place (X, Y) | Note |
|---|---|---|
| Isak | (20.2, 6.7) | 21.3 m from the middle of the goal, 3.7 m outside the penalty area |
| Yoro | (21.3, 5.9) | 1.4 m from Isak, on the camera's side of him |
| United defender, far side | (22.7, 18.0) | 11 m to Isak's far side, 26 m from where the ball met the goalkeeper |
| United No. 2 | (30.6, -6.9) | 10 m behind Isak |
| Liverpool team-mate | (36.2, -7.8) | 16 m behind Isak |
| Referee | (33.9, 7.7) | 14 m behind Isak, looking towards the goal |
| Lammens | (7.0, 2.6) | still moving back and across |

The play runs across the face of the goal. Measured against the straight line to the middle of the goal, Isak's
heading at the contact is 41° off and the ball's line 29° off. Carried on, the ball's line reaches the goal line
about 10 m outside the post nearer the camera.

## The race model

`scripts/race_model.py`, 200,000 runs, seed 20261122. Output in `data/results/race.json`.

**Measured.** Isak at 5.50 s at (20.24, 6.73), running at 8.58 ± 0.10 m/s on a heading of (-0.49, -0.87), from
his nine positions between 5.20 and 5.50 s. The goalkeeper's first touch at 6.994 to 7.016 s with the ball at
(9.40, -4.12). That spot is 15.34 m from Isak and 1.505 s away. At 5.50 s the ball is already 1.65 m ahead of
him, at (19.03, 5.61).

**Assumed, because it never happened.** From 5.50 s he runs on. He turns onto the line to the ball with a
sideways acceleration of 3 to 6 m/s², which costs about 6 cm. He speeds up towards a top speed of 9.2 to 9.8 m/s
(33.1 to 35.3 km/h) the way a sprinter does, the closer to top speed the slower the gain:
dv/dt = (top speed - v) / time constant, with a time constant of 0.8 to 1.4 s. He can play the ball when his
body's centre is within reach of the ball's centre, measured along the grass: 1.00 to 1.25 m for a foot
stretched out in stride, 1.35 to 1.60 m for a full-length slide. At his own touch at 5.316 s that distance was
0.67 m. The goalkeeper does exactly what he did. The form of the speed-up is the usual one for sprinting; its
ranges are our choice and are not taken from a study.

**Drawn at random in each run.** Measurement errors from their measured spread: his speed ±0.18 m/s (the fit's
0.10 and 0.15 for the choice of window), his place ±0.15 m along his run (an allowance for where his body's
centre is; the fit's own error is 0.02 m), the ball's place ±0.05 m, the moment of the goalkeeper's touch
within its window. Assumptions evenly from their ranges.

| Case | From Isak's body centre to the ball at the goalkeeper's touch |
|---|---|
| he keeps the 8.58 m/s he had | 2.50 m |
| the middle of the ranges (towards 9.5 m/s; 9.27 m/s by then) | 1.87 m |
| the best of the ranges (8.76 m/s at the start, towards 9.8; 9.64 m/s by then) | 1.37 m |
| the league's record top speed, 10.38 m/s, from the first step | 0.02 m |
| all runs | 1.87 m; 68% of runs 1.62 to 2.12; 95% 1.38 to 2.35 |

| Reach | Short by | Isak first | The goalkeeper's margin |
|---|---|---|---|
| in stride, 1.00 to 1.25 m | 0.74 m (95% 0.23 to 1.25) | 0.15% of runs | 0.24 s (95% 0.08 to 0.40) |
| full-length slide, 1.35 to 1.60 m | 0.39 m (95% -0.11 to 0.90) | 6.3% of runs | 0.14 s (95% -0.03 to 0.30) |

The margin is how much later the goalkeeper could have touched the ball and still been first. For it the ball
is carried on past his touch as if nobody had touched it, bouncing as it had been, and Isak chases it. Had
Lammens been 0.10 s later, Isak is first in 4% of runs in stride and 35% with a slide; 0.20 s later, 32% and
78%; 0.30 s later, 77% and 98%.

To have his body at the ball he had to average 10.19 m/s (36.7 km/h) for a second and a half; to reach it in
stride 9.44 m/s (34.0 km/h); with a slide 9.21 m/s (33.2 km/h). All from a start of 8.58 m/s (30.9 km/h).

What moves the answer most, between the low and high tenths of each input: his starting speed, and his place
and the ball's (0.49 m each), his top speed (0.37 m), the time constant (0.20 m). The moment of the
goalkeeper's touch moves it 0.05 m. Starting the what-if at 5.40 s instead gives 1.92 m; at 5.60 s, after the
arm is on him and where his measured speed is not to be trusted, 1.66 m. The README has the table of single
changes.

## What checking changed

The whole race was recomputed independently from the tracks with separate code. Its findings, each confirmed
before it was adopted:

1. **The starting speed.** The first run fitted a window centred on 5.50 s, so four of its nine positions came
   from after the contact, where the two bodies overlap in the picture, the two cameras' lines of sight miss
   each other by twice as much and his measured position jumps 0.48 m in 0.04 s. That gave 8.82 m/s. Windows
   that end at 5.50 s give 8.48 to 8.61 m/s. This moved the distance left from 1.60 to about 1.85 m.
2. **The goalkeeper's touch.** The first window (r350.4 to r350.9) fits only a ball stopped in an instant, and
   it is not: it loses a sixth of a frame's travel by r351 and a whole frame's by r352. The window was widened
   and moved earlier: +0.03 m.
3. **A fault in the single worked cases.** Their distance was read at the nearest fiftieth, 0.007 s late, which
   flattered Isak by 6 to 7 cm. The random runs were not affected.
4. **The goalkeeper's margin.** The first run's "0.05 s" was the time Isak needed to reach a ball that had
   stopped at the goalkeeper's touch. The ball was still doing 6.4 m/s away from him.
5. **The odds.** The shares of runs depend on the error sizes chosen, so they are quoted as rough odds.

The same check confirmed the ball's places and speeds, the distances and times, the cost of the turn, and that
no run is counted twice.

Two earlier mistakes were caught by the measurements themselves. A first map of the replays, made by eye, put
Isak's last touch at r228 to r230, where the ball's picture passes over his shin and boot; its track shows free
fall there, and the kick is at r265.8, where the ball's speed across the picture reverses in one frame. And the
goalkeeper's touch was first read as r347, the frame where the ball and his kit merge.

## The Law 12 reading

A red card for denying an obvious goal-scoring opportunity rests on four considerations in
[Law 12](https://www.theifab.com/laws/latest/fouls-and-misconduct/): the distance between the offence and the
goal, the general direction of the play, the likelihood of keeping or gaining control of the ball, and the
location and number of defenders and attackers (the attackers were added for 2026/27; see the
[law changes](https://www.theifab.com/law-changes/latest/)). The lesser offence is a caution for stopping a
promising attack.

No official text defines "control" or says how to judge a ball that is running to the goalkeeper.
[UEFA's guidance](https://www.uefa.com/running-competitions/refereeing/clear-line/red-cards/dogso/) for video
referees says to recommend cancelling a red card when the attacker did not have, and was unlikely to gain,
control of the ball, and to stay out when any of the criteria is in doubt.

On appeal, the [FA's regulations](https://www.thefa.com/-/media/files/thefaportal/governance-docs/rules-of-the-association/2026-27/section-9---disciplinary-regulations.ashx)
ask the club to show an obvious error. The commission does not referee the incident again.

The commission's written reasons were published on 26 November 2026. We read three reports of them, not the
document itself: [ESPN](https://www.espn.com/soccer/story/_/id/50604016/leny-yoro-manchester-united-red-card),
[Sky Sports](https://www.skysports.com/football/news/13616792/leny-yoro-red-card-written-reasons-why-manchester-united-defenders-red-card-at-liverpool-was-overturned-published-by-the-fa)
and [The Independent](https://www.aol.co.uk/articles/liverpool-v-man-utd-referee-130737000.html). They agree on
this much: the three members were unanimous; they found that Isak's touch was so heavy that he had lost control
of the ball, and that the advancing goalkeeper would have gathered or smothered it; and Manchester United had
submitted an analysis that put Isak "at best" 1.8 m short of the ball, which the commission wrote it had no way
of testing and treated with caution.

That 1.8 m is not ours and is used nowhere in the measurements or the model. The video shows it beside our
figure (`THEIRS` in `video/part6.py`). How it was measured is not public: "at best" reads as United's best case,
while our 1.9 m is the middle of the model's runs (its best case, the low end of the 95% range, is about 1.4 m),
and the two may not even measure the same distance. Our figure was computed on 25 November, before the reasons
were published, and has not been changed since.

Our reading is in the README's table: three considerations for a red card, the fourth against. The strongest
case for the red card is that the referee judges at full speed, that the Law says likelihood and not certainty,
that the foul itself removed the race, and that a sliding first touch was not impossible. This is a reading by
people who are not match officials.

## Files

| File | What it is | Made by |
|---|---|---|
| `data/keyframes/*_landmarks.json` | Landmarks read by eye in one frame of each camera | by hand |
| `data/cams/joint_C_101.json`, `l3_joint_a.json` | The joint fits that fix each camera's position | `scripts/joint_fit.py` |
| `data/cams/pass2.json`, `l3_pass2.json` | The camera of every frame | `scripts/track_camera.py` |
| `data/tracks/ball_raw.json`, `l3_ball_raw.json` | The ball's centre in each picture | `scripts/track_ball.py` |
| `data/tracks/ball_3d.json` | The ball's path from the main camera alone | `scripts/fit_ball.py` |
| `data/tracks/ball_two_camera.json` | The second camera's clock, and the two lines of sight crossed | `scripts/two_camera.py` |
| `data/tracks/ball_final.json` | The ball's path from both cameras | `scripts/fit_ball.py --second` |
| `data/tracks/gather.json` | The goalkeeper's first touch | `scripts/time_gather.py` |
| `data/tracks/*_raw.json` | Each player in each picture | `scripts/track_player.py` |
| `data/tracks/*_steps.json` | Planted feet | `scripts/find_steps.py` |
| `data/tracks/*_two_camera.json` | Each player's trunk on the pitch | `scripts/two_camera_player.py` |
| `data/results/race.json` | The race model's output | `scripts/race_model.py` |
| `data/results/race_first_run.json` | The first run, kept for the record | the same, before the check |
| `data/scene.json` | Everything on one clock for drawing | `video/build_scene.py` |
