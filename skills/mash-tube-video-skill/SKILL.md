---
name: mash-tube-video-skill
description: Make a karaoke or music video from a song, with word-timed subtitles, Bangla first, or write a ready Suno / Mozart AI prompt from any song or link. Use for "/mash-tube-video-skill", "make a karaoke video", "make .srt for my Bangla song", "same scale, loy, taal as this YouTube link", "lyric video from my mp3", "Shorts from my song", "YouTube thumbnail for my song", "what is the Suno prompt for this song", "find the instruments, loy, taal and singing style of this video", in Bangla, Hindi, English or other languages. Reads a reference link or file (loy/BPM, taal, scale, captions, look), gives the user's song the same feel, writes .srt/.vtt/.lrc, draws scenes from the lyrics and exports MP4.
---

# MASH Tube Video Skill

Two jobs: (A) song + lyrics + reference link in, finished karaoke video out. (B) song or link in, ready music prompt out, see "Music prompt". Everything runs on the machine you are on. `S` below is this folder's `scripts/`.

## Ask first, once
Before the first video for a user, ask: **"Do you have a channel logo and a channel name?"** Use only that user's own logo: `--logo THEIR.png --brand "THEIR NAME"` with `story`. Its flat background is taken away and it is kept as `P/logo.png`. No logo: only the name is shown. No name either: `--brand ""`. Never use one creator's logo or name in another creator's video, and never put a user's logo into this skill or a public repo's skill folder.

## Before the first run
`python S/mashtube.py doctor`, then install what it lists: `pip install -r requirements.txt`, ffmpeg, rubberband-cli, Chrome or `python -m playwright install chromium`. `python S/mashtube.py setup` downloads the models (about 1 GB, once). Tell the user the size before downloading on their computer.

## What the user may give you
| They give | You do |
|---|---|
| Song + lyrics + link | the full run below |
| Song + lyrics | skip step 1, run `match` without `--ref` |
| Song only | `srt` without `--lyrics` writes a rough draft by ear, with many spelling mistakes in sung Bangla. Correct it yourself, show the user, then run again with `--lyrics` |
| Song + .srt | pass the .srt as `--lyrics`; its times are used |
| Link only | step 1, then report loy, taal, scale and look. Ask for their song |
| Artist and title, no lyrics | `lyrics --artist A --title T` tries free services. Lyrics belong to their writers: use them for timing the user's own video, never print them in full in chat |

## The run
1. **Reference.** `mashtube.py ref LINK -p P` gives `P/reference/ref.json`, captions if the video has any, and six stills. Look at the stills: lines on screen, colours, sweep. If the link will not open, follow `references/browser-probe.md`.
2. **Subtitles.** `mashtube.py srt SONG --lyrics L.txt -p P`. Read the report. The engine compares every line with the voice and corrects the order where the singer sings something else. Tell the user every change. "Weak lines" need a look; `--no-check` keeps the file order.
3. **Match.** `mashtube.py match SONG --ref P/reference/ref.json -p P`. It prints song, reference and measured result. Loy and scale of the result must agree with the reference, and the taal too when it was changed. **Use `--keep-taal` by default:** the song keeps its own style, taal and instruments, and only loy and scale move to the reference. Leave it out only when the user clearly asks for a new taal: then, if the families differ (6 beats against 8), the groove is rebuilt and a dholak-tabla layer is added.
   **Split the song first.** `mashtube.py setup --parts` (once), then `mashtube.py parts SONG -p P` makes six parts: main singer, backing vocals (soft voices behind the singer), chorus (the group singing out loud), music, bass, drums. After that "karaoke" means only the main singer is out: backing vocals and chorus stay. The strong voice model needs `pip install torch audio-separator` (about 15 minutes for a 4 minute song on 2 cores); without it a lighter model is used, say so. Tell the user at which seconds the group sings.
   **Let the user tune it.** After every match, and whenever the user wants to choose loy, taal or scale by ear: `mashtube.py tune -p P --ref P/reference/ref.json --title "..."` builds `P/tuner.html`, one file to send. The user opens it in Chrome or Edge, presses play, clicks a card (Loy 50 to 180, 26 taals, 24 scales), moves the slider of every part, hears the change at once, saves it, and downloads the mix or single parts as MP3, WAV, FLAC or OGG. They send back the text from "Copy for Claude" or `choice.json`. On the user's own computer `--serve` saves straight into the project.
   **Use the saved choice.** Put it in `P/choice.json`, then `mashtube.py match SONG --choice P/choice.json -p P`, and go on with step 4. The choice beats the reference.
   The song stays private: never put `tuner.html` in a public repo, the whole song is inside it.
