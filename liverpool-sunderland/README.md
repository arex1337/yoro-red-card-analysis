# Did the ball go out before Liverpool's opener against Sunderland?

[Liverpool v Sunderland](https://www.skysports.com/football/liverpool-vs-sunderland/report/559570), Anfield,
2 December 2026, 9th minute, 0-0. Dominik Szoboszlai (Liverpool's 8) chases the ball down the near touchline and
brings it back, and the attack ends with Florian Wirtz chipping in the opener. The video assistant referee checked
whether the ball had gone out, and the goal stood: [ESPN's VAR review](https://www.espn.com/soccer/story/_/id/49703019/premier-league-var-review-red-card-penalty-handball-goal-line-technology)
reports that no angle gave conclusive evidence that the whole ball went out. Sunderland's head coach said that,
watching the angle, it was out of play
([Sky Sports](https://www.skysports.com/football/news/13619727/sunderland-say-pro-ref-chief-howard-webb-acknowledged-mistake-in-build-up-to-florian-wirtzs-opener-for-liverpool)).
Wirtz said that from above it looked "not completely over the line"
([Liverpool FC](https://www.liverpoolfc.com/news/florian-wirtz-on-his-chip-against-sunderland-confidence-level-and-liverpool-joy)).
Keith Hackett, a former referees' chief, said the VAR was right, with "no conclusive camera angle"
([Football Insider, via Yahoo](https://sports.yahoo.com/articles/ex-refs-chief-wants-premier-113000739.html)). Since
the match, Sunderland have said the head of the referees' body, Pro Ref, acknowledged a mistake in the build-up (the
same Sky Sports article).

This folder holds the workings behind [the third video](https://www.youtube.com/watch?v=TGzw5U4jt-g): how far
past the touchline the ball went, measured frame by frame on two cameras, the broadcast's main camera high in the
stand and the low camera whose replay the broadcast held on screen during the check; a second measurement of the
same frames, written separately with its own code; what follows in Law; and the code. It builds on the first
incident's code in [`analysis/`](../analysis), [`scripts/`](../scripts) and [`video/`](../video), which it uses
without editing. It holds no footage.

**Frames and places.** "Main 379" is frame 379 of Liverpool FC's highlights upload, counted from its first frame
(379 / 50 s into it, 0:07.58). The low camera's pictures are numbered by the upload frame in which the broadcast shows
them. Places are in metres on the first incident's axes, with Anfield's pitch as
[`analysis/pitch.py`](../analysis/pitch.py) has it (101 by 68 m): X along the pitch from the left-hand goal line, so
Sunderland's goal line here is at X = 101; Y across it, negative towards the main camera, so the near touchline's
outer edge is at Y = -34; Z up. **Past** is how far the ball's centre was beyond the near touchline's outer edge,
measured on the ground; positive is outside the pitch.

## The finding

- **The whole ball was out, by about 4 cm on the main camera and 5 cm on the low one.** At main 379 the ball's centre
  was 15.26 cm past the touchline's outer edge. The separate measurement gives 15.46 cm (15.41 on a camera fit without
  lens distortion), give or take 0.9. The largest ball the Laws allow has a radius of 11.14 cm, so the whole ball was
  over the whole line by 4.1 to 4.3 cm, more than four times the error. The low camera's held picture gives 16.07 cm
  (16.25 in the video, which put the point under the ball's centre a little too low; see "Corrected after the
  video"), and 16.33 on the separate measurement, which already allowed for that: out by about 5 cm. The ball's own
  size there allows at most 16.4.
- **For about a twentieth of a second.** Main 379 and 380 are clearly out (15.3 and 13.3 cm); 378 sits on the
  threshold (11.2 cm, and 11.45 on the separate measurement).
- **Liverpool touched it last.** The 8 pushed the ball on at main 334 (0:06.68), and it rolled to the line and back
  with no other player touching it.
- **Why it looked on the line.** The main camera, 14.8 m up and 31 m behind the near touchline, looks down at the ball
  at about 19°, and its sight line crosses the touchline at about 45°. The ball's centre, 11 cm up, sits in the
  picture where a spot on the grass 23 cm further in would be. So at main 379 the centre, 15.3 cm out, still appears
  on the paint, about 8 cm inside its outer edge. The low camera's picture also shows the ball overlapping the paint.
  From straight above, the opposite mistake is possible, as ESPN's review explains: the ball's curve overhangs the
  line, so a ball touching the grass outside the line can still be in.

## What follows in Law

The ball is out of play when the whole of it has passed over the touchline
([Law 9.1](https://www.theifab.com/laws/latest/the-ball-in-and-out-of-play/)), and the lines belong to the areas they
bound ([Law 1.2](https://www.theifab.com/laws/latest/the-field-of-play/)). Seen from above, the whole ball is out
once its centre is more than one radius past the line's outer edge. A ball is 68 to 70 cm round
([Law 2.1](https://www.theifab.com/laws/latest/the-ball/)); with 70 cm, a radius of 11.14 cm, the verdict holds for
any legal ball.

- **The restart.** A throw-in goes to the opponents of the player who last touched the ball
  ([Law 15](https://www.theifab.com/laws/latest/the-throw-in/)): here Sunderland, from where the ball left the pitch.
  Out of play is a fact, not a whistle: playing the ball back in did not restart play
  ([Law 8](https://www.theifab.com/laws/latest/the-start-and-restart-of-play/) and Law 9.1). So the goal should not
  have stood.
- **The video assistant.** A ball out of play before a goal is among the goal situations the
  [VAR protocol](https://www.theifab.com/laws/latest/video-assistant-referee-var-protocol/) covers. In the Premier
  League, factual decisions, ball out of play among them, are not held to the clear-and-obvious test
  ([Premier League, VAR](https://www.premierleague.com/en/var)). So the margin's size was no barrier; seeing it was.
  The VAR checked the goal, and there was no on-field review. "Conclusive" is ESPN's word, not the protocol's.
- **Final.** The referee's decision is final ([Law 5.2](https://www.theifab.com/laws/latest/the-referee/)). "Should
  not have stood" is our reading of the Laws against the measurements; nothing here suggests the result can change.
- **No machine for the touchline.** Goal-line technology is for the goal line only
  ([Law 1.11](https://www.theifab.com/laws/latest/the-field-of-play/)). ESPN reports that a chip in the ball and
  Hawk-Eye on the boundary lines have been discussed, and none approved.

**An independent reading.** A separate Claude agent checked these points against the Laws of 2026/27, the VAR
protocol and the Premier League's pages, and found them correct; its corrections to the wording are applied above. By
6 December 2026 we had found no ruling on this goal from the Premier League's Key Match Incidents panel.

## How sure

Measured, and how closely:

- **The main camera** fits the pitch's lines to about a pixel in every frame from 300 to 460 (median 1.11 px, worst
  1.30 px); at main 379, 369 of 372 points at 1.08 px, the near touchline at 0.92 px. At the ball, one pixel down the
  picture puts its centre 2.9 cm further past the line.
- **The error at main 379**, one standard deviation, from the separate measurement (its runs are in
  `data/check/` and `data/check/variants/`):

  | Source | Effect | Evidence |
  |---|---|---|
  | Frame to frame | ±0.5 cm | the scatter of the series from frame to frame |
  | The outline's size, 0.92 to 0.97 of the predicted | ±0.5 cm | 14.82 and 16.10 cm (`main_outline_0.92.json`, `main_outline_0.97.json`) |
  | Where an edge is placed, 0.4 or 0.6 of the way from ball to grass | ±0.3 cm | 15.04 and 15.86 cm (`main_level_0.4.json`, `main_level_0.6.json`) |
  | The line's edge: fitted band, half maximum, centre less 6 cm | ±0.3 cm | 15.46, 15.37 and 15.69 cm (all in `main_final.json`) |
  | The camera: with and without lens distortion; refitted with the near touchline left out | ±0.3 cm | 15.46 and 15.41 cm (`main_final.json`, `main_final_k0.json`); 15.31 and 15.81 cm |
  | **Together** | **±0.9 cm** | |

  The margin, 4.1 to 4.3 cm, is more than four times that. The two refits with the near touchline left out were made
  with a fitting script of the separate measurement's that is not included here.
- **The low camera's held picture:** 16.07 cm here and 16.33 cm on the separate measurement (16.31 and 16.38 on the
  picture's two fields). The least certain step is the point on the grass under the ball's centre: placed for the
  camera's angle, about 10° down, it reads 16.07 cm; one radius down, as in the video, 16.25; a pixel higher than
  that, 15.76; and where the ball's contact shadow is darkest, higher again, about 15.2 cm (the separate
  measurement's reading). Its other tests, in `data/check/variants/`: the line's edges allowed to curve, 15.93; rows
  576 to 640 only, 16.11; edges placed at 0.4 or 0.6, 16.48 and 15.93; the picture turned 1° either way (a goalpost in
  it leans 0.47°), 16.15 and 16.52. Whatever the angle between the picture's row and the line, the ball's own size
  allows at most 16.58 cm. So 15.2 to 16.6 cm: out by 4.1 to 5.4.
- **When the ball was furthest out.** Straight lines through the run-in (main 370 to 378) and the run-out (382 to 392)
  cross at main 379.03, 15.3 cm (standard error 0.6). If the turn took one or two frames, the peak was 0.9 or 1.8 cm
  lower than the crossing; frame 379 itself reads 15.26.

Assumed:

- **The ball rested on the tips of the grass,** its centre 11 cm above the paint. This is the one assumption that
  could reverse the verdict, so it was tested. A ball sitting lower reads as further out than it was: each centimetre
  takes 2.1 cm off the main camera's figure (`main_lower_5mm.json`: 14.39 cm with the centre 5 mm lower) and 1.2 cm
  off the low camera's (0.044 line widths for each pixel the point moves down, 2.26 pixels to the centimetre). To have
  stayed in, the ball must have sat 2.0 cm down on the main camera's figures and 4.3 cm down on the low camera's. As
  the two cameras shift by different amounts, together they measure the depth: 15.4 - 2.1 s = 16.3 - 1.2 s gives
  s = -1.0 ± 1.3 cm, the ball on the grass tips, if both pictures show the same moment.
- **The line is 12 cm wide** for the low camera's ruler, the most Law 1 allows. On the main camera it measures 12.3 cm
  at main 379, good only to about 0.6 cm, as it is about 4 pixels wide there. A 10 cm line would put the ball's centre
  13.5 cm past the edge: still out.
- **The two cameras' moments.** When the low camera's held picture was taken, against the main camera's frames, is not
  known. That cannot bring the ball back in: whatever its moment, the ball's furthest point was at least that far out.

### Corrected along the way

The first measurement, before the separate one, put the ball's centre 16.5 cm out on the main camera and 17.1 to
18.4 cm on the low one: about 6 cm clear. The separate measurement, made before its author read the first, found two
faults, both of which made the ball read too far out. Both are fixed in this folder's code, and the fixed code
reproduces the separate figures:

- **The main camera's outline was held about 5% too large,** worth 1.2 cm. The traced edge sits inside the ball's
  true rim, and a circle held too large on the upper arc pushes the centre down the picture, which reads as further
  out. The spare ball lying still by the boards settled the size (see "The outline's size"). The first measurement's
  check that a free fit agreed "within about 1 percent" came from motion blur, which widens a moving ball.
- **The low camera's ruler was about 9% short,** worth about 1.9 cm. The line's edges were set half-way between the
  stripe's brightest pixel and grass sampled from 9 pixels out, where a soft fringe lifts the grass. Both edges moved
  inward, so the line measured narrow and the count of line widths came out high. The ball's own size gave it away:
  along the same row it allowed at most 16.8 cm, against the 17.75 read. `var_ratio.py` now fits a blurred band
  across the stripe (`--line-method box`) and prints that bound.

With `--outline-scale 1`, its default, `ball_line.py` still gives the first measurement's figures for the main
camera.

### Corrected after the video

A viewer's comment on the video pointed out that a camera looking down sees the point under the ball's centre inside
the ball's outline, not at its lowest edge: for a camera looking down at angle a, cos a radii below the centre. The
main camera's figures already allow for it, as they put the centre on the fitted camera's ray 11 cm up and drop it
straight down on the pitch; "Why it looked on the line" is the same effect, larger. The low camera's figure did not:
`var_ratio.py` put the point one radius down (`--cos 1`, its default), and the video's picture of that camera, from
4:06 to 4:40, draws the row there.

No camera model is fitted to the low camera, but the held picture shows how far down it looks. For a camera with no
roll looking down at angle a, a ground stripe w wide that crosses the picture's rows at angle t appears d wide across
itself, where (d / (w s))² = (sin² a + tan² t) / (1 + tan² t), and s is the picture's scale near the ball, which the
ball, a sphere, gives: 24.57 px for 11 cm. The touchline is 18.04 px across itself and 27.35 px along the ball's row,
so it crosses the rows at 41.3°, and with w = 12 cm the camera looks down about 10°. Over a line of 12 to 12.25 cm and
a ball of 10.9 to 11.14 cm, a lies between 0° and 13°; a traced outline that sits inside the true rim, as on the main
camera, would make it smaller still.

At 10° the point is 0.985 radii down, 0.37 px higher than drawn: 16.07 cm (16.13 at 0.99), against the video's 16.25,
and at most 16.38 by the ball's size. At 13°, the steepest those ranges allow, it is 0.3 cm less than the video's. The
separate measurement had already put its point 0.99 radii down (16.33 cm; 16.45 at one radius, 16.27 at 0.985). So
the low camera reads about 16.1 cm, the ball out by about 5 cm, inside the 15.2 to 16.6 cm under "How sure"; the main
camera's 15.26 cm is unchanged.

```
python -I liverpool-sunderland/var_ratio.py work/liverpool-sunderland/frames/inset_all out/var_freeze_1700_cos0985 --frames 1700:1700 --seed 1700,265,511 --line 317.5,540,1,0.744 --signal luma --line-method box --cos 0.985
python -I liverpool-sunderland/check/var_measure.py out/var_inset_mean.npz out/held_AB_0985.json --field AB --elev-cos 0.985
```

## What is here

| Path | What it holds |
|---|---|
| `data/landmarks_380.json` | Nine landmarks read by eye in main 380, where the camera's fit starts |
| `data/cams/` | The main camera: the key frame's fit (`f380_k0_cam.json`); every frame from 150 to 860 without lens distortion (`track_main.json`); the joint fit of nine frames sharing position and lens distortion (`joint_pos_k1.json`, the shared values in `joint_pos_k1.shared.json`); and every frame from 300 to 460 with them (`track_k1.json`) |
| `data/fits/` | The ball against the line, frame by frame: main 356 to 396 (`bm_luma_c0953.json`) and 320 to 400 (`path_320_400.json`); the low camera's held picture (`var_freeze_1700_luma_box.json`) and its two step pictures (`var_steps_luma_box.json`) |
| `data/check/` | The separate measurement's outputs: the rough places of the ball and the spare ball, the spare ball's outline and size, the main camera's series on both camera fits (`main_final.json`, `main_final_k0.json`), the held picture (`held_AB.json`, and each field in `held_A.json` and `held_B.json`), and in `variants/` the runs behind "How sure" |
| `data/cams.json`, `ball.json`, `low_camera.json`, `check.json`, `spare.json`, `players.json` | The drawing data, written from the files above by `drawing_data.py`; `players.json` was read by eye and feeds no figure |
| `ground.py`, `run.py` | Anfield's markings turned to the right-hand end, put over the first incident's `analysis/`; `run.py` runs any of the first incident's scripts with them |
| `extract.py`, `inset_frames.py` | Frames from the upload, by number; the pictures inside the check's graphic |
| `fit_key.py` | The key frame's camera, from the landmarks, locked onto the lines |
| `ballfit.py`, `ball_line.py`, `peak.py` | The ball's outline, ray by ray; the ball against the line, frame by frame; the furthest point |
| `spare_ball.py` | The outline's size, calibrated on the spare ball |
| `var_ratio.py` | The low camera, with the line's own width as the ruler |
| `check/` | The separate measurement's code: `decode_yuv.py` decodes frames straight from the footage; `measure_lib.py` and `measure_main.py` measure the main camera; `rough_ball.py`, `ball_shape.py` and `halfwidth.py` find and size the balls; `held_check.py`, `held_mean.py` and `var_measure.py` measure the held picture |
| `drawing_data.py` | The drawing data, from the measurement's files |
| `drawing.py`, `stills.py`, `cards.py`, `part0.py` to `part7.py`, `vertical.py`, `cut.py`, `record.py`, `thumbnail.py`, `__init__.py` | The video (see "Drawing the video") |

Each script's docstring gives its usage.

## Running it

Python 3.10 or later and the repository's `requirements.txt`; run everything from the repository root. Two steps run
from this repository alone:

```
python -I liverpool-sunderland/peak.py --approach 370:378 --departure 382:392 --needed 11.14 c0953=liverpool-sunderland/data/fits/bm_luma_c0953.json
python -I liverpool-sunderland/drawing_data.py --out out/lvs_data
```

The first prints the ball's furthest point and the frames around it; the second writes the drawing data again, the
same as the published files. Every other step reads the frames or the footage, which are not here (see "The footage
is not here"). The command that made each file in `data/` is given under its section below. On our frames each of
them writes a file identical to the published one (checked on 6 December 2026 with Python 3.10.6, numpy 2.2.6, scipy
1.15.3, OpenCV 5.0.0 and FFmpeg 9.0.2).

## The method

### The main camera

The broadcast's main camera, high in the stand on the near side, followed from main 150 to 860 (0:03.0 to 0:17.2).

- The key frame, main 380, fitted from nine landmarks read by eye and then locked onto the pitch's lines, without lens
  distortion: 362 of 373 points at 1.08 px, the camera at (52.29, -64.91, 14.74).
- Followed through the shot with the first incident's `scripts/track_camera.py` (pan, tilt, roll and focal length in
  each frame, the position held): 711 frames, median 1.23 px, worst 1.62 px.
- A joint fit of nine frames from 160 to 860, sharing position and lens distortion: the camera at
  (52.23, -65.03, 14.82), k1 0.301; 1.20 px over 2,841 points. That is 14.8 m up, 31.0 m behind the near touchline
  and 1.7 m from halfway, towards Sunderland's goal.
- Followed again from 300 to 460 with that position and distortion: median 1.11 px, worst 1.30 px. At main 379 the
  near touchline, the line that matters, fits at 0.92 px, against 1.54 px without lens distortion. Every figure here
  uses this camera unless it says otherwise.

```
python -I liverpool-sunderland/fit_key.py work/liverpool-sunderland/frames/main/f_000380.png liverpool-sunderland/data/landmarks_380.json out/f380_k0 --k1 0
python -I liverpool-sunderland/run.py scripts/track_camera.py work/liverpool-sunderland/frames/main liverpool-sunderland/data/cams/f380_k0_cam.json 380 150 860 out/track_main.json
python -I liverpool-sunderland/run.py scripts/joint_fit.py work/liverpool-sunderland/frames/main liverpool-sunderland/data/cams/track_main.json out/joint_pos_k1.json --frames 160,250,300,380,450,550,650,780,860 --shared Cx,Cy,Cz,k1
python -I liverpool-sunderland/run.py scripts/track_camera.py work/liverpool-sunderland/frames/main liverpool-sunderland/data/cams/joint_pos_k1.json 380 300 460 out/track_k1.json
```

### The ball (main camera)

`ball_line.py`, frame by frame:

- **The outline,** traced ray by ray on the picture's brightness (BT.709 weights on the frame's colours), each ray
  with its own half-way level between the ball and what lies just outside it (`ballfit.py`). The lower part of the
  ball sits in its own shadow, so the rays pointing down the picture, 30° to 150°, are left out. The outline is held
  at 0.953 of the rim the camera predicts for a ball 11 cm in radius at that place (see "The outline's size"), and
  only its centre is fitted. At main 379: 8.31 px against the predicted 8.72, 52 of 61 rays kept, 0.35 px off the
  circle.
- **The line.** The near touchline's stripe, read across its width every 0.2 m along it, from 0.45 to 4 m either side
  of the ball. Its two edges are where the brightness crosses half-way between the grass and the stripe's peak; the
  outer edge is put on the grass with the frame's camera and fitted with a straight line. At main 379: 22 profiles,
  the line 12.3 cm wide.
- **The answer.** The ball's centre is put on the pitch 11 cm above the grass, and measured past the line's outer
  edge. At main 379 the centre was at (82.96, -34.175) and the outer edge at Y = -34.022: 15.26 cm past it.

| Main | 376 | 377 | 378 | **379** | 380 | 381 | 382 |
|---|---|---|---|---|---|---|---|
| Past (cm) | 5.11 | 8.42 | 11.19 | **15.26** | 13.27 | 7.83 | 2.63 |
| The separate measurement | 5.80 | 8.73 | 11.45 | **15.46** | 13.95 | 9.20 | 4.08 |
| The same, without lens distortion | 5.73 | 8.75 | 11.45 | **15.41** | 13.82 | 8.96 | 3.71 |

```
python -I liverpool-sunderland/ball_line.py work/liverpool-sunderland/frames/main liverpool-sunderland/data/cams/track_k1.json out/bm_luma_c0953 --first 356 --last 396 --seed 378,1624,770 --sheet-every 1 --edges rays-model --skip 30,150 --signal luma --outline-scale 0.953 --threshold 0.1114
python -I liverpool-sunderland/ball_line.py work/liverpool-sunderland/frames/main liverpool-sunderland/data/cams/track_k1.json out/path_320_400 --first 320 --last 400 --seed 340,1413.2,772.9 --threshold 0.1114 --outline-scale 0.953 --edges rays-model --signal luma --skip 30,150
```

Each also writes a sheet of enlarged crops (`_sheet.jpg`), not published, as it is made of broadcast pictures.

### The outline's size: the spare ball

A spare ball lies still on a red holder by the boards in main 341 to 356. Traced the way the match ball is, on its
upper part only but with its radius free, its outline comes out at 0.953 of the size the fitted camera predicts for
a ball 11 cm in radius (16 frames, standard deviation 0.004). The traced edge, a half-way crossing on a blurred
picture, sits inside the true rim, so the match ball's outline is held at 0.953 too. The separate measurement's own
outline gives 0.946 on the spare ball (0.941 without lens distortion), and it holds 0.945, tested from 0.92 to 0.97.

```
python -I liverpool-sunderland/spare_ball.py work/liverpool-sunderland/frames/main liverpool-sunderland/data/cams/track_k1.json liverpool-sunderland/data/check/hw_spare_k1.json 341 356 --skip 30,150
```

It starts each frame from the separate measurement's centre of the spare ball (`hw_spare_k1.json`, below), and prints
the ratio.

### The low camera

The broadcast showed the check in a graphic with the replay of a low camera inset into it, held still from about 0:30
to 0:46 (frames 1513 to 2290); then the replay steps on. The low camera looks along the touchline. No camera model is
fitted to it:

- Along one row of the picture, a camera with no roll sees the ground evenly scaled, and a straight path on the ground
  cuts the line's two edges in the ratio of their distances. So along the row through the point under the ball's
  centre, how far that point is past the outer edge can be counted in line widths.
- **The ball:** a circle fitted ray by ray to its outline, without its shadowed bottom (`ballfit.py`); the point under
  its centre `--cos` radii straight down: one in the video and in `data/low_camera.json`, 0.985 for this camera's
  angle (see "Corrected after the video").
- **The line:** profiles across the stripe every 3 px along it, each fitted with a sharp-edged band blurred by a
  Gaussian, and a straight line through each edge.
- **A second ruler:** the ball's own size along the same row bounds the distance past the edge, whatever the angle
  between the row and the line.

On the held picture (frame 1700, in the inset's own pixels): the ball's radius 24.57 px, from 37 of 43 rays; the line
27.35 px wide along the ball's row (18.04 px across it, from 37 profiles); the point under the centre 1.354 line
widths past the outer edge, so **16.25 cm** with a 12 cm line; 15.76 cm if the point is a pixel higher; at most
16.58 cm by the ball's size. With the point 0.985 radii down, 16.07 cm, and at most 16.38. The two step pictures
read about 11.6 cm (frames 2291 to 2310) and 10.3 cm (2311 to 2337), the ball nearer the line.

```
python -I liverpool-sunderland/var_ratio.py work/liverpool-sunderland/frames/inset_all out/var_freeze_1700_luma_box --frames 1700:1700 --seed 1700,265,511 --line 317.5,540,1,0.744 --signal luma --line-method box
python -I liverpool-sunderland/var_ratio.py work/liverpool-sunderland/frames/inset_all out/var_steps_luma_box --frames 2291:2337 --seed 2300,266,505 --line 317.5,540,1,0.744 --signal luma --line-method box
```

The step pictures' figures are the medians over those frames, in `data/low_camera.json`.

### The separate measurement

Written with its own code (`check/`) on 3 December 2026 by a Claude agent that had not seen the first measurement's
notes, sheets or fits, then compared with it. It works on the brightness plane decoded straight from the footage
(`decode_yuv.py`), not on the frames saved as pictures; colour, stored at half resolution, only seeds positions.

- **Main camera** (`measure_main.py`, main 360 to 396): the line measured in every frame, a blurred stripe fitted down
  each column of the picture within 110 px of the ball, with robust lines through its edges; the ball's edges on rays
  where the outside is flat grass, away from the line and the shadow, on the upper arc; the outline an ellipse whose
  long axis follows the ball's motion in the picture, as motion blur widens it that way, its short half-axis held at
  0.945 of the camera's predicted outline; the centre put on the pitch 11 cm up.
- **The spare ball** (`ball_shape.py`, `halfwidth.py`): the outline's size, as above.
- **The held picture** (`held_check.py`, `held_mean.py`, `var_measure.py`): its even and odd frames are the two fields
  of one frozen frame, not two moments. Frames 1700 to 1798 are averaged by field (50 and 49 frames). The line, a
  blurred stripe fitted along rows below the ball, is 27.96 px wide along the ball's row; the ball's radius is 25.07
  px; the point under its centre is 38.05 px past the outer edge: 1.361 line widths, 16.33 cm.

```
python -I liverpool-sunderland/check/decode_yuv.py footage/VKA8pnZ0Mic/VKA8pnZ0Mic.mp4 340 420 out/yuv_340_420_full.npz
python -I liverpool-sunderland/check/decode_yuv.py footage/VKA8pnZ0Mic/VKA8pnZ0Mic.mp4 1700 1798 out/var_inset_1700_1798.npz 60 220 1264 904
python -I liverpool-sunderland/check/rough_ball.py work/liverpool-sunderland/frames/main 340 420 1350 600 1850 860 out/rough_ball.json
python -I liverpool-sunderland/check/rough_ball.py work/liverpool-sunderland/frames/main 340 420 820 940 1250 1075 out/rough_spare.json
python -I liverpool-sunderland/check/ball_shape.py out/yuv_340_420_full.npz out/shape_spare.json 340 420 0 0 10.0 --track liverpool-sunderland/data/check/rough_spare.json --exclude 200,340
python -I liverpool-sunderland/check/halfwidth.py . out/yuv_340_420_full.npz liverpool-sunderland/data/cams/track_k1.json liverpool-sunderland/data/check/shape_spare.json 341 419 0.11 out/hw_spare_k1.json
python -I liverpool-sunderland/check/halfwidth.py . out/yuv_340_420_full.npz liverpool-sunderland/data/cams/track_main.json liverpool-sunderland/data/check/shape_spare.json 341 419 0.11 out/hw_spare_k0.json
python -I liverpool-sunderland/check/measure_main.py . out/yuv_340_420_full.npz liverpool-sunderland/data/cams/track_k1.json liverpool-sunderland/data/check/rough_ball.json 360 396 out/main_final.json --ball-model topfix --outline-scale 0.945
python -I liverpool-sunderland/check/measure_main.py . out/yuv_340_420_full.npz liverpool-sunderland/data/cams/track_main.json liverpool-sunderland/data/check/rough_ball.json 360 396 out/main_final_k0.json --ball-model topfix --outline-scale 0.945
python -I liverpool-sunderland/check/held_mean.py out/var_inset_1700_1798.npz 1700 1798 1700 1701 out/var_inset_mean.npz 3.5
python -I liverpool-sunderland/check/var_measure.py out/var_inset_mean.npz out/held_AB.json --field AB
```

`--field A` and `--field B` give `held_A.json` and `held_B.json`. The runs in `data/check/variants/` are the same
commands with one option changed:

| File | Command |
|---|---|
| `main_outline_0.92.json`, `main_outline_0.97.json` | `measure_main.py` on `track_k1.json`, main 360 to 396, `--ball-model topfix --outline-scale 0.92` (or `0.97`) |
| `main_level_0.4.json`, `main_level_0.6.json` | `measure_main.py` on `track_k1.json`, main 374 to 384, `--ball-model topfix --outline-scale 0.945 --level 0.4` (or `0.6`) |
| `main_lower_5mm.json` | `measure_main.py` on `track_k1.json`, main 374 to 384, `--ball-model topfix --outline-scale 0.945 --ball-height-offset -0.005` |
| `held_curved.json` | `var_measure.py` on the held mean, `--order 2` |
| `held_rows_576_640.json` | `var_measure.py`, `--rows 576 640` |
| `held_level_0.4.json`, `held_level_0.6.json` | `var_measure.py`, `--level 0.4` (or `0.6`) |
| `held_roll_+1.json`, `held_roll_-1.json` | `var_measure.py`, `--roll-deg 1` (or `-1`) |

### Why it looked on the line

The ball at main 379 was 43.6 m from the main camera across the ground, and the camera 14.7 m above its centre: it
looked down at 18.7°, along a line 45° to the touchline. The ray through the ball's centre, 11 cm up, meets the grass
0.33 m further on, 0.23 m of it across the line, into the pitch. So the picture puts the centre over a spot 23 cm
inside the spot beneath it: at main 379, about 8 cm inside the line's outer edge, on the paint, though the spot
beneath it was 15.3 cm outside. Near this spot, any ball on the grass looks 23 cm further in on this camera than it
is.

## Drawing the video

Every picture in the video is drawn by the code here from the files in `data/`, with the first incident's drawing
code in `video/`. Four moments are held as stills, each drawn two ways: over the broadcast's frame, and traced (our
pitch, players, lines and outlines, none of the frame's pixels). Without the frames, or with `--no-footage`, the
traced versions are used. The Short holds no broadcast picture either way.

| File | What it does |
|---|---|
| `drawing_data.py` | The drawing data in `data/`, from the measurement's files |
| `drawing.py` | The first incident's look, set up for Anfield's right-hand end, this match's kits and this clip |
| `stills.py` | The four stills, each over its frame and traced |
| `cards.py` | What the parts share: the ball at the line to true scale from above and from the side, the main camera's pixels enlarged, the low camera's rulers, and cards of words |
| `part0.py` to `part7.py` | The eight parts of the long video |
| `vertical.py` | The upright Short |
| `cut.py` | The film cut to its narration script |
| `record.py` | The recorded voice laid on this film's own clock |
| `thumbnail.py` | The three thumbnails for YouTube's test with the titles beside them, and the Short's |

```
python -I liverpool-sunderland/thumbnail.py out/thumbnails --large
python -I liverpool-sunderland/cut.py SCRIPT.md out/long.mp4 --no-footage --captions --jobs 4
python -I liverpool-sunderland/cut.py SCRIPT.md out/short.mp4 --short --captions --jobs 4
```

`cut.py` takes its timing from the narration script, in the format `video/narration.py` describes; the script is
not in this repository. `--recorded spans.json` times it on a recorded voice instead of a reading pace, and `--jobs`
splits the film between that many processes. The narration was spoken by a synthetic voice from ElevenLabs through
the first incident's `video/speak.py`, laid on this film's clock by `record.py`, and joined to the film with
`video/voice.py join`, as the [repository's README](../README.md) describes.

## The footage is not here

Every step before the files in `data/` reads one official upload by Liverpool FC on YouTube,
[Highlights: Liverpool 2-1 Sunderland | LATE Bradley Barcola Winner!](https://www.youtube.com/watch?v=VKA8pnZ0Mic),
1920 x 1080 at 50 frames a second, which is not in this repository. The scripts expect a copy at
`footage/VKA8pnZ0Mic/VKA8pnZ0Mic.mp4`, which `check/decode_yuv.py` reads directly, and its frames here:

| Folder the scripts expect | Frames | What they show |
|---|---|---|
| `work/liverpool-sunderland/frames/main` | 125 to 880 | The main camera's shot |
| `work/liverpool-sunderland/frames/inset_all` | 1480 to 2620 | The replay inside the check's graphic, cut to its box, (68, 262) to (1256, 896), with `shown.json` |
| `work/liverpool-sunderland/frames/var` | 1700 | The whole frame, for the video's picture of the check, which keeps only the replay and the caption above it |

Frames are numbered from the upload's first frame and named `f_000380.png` and so on. With a copy of the upload:

```
python -I liverpool-sunderland/extract.py footage/VKA8pnZ0Mic/VKA8pnZ0Mic.mp4 work/liverpool-sunderland/frames/main 125 880
python -I liverpool-sunderland/inset_frames.py footage/VKA8pnZ0Mic/VKA8pnZ0Mic.mp4 work/liverpool-sunderland/frames/inset_all 1480 2620 --min-change -1
python -I liverpool-sunderland/extract.py footage/VKA8pnZ0Mic/VKA8pnZ0Mic.mp4 work/liverpool-sunderland/frames/var 1700 1700
```

The measurements were made on the upload's AV1 stream (format 399). Another stream of the same upload will give
slightly different pixels, and so slightly different figures.

## Sources

- IFAB, the Laws of the Game: [Law 1](https://www.theifab.com/laws/latest/the-field-of-play/),
  [Law 2](https://www.theifab.com/laws/latest/the-ball/), [Law 5](https://www.theifab.com/laws/latest/the-referee/),
  [Law 8](https://www.theifab.com/laws/latest/the-start-and-restart-of-play/),
  [Law 9](https://www.theifab.com/laws/latest/the-ball-in-and-out-of-play/),
  [Law 15](https://www.theifab.com/laws/latest/the-throw-in/) and the
  [VAR protocol](https://www.theifab.com/laws/latest/video-assistant-referee-var-protocol/)
- Premier League, [VAR](https://www.premierleague.com/en/var)
- ESPN, [VAR review](https://www.espn.com/soccer/story/_/id/49703019/premier-league-var-review-red-card-penalty-handball-goal-line-technology),
  2 December 2026
- Sky Sports, [match report](https://www.skysports.com/football/liverpool-vs-sunderland/report/559570), 2 December
  2026, and
  [Sunderland and Pro Ref](https://www.skysports.com/football/news/13619727/sunderland-say-pro-ref-chief-howard-webb-acknowledged-mistake-in-build-up-to-florian-wirtzs-opener-for-liverpool),
  3 December 2026
- Liverpool FC, [Florian Wirtz on his chip](https://www.liverpoolfc.com/news/florian-wirtz-on-his-chip-against-sunderland-confidence-level-and-liverpool-joy)
- Keith Hackett in Football Insider, 3 December 2026, [via Yahoo](https://sports.yahoo.com/articles/ex-refs-chief-wants-premier-113000739.html)
- Liverpool FC on YouTube, [the match's highlights](https://www.youtube.com/watch?v=VKA8pnZ0Mic), the footage measured

## How this was made

The measuring code was written with Claude, Anthropic's AI model, working to the repository owner's brief. A second
measurement, written separately with its own code by another Claude agent, checked it and found the two faults
described under "Corrected along the way"; a separate reading checked the Law. A viewer's comment on the video found
a third, smaller one, under "Corrected after the video". The video's narration is read by a synthetic voice from
ElevenLabs. If you find a mistake, open an issue.

## Licence

The same terms as the rest of the repository: the code is under the MIT licence (see [LICENSE](../LICENSE)), and
the data in `liverpool-sunderland/data/` and the text of this file are under
[Creative Commons Attribution 4.0 International](https://creativecommons.org/licenses/by/4.0/) (CC BY 4.0). Neither
licence covers the match footage, which is not in this repository, or the words quoted from the Laws of the Game
and from the reports listed under Sources.
