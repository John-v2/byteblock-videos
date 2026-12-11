# ByteBlock daily automation

Run once per day (scheduled task, ~3:41 AM America/New_York, after Windsor's daily
upload limit resets at midnight Pacific). Goal: exactly ONE YouTube Short goes up per day,
private with `publish_at` = today 4:00 PM America/New_York (YouTube makes it public then).

Channel: ByteBlock — YouTube account via Windsor.ai for Social Media connector
(connector `youtube`, account id `181852`, byteblockhqmain@gmail.com). Free Windsor plan = 1 upload/day.

## Steps

1. `TODAY` = today's date in America/New_York (YYYY-MM-DD).
2. Read `schedule.json`. If `posted` already has an entry with `date == TODAY`, stop: report "already posted today".
   Also load the Windsor tools (ToolSearch "windsor") and call `get_action_history` for `youtube`; if a successful
   `upload_video` happened today (ET) that is not in the log, add it to the log, push, and stop.
3. **Premade video?** If `schedule.json.premade[TODAY]` exists, upload it with `execute_action`
   (connector `youtube`, action `upload_video`, account `181852`, params = that object exactly). Go to step 6.
4. **Otherwise make a new video** (from `engine/`):
   - `./setup.sh` (installs Kokoro voice + model, ffmpeg).
   - Pick the first unchecked topic in `topics.md`. Choose a short lowercase `slug` (letters only).
   - Append a new entry to `engine/vids.py` following the style guide below and the 9 existing examples there.
   - `python3 gen.py plan SLUG` (warns `MISSING word` if an `on:` cue word isn't in the narration → fix it).
   - `python3 gen.py sheet SLUG`, then **look at** `out/sheet_SLUG.png` with Read. Fix overlaps, text running off
     screen, elements covering the caption zone, empty scenes. Re-run sheet until clean.
   - `python3 gen.py render SLUG` → `../videos/SLUG.mp4`. Check with ffprobe: 1080x1920, has audio, 25–60 s.
   - Mark the topic `[x]` with the slug in `topics.md`.
   - `git add -A && git commit -m "Add SLUG video" && git -c push.negotiate=true push origin main`.
   - Upload: `video_url` = `https://raw.githubusercontent.com/John-v2/byteblock-videos/main/videos/SLUG.mp4`,
     plus title/description/tags per the metadata rules below, `category_id` "28", `made_for_kids` false,
     `privacy_status` "private", `publish_at` "TODAYT16:00:00-05:00".
     If Windsor can't fetch the file right after the push, wait a minute and retry once.
5. If an upload fails (quota, auth, etc.), do NOT retry in a loop. Report the exact error and stop.
6. Append `{date, slug, title, video_id, publish_at}` to `schedule.json.posted`, commit, push.
7. Report in 1–2 lines: title, video URL, publish time.

## Video style guide (engine/vids.py)

- Vertical 1080x1920, blocky 2.5D characters, word-by-word captions (drawn automatically at y≈1590 — keep
  elements above y≈1300 except characters standing at gy 1400–1450).
- 5 scenes. Narration: one string per scene, ~12–20 words each, total ~22–28 s (voice runs at ~185 words per minute). Simple words, a hook in scene 1,
  a practical takeaway in scene 5. Spell acronyms with spaces so the voice reads letters ("A P I", "V P N").
- Elements: `ch()` characters (PLAYER = main guy, WAITER, HACKER, WORK, BLUE, PINK, DNSC), `bub()` speech bubble,
  `blk()` labelled 3D block (can move with `to=`), `pil()` label pill, `ico()` icons
  (wifi waves lock cloud db phone pin trash file robot key sat gear batt mag check cross chip laptop map),
  `arr()` arrow, `prop()` (house router server crate), `ring()`, `bar()` progress bar, `txt()`, `win()` browser window.
- Backgrounds: dusk library server sky space office lab cafe warehouse.
- Time each element with `t0='on:word'` (appears when that narration word is spoken) or seconds.
- Pills: keep text short (≤ ~24 chars) and width ≤ ~880 px. Don't stack more than ~4 things per scene.
- Add any new topic keywords to the `render.KEY.update({...})` set in gen.py so they caption in yellow.
- Content must be accurate, family-friendly and educational. No how-to for hacking/illegal stuff.

## Metadata rules (for growth)

- Title ≤ 70 chars: a curiosity hook phrased as the question people search, + one emoji + ` #shorts`.
  e.g. `What Is a VPN Really? 🔒 #shorts`
- Description: 1–2 plain sentences on what the viewer learns, blank line,
  `New tech explained every day. Subscribe for more! 🔔`, blank line, 3 topic hashtags + `#shorts #techexplained #learnonyoutube`.
- Tags: 6 topic-specific search phrases + `tech explained, how it works, technology, tech shorts, learn tech, computer science, explained simply, byteblock`.
