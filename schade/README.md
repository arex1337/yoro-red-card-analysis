# Should Yoro have been sent off again?

Manchester United v Brentford, Old Trafford, 28 November 2026, 61st minute, Brentford 2-0 up. Kevin Schade
(Brentford's 7) runs at goal, and Leny Yoro (United's 15), already booked, chases him into the penalty area,
where Schade goes down. The referee gives a corner. On Sky Sports'
[Ref Watch](https://www.skysports.com/football/live-blog/13576553/ref-watch-and-premier-league-weekend-reaction-live-dermot-gallagher-assesses-the-big-refereeing-decisions)
the verdict was a penalty and a second yellow card for Yoro. Keith Hackett, a former referees' chief, said a
penalty but no card, in [Football Insider](https://sports.yahoo.com/articles/where-var-ex-refs-chief-165912218.html),
which also reports Yoro's earlier booking.

This folder holds the workings behind [the second video](https://www.youtube.com/watch?v=-EgwqxHSzXU): where the
ball, the two players and the goalkeeper were, measured frame by frame from two cameras, the broadcast's and
Brentford's own, low behind the goal line; what follows in Law; and the code. It builds on the first incident's
code in [`analysis/`](../analysis), [`scripts/`](../scripts) and [`video/`](../video), which it uses without
editing. It holds no footage.

**Frames and places.** "Main 26190" is frame 26190 of the broadcast highlights (26190 / 50 s into the upload);
"pitchside 743" is frame 743 of the 30 s section of the club's film. On a common clock, main = pitchside + 25441,
give or take 2. Places are in metres: X from the goal line Brentford attacked, Y across the pitch from the goal's
centre, positive towards the main camera (so the near post is at Y = +3.66), Z up.

## The finding

- **The last touch was Schade's.** His boot came down on the ball's goal side and turned it about 30° away from
  the goal (pitchside 743.5; main 26183 to 26186). Before the touch the ball was heading for the goal line about
  1.8 m outside the near post; after it, it crossed 6.4 m outside. A corner was the one restart it could not be: a
  goal kick with no foul, a penalty with one.
- **Yoro did not touch the ball, as far as two cameras can show.** On the main camera, grass lies between the ball
  and every boot and leg from main 26188, as the ball left Schade's boot: 7 cm, then 12, 19, 28, 38 and 49 cm, a
  frame apart. Yoro's dark socks were never nearer to it than about 0.3 m in the picture. The moment his boot came
  alongside the ball in the pitchside picture, which flattens depth, falls on those frames.
- **The hold, the leg and the fall.** Yoro's right hand was on Schade's left arm and side for about a third of a
  second (main 26168 to 26185), while Schade ran at about 8.2 m/s (30 km/h), no slower than at his last touch
  before it. Yoro's right leg came in between Schade's legs from behind at pitchside 742 to 743. Schade's right
  foot, swinging forward for its next step, came down over and beside Yoro's right lower leg at pitchside 756 to
  758 (main 26197 to 26199), and his fall began just after that on both cameras, not before: 0 to 4 frames later
  on the pitchside camera, which sees both. Whether the foot touched the shin, no picture here can prove: a shin
  is about 7 pixels wide on the main camera.
- **Not an obvious goal-scoring opportunity at the leg contact.** At main 26190 the ball was 6.5 m from the goal
  line, 13.1 m from the goal's centre and 10.1 m from the near post, running 51° off the line to the goal's
  centre, towards the byline. Schade was running 27° off that line. The goalkeeper stood set on his near post,
  between the ball and the goal; the next defenders were 15 m back, and no other Brentford player was within about
  23 m of the goal line. Schade could have played the ball again before the line (it was 0.4 m from his boot and
  1.1 s from the line), but the goal angle fell from 17° to 14° to 8° within 0.7 s. From every place he could have
  played it next, the hardest shot along the ground passed about 1.1 m from the set goalkeeper, never more than
  1.4 m, and no part of the goal was more than 1.5 m from him.

## What follows in Law

The ball is out when it has wholly crossed the goal line
([Law 9](https://www.theifab.com/laws/latest/the-ball-in-and-out-of-play/)): here at main 26245 to 26247, after all
the contact. A goal kick follows when an attacker touched it last
([Law 16](https://www.theifab.com/laws/latest/the-goal-kick/)), a corner when a defender did
([Law 17](https://www.theifab.com/laws/latest/the-corner-kick/)). A foul by a defender inside his own penalty area
while the ball is in play gives a penalty kick ([Law 12](https://www.theifab.com/laws/latest/fouls-and-misconduct/)).
Both contacts were inside the area: the hold at about (9.9, 13.3), the leg contact at about (7, 11).

Whether there was a foul, and of what kind, is the referee's judgement, not a measurement. What each judgement
gives, under Law 12.1 and 12.4 and two of the Law's FAQs (a careless tackle in the area that stops a promising
attack is a penalty and no card; a shirt pull that stops one is a penalty and a caution, as it is not a challenge
for the ball):

| If the referee judges | Restart | Yoro |
|---|---|---|
| No foul | goal kick | no card |
| A careless challenge for the ball that stopped a promising attack, or not even that | penalty | no card |
| A reckless challenge | penalty | second yellow: sent off |
| Denying an obvious goal-scoring opportunity, with a challenge for the ball | penalty | second yellow: sent off |
| A hold that stopped a promising attack | penalty | second yellow: sent off |
| A hold that denied an obvious goal-scoring opportunity | penalty | sent off |

The figures narrow it down.

**Denying an obvious goal-scoring opportunity.** Law 12.4's four considerations, at the leg contact:

| Consideration | Measured | Weighs |
|---|---|---|
| Distance between the offence and the goal | 13.1 m from the goal's centre, 10.1 m from the near post | for |
| General direction of the play | the ball 51° off the line to the goal's centre, on its way to cross the goal line 6.4 m outside the near post; Schade running 27° off that line | against |
| Likelihood of keeping or gaining control of the ball | he could have played it again before the line, at a goal angle of 17°, 14° after 0.3 s, 8° after 0.7 s | for a touch, against a clear shot |
| Location and number of defenders and attackers | the goalkeeper set on his near post, 8.5 m from the ball and between it and the goal; the next defenders 15 m back; no other Brentford player within about 23 m | against |

So it was a goal-scoring opportunity, but not an obvious one: Schade's own touch had turned the play away from the
goal, with the goalkeeper set. At the hold the figures are closer (the ball 15.7 m from the goal's centre, heading
16° off the line to it on a line about 1.8 m outside the near post, still at Schade's feet, the same set goalkeeper
10.7 m away), but direction and the goalkeeper still weigh against.

**The hold.** One hand, for about a third of a second, both players' arms out, and Schade no slower through it.
UEFA weighs a hold by its effect
([holding and pushing](https://www.uefa.com/running-competitions/refereeing/clear-line/penalties/holding-pushing/)),
and the Premier League's
[football principles for 2026/27](https://www.premierleague.com/en/news/4674118/premier-league-sets-football-principles-for-202627-season)
look for "clear holding actions" with a clear effect. We cannot find the effect.

**Our reading:** probably a penalty, probably no second yellow, and never a corner.

**What the video assistant could do**, under the
[VAR protocol](https://www.theifab.com/laws/latest/video-assistant-referee-var-protocol/) and the Premier League's
[Laws for 2026/27](https://www.premierleague.com/en/news/4688755/whats-new-in-202627-laws-of-the-game):

- It could review the penalty: the protocol's penalty category covers an offence that was not penalised. After a
  review the referee can change the disciplinary action too, so the second yellow could have come with it, if he
  judged the foul one of the cautionable kinds above. The protocol has no example of this exact case; that part is
  our reading.
- It could not review the corner. Reviewing a clearly wrong corner is an option a competition may adopt, and the
  Premier League has not adopted it.
- It could not review a missed second yellow on its own: it can act on a second yellow wrongly shown, not on one
  that was never shown.
- Once the corner was taken, it could do nothing: after a restart the protocol allows a review only for mistaken
  identity and a few sending-off offences, such as violent conduct.

**An independent reading.** A separate Claude agent, given the measured facts and the Laws, read the incident on
its own, and its sources were checked at their pages. It agrees on the restart, and that the leg contact did not
deny an obvious goal-scoring opportunity. It sees the earlier hold as the stronger case for one, on which it
expects referees to split, but doubts that the hold was a foul at all, and would not penalise it. It would have
recommended a review for the penalty.

## How sure

Measured, and how closely:

- **The two clocks** agree to within 2 frames (0.04 s). At the early end of that range, the first one or two frames
  of Yoro's moment (pitchside 747 and 748) fall on main 26186 and 26187, when his boot was hidden behind Schade's
  legs; the ball's path shows no change there, to within about 0.7 m/s sideways.
- **The ball's curl once it was clear.** It turned slightly back towards the goal's centre, by 4 to 8° (0.6 to
  1 m/s sideways), on both cameras, with grass all round it on the main camera. That fits the spin from Schade's
  sole; the spin itself is too fast to read.
- **The main camera** fits the pitch's lines to about a pixel in every frame of the live shot (median 1.00 px,
  worst 1.43 px). A pixel at the ball is about 1.5 cm. Feet placed on the grass are good to about 0.2 m near the
  goal and 0.5 m at 20 to 30 m.
- **The pitch's length** is taken as 105 m, the size the Premier League's
  [stadium page](https://www.premierleague.com/clubs/12/Man-Utd/stadium) gives (seen in a search summary). Fits at
  103 to 107 m match the lines as well and move the camera by under 0.5 m.
- **Which of Schade's boots** turned the ball is read from which side of his shorts it comes from, with him facing
  the pitchside camera: apparently his left.

Assumed:

- **The goalkeeper's reach:** 0.75 m for a keeper with no time to move who barely reaches out, 1.0 m with his arms
  out from a set stance, 1.5 m with a step or a short dive. No study was found that gives how far a goalkeeper
  reaches in a given time. The nearest, [Sensors 23(9) 4483 (2023)](https://www.mdpi.com/1424-8220/23/9/4483),
  times whole saves in a two-on-one drill, which is neither a reaction time nor a reach. A hard shot from here
  reaches him in 0.22 to 0.32 s, so his standing reach is the one that counts. With his place moved 0.2 m either
  way, the hardest shot in the first 0.7 s passes him at 0.89 to 1.36 m, and nothing is open beyond 1.5 m.

Not measurable from these pictures, and not pretended to be:

- whether Schade's foot touched Yoro's shin, and where on the leg;
- whether the hand on his arm was a foul, which is the referee's judgement, and whether it made Schade step on the
  ball.

## What is here

| Path | What it holds |
|---|---|
| `data/landmarks_026200.json` | The pitch's landmarks read by eye in main 26200, where the camera's fit starts |
| `data/cams/` | The main camera: the key frame's fit, the joint fits of 12 frames at pitch lengths of 103 to 107 m, and the camera of every frame of the live shot (`pass2.json`). The pitchside camera's background homographies |
| `data/tracks/` | The ball on both cameras, Schade and Yoro on the main camera, Schade's plants on the pitchside camera, and the ball's path through the turn held against the crowd |
| `ground.py`, `run.py` | Old Trafford and this clip (the pitch's size, the graphics to mask, the grass's colour, Brentford's navy kit), put over the first incident's `analysis/`; `run.py` runs any of the first incident's scripts with them |
| `track_camera.py`, `track_player.py` | The main camera followed through the live shot from a fitted frame; the first incident's player tracker with this ground and the navy kit |
| `kinks.py`, `ball_vel.py`, `hop_check.py` | The ball's track frame by frame; its velocity before and after each frame, whose change peaks at a touch; a hop told apart from a touch |
| `clearance.py`, `graze_main.py`, `fall_main.py` | The grass between the ball and the nearest boot or leg, frame by frame; the bend test on the main camera's ball; when Schade's fall begins |
| `where.py`, `proj.py`, `navy_blobs.py` | Pixels to places on the grass and back; Brentford shirts on the pitch in a frame |
| `pitch_ball.py`, `bg_homog.py`, `pitch_ball_ref.py`, `pitch_steps.py` | The pitchside camera: the ball, the background's homographies, and the ball and Schade's plants carried into one reference frame |
| `pan_check.py`, `club_path.py`, `graze_check.py` | The pitchside ball against the crowd, frame by frame and as one path; the pitchside bend test |
| `line_ridge.py`, `sound_check.py` | A painted line refined in one frame; the pitchside clip's sound |
| `crops.py`, `sheet2.py`, `stab_crops.py` | Enlarged crops and contact sheets, for reading feet and boots by eye |
| `stage.py`, `chance.py`, `reach.py` | The measured scene on one clock; the goal as seen from the ball; how much goal a set goalkeeper leaves open |
| `drawing.py`, `stills.py`, `cards.py`, `part0.py` to `part8.py`, `vertical.py`, `cut.py`, `relay.py`, `thumbnail.py` | The video (see "Drawing the video") |

Each script's docstring gives its usage.

## Running it

Python 3.10 or later and the repository's `requirements.txt`; run everything from the repository root.
Everything from the tracks onward runs from this repository alone, and prints the figures given below:

```
python -I schade/kinks.py 26120 26260 schade/data/tracks/ball_merged.json
python -I schade/ball_vel.py schade/data/tracks/ball_merged.json 26170 26200 8
python -I schade/ball_vel.py schade/data/tracks/ball_merged.json 26190 26206 5
python -I schade/hop_check.py schade/data/tracks/ball_merged.json 26188 26198 26188 26216 51.50 51.66 15.15
python -I schade/hop_check.py schade/data/tracks/ball_merged.json 26215 26240 26215 26240 51.50 51.66 15.15
python -I schade/graze_main.py schade/data/tracks/ball_merged.json 26189 26198 26190 26196
python -I scripts/find_steps.py schade/data/tracks/schade_main.json out/schade_steps.json
python -I scripts/player_speed.py schade/data/tracks/schade_main.json --window 0.30 --step 0.10
python -I schade/stage.py --heights
python -I schade/stage.py
python -I schade/stage.py --run 26150 26185 26187
python -I schade/stage.py --run 26000 26130
python -I schade/chance.py arm:9.0:12.8:219:2.60:4.22 leg:6.51:11.38:189:1.94:4.25 later:4.29:10.95:192:1.68:4.33 nearer:2.0:10.53:192:1.55:4.67 line:0.52:10.22:192:1.55:4.67
python -I schade/reach.py schade/data/tracks/ball_merged.json 26190:1.94:4.25,26205:1.68:4.33,26225:1.55:4.67 26195 26240 5
```

The steps before the tracks read the frames, which are not here (see "The footage is not here"). The command that
made each file in `data/` is given under its section below. On our frames each of them writes a file identical to
the published one (checked on 2 December 2026 with Python 3.10.6, numpy 2.2.6, scipy 1.15.3 and OpenCV 5.0.0),
except `pitch_schade_steps.json`, whose keys were placed by eye, and `ball_merged.json`, which is the two ball
tracks put together as described.

## The method

### The main camera

The broadcast's main camera, 15 m up level with halfway, in one unbroken live shot from Schade near halfway (match
clock 60:47) to both players down by the near post (60:53): main 25942 to 26349, in real time.

- The key frame, main 26200, fitted from 11 landmarks read by eye and then locked to the pitch's lines: 243 of 252
  points, 1.32 px.
- A joint fit of 12 frames from 25950 to 26340, sharing position, roll and lens distortion (`joint_105.json`, the
  shared values in `joint_105.shared.json`): the camera at (51.50, 51.66, 15.15), roll 0.52°, k1 0.36; 0.99 px over
  2,321 points. That is 15 m up, 17.7 m behind the near touchline and 1 m from halfway.
- The pitch's length: joint fits at 103, 104, 106 and 107 m (`joint_L103.json` and so on) give 0.975 to 0.996 px,
  as the 105 m fit does, and move the camera by under 0.5 m, so nothing here depends on it.
- `pass2.json`: pan, tilt and focal length for every frame of the live shot, with the joint fit's position, roll and
  distortion: median 1.00 px, worst 1.43 px. Frames 25942 to 26000 rest on the centre circle alone. Through the turn
  and the roll to the line (26186 to 26250) every frame holds 230 to 270 points at 0.93 to 1.20 px.

```
python -I schade/run.py scripts/fit_keyframe.py frames/schade_live/f_026200.png schade/data/landmarks_026200.json out/key_026200
python -I schade/track_camera.py frames/schade_live out/key_026200_cam.json 26200 25900 26374 out/track_v1.json
python -I schade/run.py scripts/joint_fit.py frames/schade_live out/track_v1.json out/joint_105.json --frames 25950,25975,26000,26025,26050,26075,26100,26150,26200,26250,26300,26340 --shared Cx,Cy,Cz,roll,k1 --free pan,tilt,f
python -I schade/track_camera.py frames/schade_live out/joint_105.json 26200 25900 26374 out/pass2.json --free pan,tilt,f --shared-from out/joint_105.shared.json
```

The other lengths add `--length 103` and so on to the joint fit. `track_camera.py` stops cleanly where the pitch
model leaves the picture, so `pass2.json` runs from 25942 to 26349.

### The ball (main camera)

- Found by its yellowness with the first incident's `scripts/track_ball.py`, at a threshold of 150 rather than
  110: this grass reads about 100 (Anfield's about 60). Legs hide or cut it from 26144 to 26187, with partial
  readings at 26151, 26154, 26156 and 26176 to 26185, often a fifth of the ball. `ball_merged.json` is
  `ball_raw.json` (seeded at 26200) where that found the ball, filled from `ball_raw_early.json` (seeded at 26140),
  leaving out frames neither found.
- The early dribble (25960 to 26100) swings between 5.5 and 16 m/s every 11 to 13 frames, from his feet hiding it
  and small hops; it is not read further. From 26114 to 26137 it is smooth: 5.6 to 6.0 m/s, heading 184 to 187°
  (180° runs straight at the goal line; above 180° turns in towards the goal).
- **The push** (Schade's, alone with the ball; pitchside 703.5, his right boot): from 26138 the ball bends in
  towards the goal and speeds up, heading 186 to 195° and from 5.6 to over 8 m/s, before a boot covers it at 26143.
- **The turn** (`ball_vel.py ... 26170 26200 8`):
  - before, from the partial readings 26176 to 26185: about (-5.2, -4.2) m/s, 6.7 m/s, heading about 219°. On that
    line the ball would have crossed the goal line about 1.8 m outside the near post (0.9 to 2.6 m for a heading 4°
    either way);
  - after, the clean roll from 26187 and 26188: about (-7.8, -1.1) m/s, 7.9 m/s, heading about 188°;
  - the change: about 4 m/s, towards +Y (away from the goal's centre) and a little towards the goal line. The two
    straight paths meet at 26182.5 (in X) and 26184.8 (in Y). The turn is at 26183 to 26186.
- **From the turn to the line:**
  - 26188 to 26198: a clean roll at 7.9 m/s, heading 189° (`hop_check.py ... 26188 26198`, fit rms 0.015 m; the
    last three numbers each `hop_check.py` command takes are the main camera's fitted place, from
    `schade/data/cams/joint_105.shared.json`).
  - 26199 to 26215: hops. The fits over 26200 to 26204 and 26205 to 26209 (`ball_vel.py ... 26190 26206 5`, its
    row 26205) give (-8.00, -2.54) and (-5.19, -0.16) m/s. Half their difference, 1.84 m/s, points at 220.4°, along
    the main camera's line of sight there (220.9°): a ball rising and then falling shows exactly that, and a kick
    would not. The hop rose about 4 cm and lasted about 0.18 s; a smaller one follows. `hop_check.py` splits the
    departures from a straight line the same way.
  - 26215 to 26240: 5.3 m/s, heading 192° (`hop_check.py ... 26215 26240`, fit rms 0.037 m). The speed is lost at the bounces, not along the roll.
  - The ball's centre is over the goal line's outer edge at 26245 and the whole ball at about 26247, at Y about
    10.1 m: 0.9 m outside the goal area and 6.4 m outside the near post.
- Socks tell the players apart on the main camera: Schade's white, Yoro's black with a red band.

```
python -I schade/run.py scripts/track_ball.py frames/schade_live schade/data/cams/pass2.json out/ball_raw.json --seed 26200,1515,490 --first 25942 --last 26349 --threshold 150
python -I schade/run.py scripts/track_ball.py frames/schade_live schade/data/cams/pass2.json out/ball_raw_early.json --seed 26140,1492,555 --first 25942 --last 26189 --threshold 150
```

### Schade's steps

Schade on the main camera, followed in all 241 frames from 25960 to 26200; the first incident's
`scripts/find_steps.py` gives his plants (the first frame of each, and X in metres from the goal line):

| 25960 | 25972 | 25981/84 | 25994 | 26004 | 26015 | 26026 | 26038 | 26052 | 26061 |
|---|---|---|---|---|---|---|---|---|---|
| 42.7 | 41.1 | 39.7 | 38.1 | 36.4 | 34.5 | 32.5 | 30.4 | 28.2 | 26.5 |

| 26073 | 26083 | 26095/97 | 26106 | (about 26116, missed) | 26125/27 | 26137/40 | 26150/52 | 26158 | 26171 | 26185 |
|---|---|---|---|---|---|---|---|---|---|---|
| 24.7 | 22.9 | 21.0 | 19.0 | | 15.6 | 13.6 | 11.6 | 10.1 | 8.5 | 6.7 |

Steps of 1.7 to 2.1 m, 11.2 frames apart on average. From about 26158 a chain may hold one of Yoro's feet. Once the
players fall (from about 26195) the trunk's place on the grass is no longer right, as it assumes an upright runner.

```
python -I schade/track_player.py frames/schade_live schade/data/cams/pass2.json out/schade_main.json --kit navy --seed 26110,1356,499 --first 25960 --last 26200 --ball schade/data/tracks/ball_merged.json --min-area 60 --gate 40
python -I schade/track_player.py frames/schade_live schade/data/cams/pass2.json out/yoro_main.json --kit red --seed 26060,1238,470 --first 25960 --last 26200 --ball schade/data/tracks/ball_merged.json --min-area 60 --gate 40
```

### Schade's speed

- **Trunk heights.** The tracker puts each kit patch at 1.1 m. Read against the players' feet at 26120, 26150, 26176
  and 26190 (`stage.py --heights`), Schade's patch (navy shirt and shorts) stands at 0.87 m (0.79 to 0.95) and Yoro's
  (red shirt) at 1.16 m (1.05 to 1.27). `stage.py` places each trunk at its own height. At 1.1 m Schade sat about
  0.9 m too near the main camera, in front of Yoro at the leg contact, where the broadcast shows Yoro in front.
- **His run** (`stage.py --run 26150 26185 26187`): 5.7 m in 0.7 s through the hold, 8.2 m/s (about 30 km/h),
  heading 211°. From where he was at 26187, that line runs 16° outside the line to the near post and 27° outside the
  line to the goal's centre, and meets the goal line about 3.3 m outside the near post. Earlier in the run (26000 to
  26130) he averaged 8.6 m/s. At his push (26135 to 26145) `player_speed.py` gives 6.8 to 7.6 m/s; it reads the track at
  1.1 m, which gives speeds about 2 per cent lower, and its speeds are unreliable while Yoro's arm covers the shirt
  (26165 to 26185) and once Schade falls.

### The pitchside camera

Brentford's own camera, in the club's Inside Brentford film: low behind the goal line, at Y under about 10 m, with
a long lens looking up the pitch. Image right is towards the goal's centre (-Y). Its picture flattens depth: a boot
that overlaps the ball in the picture may be a metre behind it.

- It zooms in from pitchside 595 to 730 and whip-pans right from 734 to 763. From 595 to 760 Schade dribbles
  towards it with Yoro closing on his left; from 760 to 800 both fall; at about 800 the ball reaches the goal line
  along the bottom of the picture; from 840 to 920 the camera pans to the near post.
- **The push** (700 to 704): Schade's right boot (image left) pushes the ball towards the goal.
- **The background's homographies** (`bg_homog.py`, SIFT matches and RANSAC, the watermark masked), chained to a
  reference frame: 600 to 770 against 700, and 770 to 880 against 856. A camera that only turns and zooms moves
  every still point by one homography, whatever its depth. They hold outside the whip pan (hundreds of matches,
  about 0.3 px), not during 734 to 763; there `pan_check.py` and `club_path.py` take the pan from three strips of
  crowd along the top of the picture instead.
- **The goal line**, refined in frame 856 (`line_ridge.py`, rms 0.53 px), meets the ball's estimated bottom at about
  800, and the whole ball is over at about 802. That is rough: the ball is cut by the picture's edge.
- In the frames measured here, 775 was a copy of 776, an extraction fault at a join; frames extracted in one pass
  will differ there.

```
python -I schade/pitch_ball.py frames/schade_pitch 640 770 1032 872 out/pitch_ball_640.json --threshold 60 --gate 160
python -I schade/pitch_ball.py frames/schade_pitch 700 790 1290 1010 out/pitch_ball_raw.json --threshold 60
python -I schade/pitch_ball.py frames/schade_pitch 776 870 110 1041 out/pitch_ball_late.json --threshold 60
python -I schade/bg_homog.py frames/schade_pitch 600 770 700 out/pitch_bg_homog.json
python -I schade/bg_homog.py frames/schade_pitch 770 880 856 out/pitch_bg_homog_late.json
python -I schade/club_path.py frames/schade_pitch schade/data/tracks/pitch_ball_640.json 725 760 743 out/club_path_743.json
```

`pitch_schade_steps.json` holds Schade's plants on this camera, from `pitch_steps.py` with keys placed by eye on his
white socks.

### The clock between the cameras

The pitchside clip runs in real time, and **main = pitchside + 25441, give or take 2 frames**:

| Event | Pitchside | Main | Main minus pitchside |
|---|---|---|---|
| Schade's plants, as a sequence | | | 25441.5, give or take 2.5 |
| The push | 703.5 | 26141.5 | about 25438 |
| The turn | 743.5 | 26183 to 26186 | 25440 to 25442 |
| The ball reaches the goal line | about 800 | about 26244 | about 25444 |

Schade's steps take about 11 frames on both cameras: 11.2 on the main camera over 20 plants, and 10 to 12 apart on
the pitchside camera (plants at 608, 618, 623, 633, 639/644, 649/650, 656, 670, 674, 684, 692/695 and 720). The push
to the turn takes about 40 pitchside frames against 41 to 44 main frames. Yoro's arm across Schade (main 26165 to
26175, pitchside about 724 to 734) agrees with this clock.

### The touch at the turn

**The ball's motion against the crowd, pitchside** (`python -I schade/pan_check.py frames/schade_pitch
schade/data/tracks/pitch_ball_640.json 728 756`; pixels a frame, + towards the goal's centre; the background is the
far stand, so its motion is the camera's pan alone):

| Pitchside frames | Ball against the crowd |
|---|---|
| 691 to 703 | about -4 to -6 |
| 704 to 708 (the push) | rising from +14 to +36 |
| 709 to 733 | about 30 to 38 |
| 734 to 743 | about 37 to 44 (a step at 733 to 734: Schade's boot against the ball's side away from the goal) |
| 744 | 20 to 27 |
| 745 to 751 | about 7 to 16 (a small rise at 750, about 1 m/s: see "The graze check") |

The drop comes at **743.5, give or take 0.5**, in all three strips of crowd (the third loses its lock from 745, in
the whip pan). The ball is about 105 px across at 736 to 744, so 1 px a frame is about 0.1 m/s across the line of
sight, and the drop is about 2.8 m/s.

**Who was on the ball**, from full-resolution crops (`crops.py`):

- Schade (white socks and boots): at 740 to 742 his boot comes down over the top of the ball; at 743 and 744 it is
  planted against the ball's goal side; it comes away at 745. The boot comes from the image-right side of his shorts
  and he faces the camera, so it is apparently his left.
- Yoro (black socks with red tops, dark boots): at 743 to 746 his boots are behind the ball or to its image left,
  with grass between; at 747 to 750 a boot is alongside the ball's image-left edge, in a picture that flattens depth.
- Direction: the turn cut the ball's motion towards the goal's centre, so the push on it came from the goal side.
  That needs a boot on the ball's goal side: Schade's. Yoro's boot, on the other side, would have pushed it the other
  way.
- The main camera agrees: its turn at 26183 to 26186 is pitchside 742 to 745 on the clock, and its change of
  velocity points away from the goal's centre.

### The graze check

Did Yoro's boot graze the ball at his moment (pitchside 747 to 750, main 26188 to 26191 on the clock), by less than
the ball's motion could show? **No graze shows.** From main 26188 nothing touched the ball, and the small turn it
made once clear fits the spin Schade's sole gave it.

**Nothing touched the ball from main 26188** (`python -I schade/clearance.py frames/schade_live
schade/data/tracks/ball_merged.json 26184 26198 out/clearance.jpg`). Two things that touch also touch in every
picture of them, so grass between the ball's outline and a boot or leg in a frame rules out contact in that frame,
and a gap in the picture can only understate the real one. The script outlines the ball, the white things around it
(boots, Schade's socks) and the dark things (Yoro's socks). 1 px at the ball is about 15 mm.

| Main | Nearest white | Nearest dark (Yoro's socks) |
|---|---|---|
| 26184 to 26187 | touching (the ball against or partly behind Schade's boot: his touch) | 0.29 to 0.75 m |
| 26188 | 0.07 m | 0.36 m |
| 26189 | 0.12 m | 0.41 m |
| 26190 | 0.19 m | 0.48 m |
| 26191 | 0.28 m | 0.55 m |
| 26192 | 0.38 m | 0.63 m |
| 26193 to 26198 | 0.49 to 0.63 m | 0.70 m or more |

- Grass also lies above the ball in the picture in these frames, so no boot hidden behind it touched its far side:
  the leg would show above it.
- In 26184 to 26187 Yoro's boot is hidden behind Schade's legs, so the main camera cannot clear those frames. On the
  clock his moment starts at 26188 (26186 at the clock's early limit, 26190 at its late one).

**The ball's path, both cameras** (`python -I schade/graze_check.py frames/schade_pitch
schade/data/tracks/pitch_ball_640.json 747 738 758 745 752` and `python -I schade/graze_main.py
schade/data/tracks/ball_merged.json 26189 26198 26190 26196`). The pitchside script finds the ball's edges to a
fraction of a pixel, holds them against the crowd, and puts the ball's place in metres from its own size in the
picture (92.7 px across). Both scripts fit a straight line with one bend and scan the bend's place, over the frames
after the ball left Schade's boot (pitchside 745 to 752, main 26189 to 26198).

- Across the pitchside picture: the ball's sideways speed towards the goal's centre rises by 1.08 m/s, give or take
  0.18, at pitchside 750.0. A single bend there leaves 3.7 mm of scatter, at 749.5 4.4 mm, at 748 6.5 mm and at 747
  8.7 mm, against 10.7 mm for a straight line and 5.7 mm for a steady curve. With the bend at 750 fitted, a second
  one at 747 to 748 comes out at -0.11 to +0.20 m/s, give or take 0.23 to 0.37: no change there, to within about
  0.7 m/s.
- Up the pitchside picture: bends of 0.1 to 0.3 m/s, all downwards: no lift.
- Main camera, across its picture: the path bows by about half a pixel. A straight line leaves 8.5 mm of scatter; a
  steady sideways pull of about 4 to 5 m/s² towards the goal's centre leaves 4.5 mm; a single bend at 26192 to 26193
  (0.56 m/s) leaves 4.1 mm. It cannot tell the two apart. Along its line of sight nothing shows beyond the noise.
- Together: about 0.6 to 1 m/s sideways towards the goal's centre, a turn of 4 to 8°, on both cameras. The best bend
  places, pitchside 750 and main 26192 to 26193, are the same moment if the clock here is 25442 to 25443, inside its
  range. On the main camera all of the turn happens with grass around the ball, so it is not a touch. Either camera
  alone could be fooled (the hand-held camera's own sway; half a pixel on the main camera), but they agree in
  direction, size and time.

**What turned it** (reasoning, not measured). Schade's sole pressed down on the ball's goal side at pitchside 740
to 744. That spins the ball about the pitch's long axis; until the spin matches the roll, the ball slides on the
grass, and friction pushes it back towards the goal's centre, the way it turned. A boot on the ball's other side,
where Yoro's is in the pitchside picture, would push it the same way, so the direction alone cannot tell them apart;
the gaps above do. The spin itself cannot be read: at 7.5 m/s a rolling ball turns about 78° between frames.

**The sound shows nothing** (`sound_check.py`). The pitchside clip's sound is a steady roar with no sharp sound at
Schade's touch (743.5) or at 747 to 750. Schade's touch, which the pictures prove, leaves no mark, so the sound
cannot show a graze either way.

### The order of events

Main-camera frames; pitchside = main - 25441.

| Main | What |
|---|---|
| 26141 | Schade's push: the ball bends in towards the goal and speeds up |
| about 26168 to 26185 | Yoro alongside on Schade's left (the goal side); his right hand on Schade's left arm and side, both players' arms out |
| about 26174 to 26175 | Schade's boot touches the ball on its side away from the goal (pitchside 733 to 734), nudging it towards the goal's centre |
| 26181 to 26187 | Schade's boot comes down on top of the ball and turns it away from the goal (pitchside 740 to 745); the ball comes away from it between 26187 and 26188 |
| about 26183 to 26199 | Yoro's right leg comes in between Schade's legs from behind at pitchside 742 to 743, while Schade's left boot is on the ball, and stays there to about pitchside 758, its boot beside or behind the ball. On the main camera grass lies between the ball and every boot and leg from 26188 ("The graze check"); the ball is then 0.4 to 1.2 m ahead of Schade's boot |
| 26189 to 26198 | The ball, clear of everyone, turns slightly towards the goal's centre: the spin from Schade's sole, not a touch |
| 26197 to 26199 | Schade's right foot, swinging forward for its next step (due about 26196 on his rhythm), comes down over and beside Yoro's right lower leg, which lies across its path (pitchside 756 to 758). The likeliest reading: his right foot or ankle caught on Yoro's shin. A contact cannot be proven: the pitchside picture flattens depth, and a shin is about 7 px wide on the main camera (about 67 px a metre there) |
| 26199 to 26205 | Schade's fall begins. Pitchside: his arms go out and his trunk tilts from 758 to 760. Main camera (`fall_main.py`): his head rises with Yoro's shoulders to 26200; the gap between them shrinks from 26201 and closes fast at 26204 to 26205 |
| 26205 to 26225 | Both go down; on the ground by about 26225 |
| 26199 to 26215 | The ball hops, clear of everyone |
| 26245 to 26247 | The ball crosses the goal line, 6.4 m outside the near post. It was in play throughout the contact |

Whether the hold made Schade step on the ball cannot be measured from these pictures.

```
python -I schade/fall_main.py . schade/data/cams/pass2.json frames/schade_live 26184 26218 1380 360 1500 540 6.6 10.9
```

### Where everyone was

Feet read on enlarged crops and placed on the grass with the main camera (`where.py`): about 0.2 m near the goal,
0.5 m at 20 to 30 m. These places are in `stage.py`.

| Who | At the hold (26170) | At the leg contact (26190) |
|---|---|---|
| Ball | about (9.0, 12.8), hidden by legs; from its path | (6.51, 11.38) |
| Schade (7) | trunk about (9.2, 12.6) | right boot (6.65, 10.99), his trunk over it |
| Yoro (15) | alongside, on Schade's goal side | a dark boot, probably his, at (6.86, 10.71), 0.7 m from the ball |
| Goalkeeper (1) | (2.60, 4.22) | (1.94, 4.25) |
| United's 5, 2 and 23 | | (21.3, 13.1), (23.1, -0.5), (28.7, 20.8) |
| Other Brentford players | none in the picture | none in the picture |

- The goalkeeper backed towards his line along the near post's line: (4.25, 4.41) at 26140, (3.42, 4.26) at 26155,
  (2.60, 4.22) at 26170, (2.29, 4.25) at 26185, (1.94, 4.25) at 26190, (1.68, 4.33) at 26205, (1.55, 4.67) at 26225.
- The picture at 26190 covers the pitch from the goal line to 23 to 33 m out, across its whole width. No navy shirt
  but Schade's is on it at 26140, 26170, 26190 or 26220 (`navy_blobs.py`).
- The referee was at about (54.6, 7.3) at 26000, 19 m behind Schade, and is nowhere in the picture from 26030. At the
  leg contact he was more than about 20 m behind the play, looking along the run from behind the two players.
- **The race** for the ball was not close, so no model of it was run. At the leg contact Schade's boot was 0.4 m from
  the ball and his body about 0.4 m, over his planted boot; the ball ran at 7.7 m/s on a line about 23° to the right
  of his and took 1.1 s to reach the goal line. Even running straight on, he would have stayed within 0.4 to 1.3 m
  of it for 0.3 s; turning towards it, he could have played it anywhere along its path.

### The chance, seen from the ball

`chance.py`, with the posts' inner edges at Y = ±3.66 m (the last two rows take the ball's heading from its roll
from 26215 to 26240, 192°):

| Moment | Ball (X, Y) | To the goal's centre | To the near post | Goal angle | Goal each side of the goalkeeper | Ball's heading off the line to the goal's centre |
|---|---|---|---|---|---|---|
| The hold, 26170 | (9.0, 12.8) | 15.7 m | 12.8 m | 15.9° | 7.8° near, 8.1° far; he is 10.7 m away | 16°, on a line 1.8 m outside the near post |
| The leg contact, 26190 | (6.51, 11.38) | 13.1 m | 10.1 m | 16.7° | 7.5° and 9.3°; 8.5 m away | 51°, towards the byline |
| 0.3 s later, 26205 | (4.29, 10.95) | 11.8 m | 8.5 m | 14.1° | 9.0° and 5.2° | 57° |
| 0.7 s later, 26225 | (2.0, 10.53) | 10.7 m | 7.2 m | 8.2° | 5.9 m away, 0.4 to 1.2 m from every line to the goal mouth | 67° |
| At the line, 26240 | (0.52, 10.22) | 10.2 m | 6.6 m | 2.4° | | 75° |

The ball at the leg contact was 6.5 m from the goal line (about 7 yards) and 2.2 m outside the goal area's side.

### The goalkeeper's reach

`reach.py`: for each moment Schade might have played the ball next, every shot along the ground from the ball into
the goal (the ball's centre within Y = ±3.55 m, so the whole ball is in), against the goalkeeper's measured place
(held at his 26225 place after it, though he was still moving towards the ball's side). "Hardest shot" is the shot
whose line passes furthest from him; "open" is the angle of goal whose shots pass further than r from him.

| Next touch | Ball (X, Y) | Goal angle | Goalkeeper | Hardest shot passes him at | Ball's travel to him; time at 15 / 20 / 25 m/s | Open beyond r = 0.75 / 1.0 / 1.5 m |
|---|---|---|---|---|---|---|
| 26195 (+0.1 s) | (5.75, 11.27) | 15.5° | (1.85, 4.28) | 1.10 m, far post side | 7.9 m; 0.53 / 0.40 / 0.32 s | 4.7 / 1.1 / 0° |
| 26200 (+0.2 s) | (5.04, 11.17) | 14.6° | (1.77, 4.30) | 1.06 m, near post side | 7.5 m; 0.50 / 0.38 / 0.30 s | 3.3 / 0.4 / 0° |
| 26205 (+0.3 s) | (4.29, 10.95) | 13.6° | (1.68, 4.33) | 1.06 m, near | 7.0 m; 0.47 / 0.35 / 0.28 s | 2.5 / 0.5 / 0° |
| 26210 (+0.4 s) | (3.72, 10.89) | 12.4° | (1.65, 4.42) | 1.08 m, near | 6.7 m; 0.45 / 0.34 / 0.27 s | 2.8 / 0.7 / 0° |
| 26215 (+0.5 s) | (3.13, 10.75) | 11.1° | (1.61, 4.50) | 1.10 m, near | 6.3 m; 0.42 / 0.32 / 0.25 s | 3.2 / 1.0 / 0° |
| 26225 (+0.7 s) | (2.05, 10.54) | 8.1° | (1.55, 4.67) | 1.17 m, near | 5.8 m; 0.39 / 0.29 / 0.23 s | 4.2 / 1.7 / 0° |
| 26235 (+0.9 s) | (0.98, 10.29) | 4.2° | (1.55, 4.67) | 1.37 m, near | 5.5 m; 0.37 / 0.27 / 0.22 s | 4.2 / 3.9 / 0° |

- The goal angles here use the scoring width, so they run a little below the table above, which uses the posts'
  inner edges. A lofted shot is left out: from a few metres it cannot clear a keeper's raised arms and still come
  down under the bar.
- The reaches are assumptions (see "How sure"). With the goalkeeper's place moved 0.2 m each way along X and along
  Y, for touches from 26195 to 26225, the hardest shot passes him at 0.89 to 1.36 m; the open angle beyond 1.0 m is
  at most 3.6°, beyond 0.75 m at most 6.1°, and beyond 1.5 m there is none in any case.
- At no moment, on this model, could Schade have aimed at more than a sliver of goal beyond a set keeper's arms: at
  most about 2° (about 0.25 m wide where the shot passes him) on the measured places, and nothing at all against a
  step or a short dive.

## Drawing the video

Every picture in the video is drawn by the code here from the files in `data/`, with the first incident's drawing
code in `video/`. Five moments are held as stills, each drawn two ways: over the broadcast's or the club's own
frame, and traced (our pitch, players, lines and outlines, none of the frame's pixels). Without the frames, or with
`--no-footage`, the traced versions are used. The Short holds no broadcast or club picture either way.

| File | What it does |
|---|---|
| `stage.py` | The measured scene on one clock: the ball, Schade, Yoro and the goalkeeper, readable at any moment |
| `drawing.py` | The first incident's look, set up for Old Trafford, this match's kits and this scene |
| `stills.py` | The five stills, each over its frame and traced |
| `cards.py` | What the parts share: the scene's shots, the three questions, the Law's tiles, lines struck through, enlargements |
| `part0.py` to `part8.py` | The nine parts of the long video |
| `vertical.py` | The upright Short |
| `cut.py` | The film cut to its narration script |
| `relay.py` | The recorded voice laid on this film's own clock |
| `thumbnail.py` | The three thumbnails for YouTube's test, and the titles beside them |

```
python -I schade/thumbnail.py out/thumbnails --large
python -I schade/cut.py SCRIPT.md out/long.mp4 --no-footage --captions --jobs 4
python -I schade/cut.py SCRIPT.md out/short.mp4 --short --captions --jobs 4
```

`cut.py` takes its timing from the narration script, in the format `video/narration.py` describes; the script is
not in this repository. `--recorded spans.json` times it on a recorded voice instead of a reading pace, and `--jobs`
splits the film between that many processes, each needing about 2 GB of memory. The narration was spoken by a
synthetic voice from ElevenLabs with the first incident's `video/speak.py`, and joined to the film with
`video/voice.py join`, as the [repository's README](../README.md) describes. `speak.py` lays a recording out with the
first film's silences, so `relay.py` lays the same recording again on this film's own clock, cutting only in the
silence between paragraphs and sending nothing anywhere; with `--drop`, it leaves out a paragraph that was recorded
and has since been cut from the script.

## The footage is not here

The steps before the tracks read frames from two official uploads by Brentford FC on YouTube, both 1920 x 1080 at
50 frames a second, and those are not in this repository:

| Folder the scripts expect | Upload | Frames |
|---|---|---|
| `frames/schade_live` | [Manchester United 0-4 Brentford, Wilson, Ajer & Schade score, Extended Premier League Highlights](https://www.youtube.com/watch?v=OltyVJ7AmR8) | 25900 to 26374, counted from the start of the upload: the live shot from the main camera |
| `frames/schade_pitch` | [We beat Man United 4-0! A historic day at Old Trafford! Inside Brentford](https://www.youtube.com/watch?v=DHZBoLOHqCs) | 400 to 974, counted from the start of a 30 s section that ends at 4:50 |

Frames are named `f_026200.png` and so on. The section of the second upload was cut without re-encoding, from the
keyframe before 4:25 to 4:50; at 30.0 s long it should start at 4:20, though that is inferred from its length, not
checked against the upload. With a copy of each, ffmpeg writes the frames under those numbers:

```
ffmpeg -i highlights.mkv -vf "select='between(n,25900,26374)'" -fps_mode passthrough -start_number 25900 frames/schade_live/f_%06d.png
ffmpeg -i section.mkv -vf "select='between(n,400,974)'" -fps_mode passthrough -start_number 400 frames/schade_pitch/f_%06d.png
```

The measurements were made on the VP9 streams (format 303) of both uploads. Another stream of the same upload has
the same frames under the same numbers, with slightly different pixels.

## Sources

- IFAB, the Laws of the Game: [Law 9](https://www.theifab.com/laws/latest/the-ball-in-and-out-of-play/),
  [Law 12](https://www.theifab.com/laws/latest/fouls-and-misconduct/),
  [Law 16](https://www.theifab.com/laws/latest/the-goal-kick/),
  [Law 17](https://www.theifab.com/laws/latest/the-corner-kick/) and the
  [VAR protocol](https://www.theifab.com/laws/latest/video-assistant-referee-var-protocol/)
- Premier League: [the Laws for 2026/27](https://www.premierleague.com/en/news/4688755/whats-new-in-202627-laws-of-the-game)
  (23 August 2026) and its
  [football principles for 2026/27](https://www.premierleague.com/en/news/4674118/premier-league-sets-football-principles-for-202627-season)
  (12 June 2026)
- UEFA, [tripping](https://www.uefa.com/running-competitions/refereeing/clear-line/penalties/tripping/) and
  [holding and pushing](https://www.uefa.com/running-competitions/refereeing/clear-line/penalties/holding-pushing/)
- Sky Sports, [Ref Watch](https://www.skysports.com/football/live-blog/13576553/ref-watch-and-premier-league-weekend-reaction-live-dermot-gallagher-assesses-the-big-refereeing-decisions),
  30 November 2026
- Keith Hackett in Football Insider, 28 November 2026, [via Yahoo](https://sports.yahoo.com/articles/where-var-ex-refs-chief-165912218.html)
- Premier League, [Old Trafford's stadium page](https://www.premierleague.com/clubs/12/Man-Utd/stadium)
- [Sensors 23(9) 4483 (2023)](https://www.mdpi.com/1424-8220/23/9/4483), the nearest study found on goalkeepers'
  save times

## How this was made

The measuring code was written with Claude, Anthropic's AI model, working to the repository owner's brief. A
second, independent reading checked the Law against the measurements, as described above. The video's narration is
read by a synthetic voice from ElevenLabs. If you find a mistake, open an issue.

## Licence

The same terms as the rest of the repository: the code is under the MIT licence (see [LICENSE](../LICENSE)), and
the data in `schade/data/` and the text of this file are under
[Creative Commons Attribution 4.0 International](https://creativecommons.org/licenses/by/4.0/) (CC BY 4.0). Neither
licence covers the match footage, which is not in this repository, or the words quoted from the Laws of the Game
and from the reports listed under Sources.