4. **Storyboard.** `mashtube.py story -p P --title "..."`. Open `P/storyboard.json` and improve it: read the lyrics, understand the story, choose the scene, mood (`morning day dusk night`), `size` (`wide medium close`, one `hero`) and order for each shot. `references/scenes.md` lists the scenes and how to draw a new one. `--images FOLDER` mixes in the user's own pictures.
5. **Characters.** `mashtube.py pictures -p P [--style-image USER.jpg]` writes `P/pictures_to_make.md`: one ready prompt for every scene the video needs. The only look is grown-up, semi-realistic digital painting (warm Bangla village, saree, moonlight, like `scenes/pack/`). **Drawn figures are removed from the skill: never draw people with code.** Without own pictures the built-in set in `scenes/pack/` is used.
   - Make the pictures with the image maker the user prefers. All in one chat or with one fixed character text, so faces stay the same. If the user gave a style picture, attach it as style only, never copy the person in it.
   - Save each as `P/pictures/SCENE.jpg`. `render` turns them into living pictures with calm cinema motion: one slow push-in per shot (never a zoom-out, never a pulse on the beat), a little depth, breathing and blinking, crisp rebuilt background, 1.2 s dissolves between shots, soft fireflies, birds or rain. No sway, nod, bob, wind warp or fast wipes: they tire the eyes.
   - **House rule: never sindoor.** No character ever has sindoor (red vermilion in the hair parting), in pictures, drawings or prompts. Every picture prompt ends with the "never" line from `scenes/pictures.json`. Zoom in on the hair of every finished picture; if there is any red in the parting, have it redone before using it.
   - Look at a still of every scene. If part of a person is cut away (a flower in the hand, swing ropes, dark cloth), or the background was cut out with them, add `P/pictures/helpers.json`, see `references/scenes.md`.
   - A little red left in a parting can also be recoloured to plain skin brown instead of making the picture again.
   - Missing scenes borrow the closest finished picture. 12 to 20 pictures make a full song feel rich. Change the characters in `scenes/pictures.json`.
   - Using the user's own account for an image maker, or many downloads, needs their yes first. If a site shows a bot check, stop and use another tool.
6. **Look.** `mashtube.py stills -p P --at 5,60,120` and view them: right scene for the line, faces clear of the lyrics, nothing cut off. `--tall` shows the phone shape. `--look warm|cool|rose|film` gives the whole video one colour mood; leave it out unless asked. Then `mashtube.py check -p P`: fix every `FIX` line, judge every `LOOK` line.
7. **Render.** `mashtube.py render -p P` gives the karaoke version (main singer out) and the sing-along version, 1920x1080, -14 LUFS, subtitles inside, and checks both files. On two CPU cores the filming takes five to seven times the length of the song: start it in the background, read the log after two minutes, then wait. Every scene is drawn once before filming starts, and finished pieces are kept: if it stops, run the same command again and it goes on.
8. **For every platform.** `mashtube.py shorts -p P` films the strongest minute as 1080x1920 (`--part 57,110` to choose it, `--length 30`). `mashtube.py pack -p P --title "File name"` makes `P/upload`: cover 1280x720, YouTube title, chapters, tags, subtitles (`--at 62` picks the moment for the cover). Look at the cover before sending it.
9. **Last check.** `mashtube.py check -p P` again, open the contact sheets `check - *.jpg`, and watch ten seconds of the first chorus against the sound.

