# Would Isak have reached the ball?

Liverpool v Manchester United, Anfield, 22 November 2026, 8th minute. Leny Yoro is sent off for denying
Alexander Isak an obvious goal-scoring opportunity. Isak's last touch had sent the ball on towards the
goalkeeper, Senne Lammens, and the argument since has been whether Isak would have reached it first.

This repository holds the workings behind [the video](https://www.youtube.com/watch?v=5qemHMNxvPA): where the ball
and the players were in every frame, measured from the broadcast pictures; a model of the race that never
happened; and the code for both. It holds no footage.

The workings for a second incident, Yoro on Schade (Manchester United v Brentford, Old Trafford, 28 November
2026), are in [`schade/`](schade/), behind [the second video](https://www.youtube.com/watch?v=-EgwqxHSzXU).

The workings for a third incident, whether the ball went out before Liverpool's opener against Sunderland (Anfield,
2 December 2026), are in [`liverpool-sunderland/`](liverpool-sunderland/), behind
[the third video](https://www.youtube.com/watch?v=TGzw5U4jt-g).

The workings behind [the fourth video](https://www.youtube.com/watch?v=DsWexDfbKJQ), on why Manchester City's two
verdicts differ (the Court of Arbitration for Sport in 2020, the Premier League's Commission in 2026), are in
[`city-proof/`](city-proof/).

The workings behind [the fifth video](https://www.youtube.com/watch?v=drI3zloYcw4), on what is still blacked out in
the Commission's full decision on Manchester City, published by the Premier League on 6 December 2026, are in
[`city-redactions/`](city-redactions/).

## The finding

- **Not fouled, Isak's body would have been about 1.9 m from the ball when Lammens' gloves reached it.** In 95%
  of 200,000 runs of the model the distance is between 1.4 and 2.35 m.
- A foot stretched out in stride reaches 1.0 to 1.25 m from the body's centre. That leaves him about 0.75 m
  short, and first to the ball in almost no run. With a full-length slide (1.35 to 1.6 m) he is first in about
  1 run in 16.
- Lammens beat a striding Isak by about a quarter of a second (0.24 s; 95% of runs 0.08 to 0.40). Had he been
  three tenths of a second later, Isak is first in three runs out of four.
- Isak did not stop running. He slowed from 34 to 31 km/h to take his touch and was holding that speed when the
  contact came 0.18 s later. The touch turned a ball arriving at 22 km/h into one leaving at 52.
- To have his body at the ball he had to average 36.7 km/h for a second and a half, from a start of 31. The
  fastest speed recorded in the Premier League is 37.4 km/h.

## What this does and does not settle

Three questions sit side by side, and this work answers only the first.

1. **What would have happened?** Most likely the goalkeeper gets the ball, with Isak close but not close enough.
2. **What could the referee judge?** He had one look at full speed from 14 m behind the play, with the ball
   running away from him. Law 12 asks for likelihood, not certainty.
3. **Was the decision an obvious error?** That was the question on appeal. An independent commission of three
   removed Yoro's suspension on 24 November, unanimously. Its written reasons were published on 26 November. As
   reported, it found that Isak had lost control of the ball with his heavy touch and that the goalkeeper would
   have gathered it first.

The same reports say that Manchester United gave the commission an analysis that put Isak "at best" 1.8 m short
of the ball, and that the commission wrote it had no way of testing it. That figure and the 1.9 m here were made
separately, and ours was computed before the reasons were published. How United's was measured is not public, so
the two may not measure the same distance. [METHOD.md](METHOD.md) says what we read.

Law 12 gives four considerations for this kind of red card. Our reading of them against the measurements:

| Consideration | Reading | Measured |
|---|---|---|
| Distance between the offence and the goal | for a red card | 21.3 m from the middle of the goal, 3.7 m outside the penalty area |
| General direction of the play | for, but across the goal | Isak's run is 41° off the line to the middle of the goal, the ball's path 29° |
| Location and number of defenders and attackers | for | only the goalkeeper ahead; Yoro level with Isak; the next defender 11.5 m away |
| Likelihood of keeping or gaining control of the ball | against | the ball pulling away at 5 m/s; first to it in stride in almost no run |

That is a reading, not a ruling. [METHOD.md](METHOD.md) gives the sources.

## How sure

One thing changed at a time (50,000 runs each):

| Change | Distance left (95% of runs) | Isak first, in stride | Isak first, sliding |
|---|---|---|---|
| as modelled | 1.87 m (1.39 to 2.36) | 0.1% | 6% |
| he holds his speed and does not speed up again | 2.50 m (1.91 to 3.11) | 0% | 0% |
| top speed 9.0 to 9.5 m/s instead of 9.2 to 9.8 | 2.04 m (1.58 to 2.50) | 0% | 1% |
| top speed 9.5 to 10.0 m/s | 1.70 m (1.22 to 2.18) | 1.2% | 19% |
| his starting speed measured across the contact (the first run's 8.82 m/s) | 1.62 m (1.06 to 2.18) | 4% | 30% |
| a speed error of 0.40 m/s instead of 0.18 | 1.86 m (1.10 to 2.63) | 3% | 16% |

The shares depend on the sizes of the errors we chose, so read them as rough odds, never to a decimal.

Not measurable from the pictures, and not pretended to be:

- **His reach.** There are no body measurements. The two ranges are assumptions.
- **His top speed.** No official figure for him was found. The model lets him return to 33 to 35 km/h because he
  was measured at 34.1 km/h half a second before the contact.
- **The goalkeeper's choice.** Lammens is taken exactly as filmed. Nobody can say whether he would have come out
  the same way with Isak still on his feet.

## What is here

| Path | What it holds |
|---|---|
| [METHOD.md](METHOD.md) | The method in full, with every measured figure and what was assumed |
| `data/cams/` | The fitted camera of every frame, for the main camera and for the high replay angle |
| `data/tracks/` | The ball and the three players: where they are in each picture, and where that puts them on the pitch |
| `data/results/` | The race model's output, and the first run that the independent check replaced |
| `data/scene.json` | Everything on one clock, 50 times a second, as the video draws it |
| `analysis/` | The pitch as Law 1 fixes it, the camera model, line fitting, the ball's flight, two-camera geometry |
| `scripts/` | The steps of the measurement, one script each, and the race model |
| `tools/` | Helpers for checking a result by eye |
| `video/` | The drawing code for the video, the Short and the thumbnails (see "Drawing the video") |

Coordinates are in metres: X from the goal line Liverpool attack, Y across the pitch from the middle of that
goal (positive away from the main camera), Z up. Time is in seconds on the clock of the live shot: frame N of
that shot is N / 50 s.

## Running it

Python 3.10 or later, and `python -m pip install -r requirements.txt`. The video code also needs ffmpeg on the
path and reads its fonts from the Windows font folder.

Everything from the pixel tracks onward runs from this repository alone. Each command below writes a file that
is identical to the one published in `data/` (checked with numpy 2.2.6 and scipy 1.15.3):

```
python -I scripts/two_camera.py none data/cams/pass2.json data/tracks/ball_raw.json none data/cams/l3_pass2.json data/tracks/l3_ball_raw.json out/ball_two_camera.json --anchors 4928.54:180.0,4956.74:236.5 --real-time-until 4970 --last 5021 --fit data/tracks/ball_3d.json

python -I scripts/fit_ball.py none data/cams/pass2.json data/tracks/ball_raw.json out/ball_final.json --events "245:f,265.8:t,277.4:b,295.9:b,313.7:b,328.5:b,343.5:b" --arc-g 3,4,5,6 --free-height 0.5 --second none data/cams/l3_pass2.json data/tracks/l3_ball_raw.json data/tracks/ball_two_camera.json

python -I scripts/two_camera_player.py data/cams/pass2.json data/tracks/isak_raw.json data/cams/l3_pass2.json data/tracks/l3_isak_raw.json data/tracks/ball_two_camera.json out/isak_two_camera.json --first 195 --last 310

python -I scripts/race_model.py data/tracks/ball_final.json data/tracks/gather.json data/tracks/isak_two_camera.json out/race.json

python -I video/build_scene.py data/tracks data/results/race.json out/scene.json
```

`none` stands where a script expects a folder of frames it does not open at this step. Yoro's track is made like
Isak's; Lammens' takes `--first 233 --last 372 --extend 14`. Two more that only read the data:

```
python -I scripts/player_speed.py data/tracks/isak_two_camera.json --first 4.2 --last 5.5 --side before
python -I tools/pixel_to_pitch.py data/cams/pass2.json 275 spot=960,540
```

The race model's options are its assumptions: `--vmax`, `--tau`, `--stride`, `--slide`, `--t0`, the error sizes
and the seed. Change one and see what moves.

## Drawing the video

Every picture in the video is drawn by the code in `video/` from the files in `data/`. No editing program is
involved: where the players and the ball stand in each picture is read from the measurements.

| File | What it does |
|---|---|
| `build_scene.py` | Puts the tracks and the race on one clock (`data/scene.json`) |
| `engine.py`, `story.py` | The drawing tools, and the key scene with its words filled in from the measurements |
| `look_matchday.py`, `kit.py` | The look the video uses, and on top of it the film's words, cards and charts |
| `part0.py` to `part7.py` | The eight parts of the long video |
| `short.py` | The upright Short |
| `narration.py`, `film.py` | The narration script read as timing, and the film cut to it |
| `voice.py`, `voice_words.ps1` | The sheet the narrator reads from, the recordings fitted to the script, and the voice put under the film |
| `speak.py` | The narration spoken by a voice from ElevenLabs instead, laid out the same way |
| `captions.py` | The narration as a subtitle file (.srt) on the film's clock |
| `thumbnail.py` | The thumbnail tests |
| `look_blueprint.py`, `look_editorial.py`, `style_tests.py`, `style_reel.py` | Two looks that were tried and not chosen, and the test that compared the three |

```
python -I video/thumbnail.py data out/thumbnails
python -I video/film.py SCRIPT.md data out/long.mp4 --no-footage --captions --jobs 4
python -I video/film.py SCRIPT.md data out/short.mp4 --short --captions --jobs 4
```

`film.py` takes its timing from the narration script, a Markdown file in the format `video/narration.py`
describes; the script is not in this repository. `--captions` writes the narration under the picture.
`--no-footage` draws the four moments that the video holds as broadcast stills as our own drawing of the same
frame; with `--frames frames/lfc50_live` (see below) they are the broadcast frames. `--jobs` splits the film
between that many processes, each of which needs about 2 GB of memory. The Short holds no broadcast picture
either way. A film is written as H.264 at 50 frames a second in BT.709 colour and says so in the file, because
a player takes an unmarked film of this size to be BT.709 and would show one written otherwise with its reds
lighter and its greens darker than they were drawn. `thumbnail.py --large` also writes each thumbnail at
3840 x 2160.

The film follows the voice, not the other way round. The narrator records one sound file for each part, with
about three seconds of silence between paragraphs, and reads a paragraph again from its first word after a slip:

```
python -I video/voice.py sheet SCRIPT.md READING.md
python -I video/voice.py fit SCRIPT.md voice out/voice
python -I video/film.py SCRIPT.md data out/long.mp4 --no-footage --recorded out/voice/spans.json --jobs 4
python -I video/voice.py join out/long.mp4 out/voice/narration.wav out/long_voiced.mp4
```

`voice.py fit` finds the takes by the silences, and matches them to the script's paragraphs by three kinds of
evidence: how much speech a paragraph should hold at the reader's own pace (pauses left out, because they vary
far more than the pace of the words), whether its full stops and commas fall on pauses, and sound: a take whose
first words are heard again at the start of the next take was read again, so it is left out. None of that hears
a word.

On Windows it then asks the speech recogniser the system carries (System.Speech, through `voice_words.ps1`; it
runs on the computer itself and sends nothing anywhere) which words of the part's script each take holds, and
when each word begins. That checks the matching, and it times the pictures: a word inside a paragraph takes the
moment it was heard at. Without the recogniser (`--deaf`, or another system) the words are placed between the
pauses by their letters. On the one real voice tried so far that was within 0.2 s for half the words and 0.4 s
for nine in ten, and one sentence break of six was put at the wrong pause, 1.5 s early: a reader draws out one
phrase and hurries the next, and the letters cannot know which. So without the recogniser, check the pictures
against the words by eye. The report says what was used, what was left out, and what the recogniser heard
there. The matching was tested on a computer voice with slips put in; the whole has run on one real recording
so far, which had no slips. The recordings are not in this repository.

The narration can also be spoken by a voice from ElevenLabs' text-to-speech service. That is paid by the
character and needs your own key:

```
python -I video/speak.py SCRIPT.md out/voice --voice VOICE_ID --key-file .env
```

`speak.py` sends the spoken lines one part at a time, with the figures written out as they are said, and keeps
every answer, so that nothing is paid for twice. It writes the same `spans.json` and `narration.wav` as
`voice.py fit`, and the two commands after it are the same. The service reports when each character is spoken.
That says where each paragraph lies in the sound, but the pictures are timed by the speech recogniser, as for a
recording: on the one voice measured the service's own times ran late, by about 60 ms for the middle word and by
up to half a second. The recogniser also checks that every word of the script is in the sound, in order, because
a voice model can leave one out or say one twice. It does not hear everything: it misses a short first word
after a pause, and it could not get into a sentence that opens on a name it would say differently. A word it
did not hear takes the service's time less how late those usually run, kept between the words heard around it,
and the report names it. Neither can tell how a name is pronounced, so the report lists when each name is first
said, to be listened to. The key is read from the environment variable `ELEVENLABS_API_KEY` or from the file
named. It goes to the service and nowhere else, and git ignores a `.env` file here.

The same timing gives the subtitles. `captions.py` writes the script's own words, with its figures as written,
as a SubRip file of captions of one or two lines, each starting on the moment its first word is spoken:

```
python -I video/captions.py SCRIPT.md out/long_en.srt --recorded out/voice/spans.json
python -I video/captions.py SCRIPT.md out/short_en.srt --short --recorded out/voice_short/spans.json
```

## The footage is not here

The steps before the pixel tracks (fitting the cameras, finding the ball and the players, timing the
goalkeeper's touch) read the broadcast frames, and those are not in this repository. They come from two official
uploads by Liverpool FC on YouTube, both 1920 x 1080:

| Folder the scripts expect | Upload | Frames |
|---|---|---|
| `frames/lfc50_live` | [Highlights: Liverpool 4-0 Man Utd](https://www.youtube.com/watch?v=9bLh_lq4SrI), the 50 frames a second stream | 0 to 474: one unbroken shot from the main camera, in real time |
| `frames/lfc_l3` | [Extended Highlights: Liverpool 4-0 Man Utd](https://www.youtube.com/watch?v=SC-a4uZlt70), 25 frames a second | 4920 to 5052: the high replay angle |

Frames are counted from 0 at the start of each upload and named `f_000000.png` and so on. With a copy of the
upload, ffmpeg writes them under those numbers:

```
ffmpeg -i highlights.mkv -vf "select='between(n,0,649)'" -fps_mode passthrough -start_number 0 frames/lfc50_live/f_%06d.png
ffmpeg -i extended.mkv -vf "select='between(n,4920,5052)'" -fps_mode passthrough -start_number 4920 frames/lfc_l3/f_%06d.png
```

The measurements were made on the AV1 stream of the first upload and the VP9 stream of the second. Another
stream of the same upload has the same frames under the same numbers, with slightly different pixels.
The sound for the whistle came from Manchester United's
[extended highlights](https://www.youtube.com/watch?v=yh_P01QcGLQ).

## What checking changed

The first run of the model said 1.6 m, first in stride in about 1 run in 20 and with a slide in 1 in 3. A second,
independent calculation from the same tracks, with its own code, found four faults. Each was confirmed here
before it was adopted.

1. **The starting speed.** It had been fitted across the moment of contact, so four of its nine positions came
   from after it, where the two bodies overlap in the picture and Isak's measured position jumps. Using only the
   positions before the contact gives 8.58 m/s instead of 8.82. This alone moved the answer from 1.6 to about
   1.85 m.
2. **The goalkeeper's touch** was timed a little late and too narrowly. The window is now 6.994 to 7.016 s.
3. **A rounding fault** read the single worked cases 0.007 s late, which flattered Isak by 6 to 7 cm there.
4. **The goalkeeper's margin** had been measured against a ball that stops at his touch. The ball was still
   doing 6.4 m/s, so his real margin is several times larger. It is now measured by letting the ball run on.

The first run's output is kept as `data/results/race_first_run.json`.

## Sources

- IFAB, [Law 12: Fouls and Misconduct](https://www.theifab.com/laws/latest/fouls-and-misconduct/) and the
  [law changes for 2026/27](https://www.theifab.com/law-changes/latest/)
- UEFA, [denying an obvious goal-scoring opportunity](https://www.uefa.com/running-competitions/refereeing/clear-line/red-cards/dogso/)
- The FA, [disciplinary regulations 2026-27](https://www.thefa.com/-/media/files/thefaportal/governance-docs/rules-of-the-association/2026-27/section-9---disciplinary-regulations.ashx)
- Premier League Match Centre, 23 November 2026:
  [why Yoro was sent off](https://www.premierleague.com/en/news/4765366/mw11-var-decisions-explained-why-yoro-was-sent-off)
- Sky Sports, 24 November 2026: [the officials' audio](https://www.skysports.com/football/news/13616033/leny-yoro-red-card-ref-chief-howard-webb-backs-process-that-saw-man-utd-defender-sent-off-at-liverpool)
  and [the successful appeal](https://www.skysports.com/football/news/13616021/leny-yoros-red-card-for-manchester-united-against-liverpool-overturned-following-successful-appeal)
- The commission's written reasons, as reported on 26 November 2026 by
  [ESPN](https://www.espn.com/soccer/story/_/id/50604016/leny-yoro-manchester-united-red-card),
  [Sky Sports](https://www.skysports.com/football/news/13616792/leny-yoro-red-card-written-reasons-why-manchester-united-defenders-red-card-at-liverpool-was-overturned-published-by-the-fa)
  and [The Independent](https://www.aol.co.uk/articles/liverpool-v-man-utd-referee-130737000.html)
- ESPN, 23 November 2026: [both managers on the incident](https://www.espn.com/soccer/story/_/id/50572590/man-united-leny-yoro-red-card-liverpool-premier-league)
- Premier League: [the fastest speed recorded](https://www.premierleague.com/en/news/3884168), 37.38 km/h

## How this was made

The measuring and modelling code was written with Claude, Anthropic's AI model, working to the repository
owner's brief. A second, independent pass recomputed the race from the tracks with its own code; what it changed
is listed above. The video's narration is read by a synthetic voice from ElevenLabs. If you find a mistake, open
an issue.

## Licence

- The code is under the MIT licence: see [LICENSE](LICENSE).
- The data in `data/`, `schade/data/` and `liverpool-sunderland/data/`, and the text of this file, of `METHOD.md`,
  of `schade/README.md`, of `liverpool-sunderland/README.md`, of `city-proof/README.md` and of
  `city-redactions/README.md`, are under
  [Creative Commons Attribution 4.0 International](https://creativecommons.org/licenses/by/4.0/) (CC BY 4.0).
  You may copy, change and republish them, also commercially, if you credit the author named in
  [LICENSE](LICENSE), link to this repository and say if you changed them.

Neither licence covers the match footage, which is not in this repository, or the words quoted from the Laws of
the Game and from the reports listed under Sources.
