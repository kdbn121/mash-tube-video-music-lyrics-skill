---
name: mash-tube-video-skill
description: Make a karaoke or music video from a song, with word-timed subtitles, Bangla first. Use for "/mash-tube-video-skill", "make a karaoke video", "make .srt for my Bangla song", "same scale, loy, taal as this YouTube link", "lyric video from my mp3", in Bangla, Hindi, English or other languages. Reads a reference link or file (loy/BPM, taal, scale, captions, look), gives the user's song the same feel, writes .srt/.vtt/.lrc, draws scenes from the lyrics and exports MP4.
---

# MASH Tube Video Skill

Song + lyrics + reference link in, finished karaoke video out. Everything runs on the machine you are on. `S` below is this folder's `scripts/`.

## Before the first run
`python S/mashtube.py doctor`, then install what it lists: `pip install -r requirements.txt`, ffmpeg, rubberband-cli, Chrome or `python -m playwright install chromium`. `python S/mashtube.py setup` downloads two models (about 430 MB, once). Tell the user the size before downloading on their computer.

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
3. **Match.** `mashtube.py match SONG --ref P/reference/ref.json -p P`. It prints song, reference and measured result. All three numbers of the result must agree with the reference. If the taal families differ (6 beats against 8) the groove is rebuilt and a dholak-tabla layer is added; `--keep-taal` changes only scale and loy.
4. **Storyboard.** `mashtube.py story -p P --title "..."`. Open `P/storyboard.json` and improve it: read the lyrics, understand the story, choose the scene, mood (`morning day dusk night`) and order for each shot. `references/scenes.md` lists the scenes and how to draw a new one. `--images FOLDER` mixes in the user's own pictures.
5. **Look.** `mashtube.py stills -p P --at 5,60,120` and view them: readable lyrics, nothing cut off, right scene for the line. Fix, then
6. **Render.** `mashtube.py render -p P` gives the karaoke version (no singer) and the sing-along version, 1920x1080, -14 LUFS, subtitles inside. On two CPU cores the filming takes about twice the length of the song.

`mashtube.py make SONG --lyrics L.txt --ref LINK --title "..." -p P` does all six. Use it for a quick draft; use the steps for a finished piece.

## Say it honestly
- You cannot hear. Report what was measured (BPM, taal pulse, scale, timing error) and ask the user to listen to the first chorus.
- A scale move above 3 semitones or a changed taal can colour the voice. Offer the `--keep-taal` version as well.
- Taal detection separates the 6-beat family (dadra) from the 8-beat family (keherwa). For jhaptal, rupak, teentaal and others say so and set it by ear with the user.
- The reference is only measured. Never copy its audio, pictures, logo or lyrics into the user's video.
- The user needs the right to use the song they upload. Say it once when it is someone else's song.