## Lyrics on screen: house style
- **Never a box, panel, pill or bar behind the lyrics.** They sit straight on the picture.
- Three lines at a time: the active line large, filling with gold word by word; under it the next line; under that the line after, small and dim, waiting for its place. A line that has been sung leaves at once, it never stays above.
- They are readable because of size (132 px, shrinks only when a line is too long), a thin dark edge, a soft shadow, and the lower part of the picture getting a little darker, more on bright pictures. `check` measures this.
- A small gold dot hops over the word being sung.
- Four dots count in before the first line of each part. In music breaks the lyrics are gone and a small "♪ মিউজিক ♪" shows. Never write "বাজনা", it is old-fashioned.
- Top left: one column, all the same width: the channel logo, under it the first word of the channel name, under that the second word. 60% see-through, same corner in the wide and the phone shape, clear of the edges that phones cut off (`logoAlpha` in the storyboard changes it: 0.4 = 60% see-through). Never the song name there: it belongs only on the opening card and the cover. End: thanks, brand, like/share/subscribe.
- No sound bars and no time line. Only when the user asks for bars: `--bars` with `render`, `shorts`.
- All of it is in `scenes/lyrics.js`; `LOOKS` holds sizes and places for the wide and the tall shape.

`mashtube.py make SONG --lyrics L.txt --ref LINK --title "..." -p P` does everything except the character pictures. Use it for a quick draft; use the steps for a finished piece.

## Music prompt (Suno, Mozart AI and others)
`mashtube.py prompt LINK_OR_FILE -p P [--lang hi] [--theme "..."] [--lyrics L.txt]` listens and writes `P/music_prompt.md`: Styles box, Exclude box, Lyrics box with section tags, a one-box version, and the facts behind them (loy, taal, scale, instruments, style, mood, singer type, range, glide, vibrato, long notes).
1. Run it. If the link will not open, ask for the song file, or measure loy, taal and scale with the browser probe and say that instruments were not heard.
2. Improve it: search the web for the song's year, genre and known instruments, listen to what the user says, and put corrections in a JSON file: `{"instruments":["dotara"],"genre":["Bangla modern folk"],"mood":["longing"],"era":"early 2000s","singer":"powerful male tenor lead vocal","production":"warm live band mix"}`. Run again with `--facts that.json`.
3. Show the user the prompt boxes in full, ready to copy, then a short table: what was measured, what is a guess.
4. Never put an artist name, song title or somebody else's lyrics into the prompt. Describe the sound. The result is a new song in that feel, not a copy.
5. Suno limits: Styles 1000 characters (200 on v4 and older). Say when limits may have changed.

## Look and motion (house style)
- Every picture gets a deep, rich cinema colour by itself (`rich` and `light_on` in `living.py`): full colours, deep shadows, pale skies turned to gold, a darker background with one soft light on the people. Never flat, never pale, no bright background. Do not brighten or wash out pictures afterwards.
- Directed, not decorated: slow steady camera, gentle dissolves, nothing sudden. Check with `stills` and a frame-to-frame change test (no spikes outside dissolves).
- New picture sets: same semi-realistic style, bare hair parting (recolour any red in the parting before use).

## Say it honestly
- You cannot hear. Instruments and singer come from a sound classifier; low scores are guesses.
- Report what was measured (BPM, taal pulse, scale, timing error) and ask the user to listen to the first chorus.
- A scale move above 3 semitones or a changed taal can colour the voice. Say so.
- Taal detection separates the 6-beat family (dadra) from the 8-beat family (keherwa). For jhaptal, rupak, teentaal and others say so and set it by ear with the user.
- The reference is only measured. Never copy its audio, pictures, logo or lyrics into the user's video.
- The user needs the right to use the song they upload. Say it once when it is someone else's song.

## Where the ideas come from
`references/openmontage.md` lists what was learned from OpenMontage and what was left out on purpose.
