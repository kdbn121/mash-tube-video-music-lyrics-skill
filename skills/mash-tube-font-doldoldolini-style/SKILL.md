---
name: mash-tube-font-doldoldolini-style
description: "Karaoke and lyric videos in the Dol Dol style: painted modern couples as living animated pictures, a golden brush title (never glass or neon letters), three-line lyrics that fill with gold word by word, a calm thank-you ending. The cast is chosen new for every song from what the lyrics mean and feel. Use for /mash-tube-font-doldoldolini-style, 'Dol Dol style', 'dol dol doloni style', 'same style as Je Prem', 'use the same style with new characters', 'change the characters to fit the lyrics', 'karaoke video in my style', 'Dol Dol intro and outro', 'replace the opening and ending'. Bangla first, other languages work too. Gives MP4, .srt, .lrc and a thumbnail."
---

# MASH Tube Font: Dol Dol Dolini Style

One fixed look, a new cast for every song. The look is finished and approved: do not redesign it. Your work is to understand the lyrics, choose the people and places, and get every word on time. `S` is this folder's `scripts/`, `P` the project folder. `examples/style.jpg` shows the pictures, `examples/title.jpg` the opening and ending.

## What never changes
| Part | The style |
|---|---|
| Opening | The song's name in golden brush letters (Galada, cream to gold to orange, thin dark brown edge) straight on a quiet picture. Under it, small and white: কারাওকে, then loy, taal and scale, then who wrote words and tune. It fades in softly, 9 seconds at most, and is gone before the singing |
| Lyrics | Three lines, straight on the picture, never in a box. The active line is big and fills with gold word by word. The next two wait below it, small and dim. A sung line leaves at once. A small gold dot stays over the word being sung. Four dots count in |
| Music breaks | No lyrics, only a small "♪ মিউজিক ♪" |
| Corner | Channel logo, first word, second word of the channel name in one column, top left, 60% see-through. Never the song's name |
| Pictures | Semi-realistic painting with fine ink outlines. Night, dusk, dawn. Navy, teal and gold. They move like film: one slow push-in, a little depth, breathing, blinking, 1.2 second dissolves, soft stars, fireflies or rain |
| Ending | ধন্যবাদ in the same golden brush letters, the channel name, "লাইক • শেয়ার • সাবস্ক্রাইব". Only after the last word is sung |

**Never:** glass, crystal, chrome or neon letters, thick 3D letters, glowing outlines, a glass opening in front of the song, sound bars, boxes behind words, shaking, sudden zooms, people drawn by code.

## First time
`python S/doldol.py doctor`, install what is missing (`pip install -r requirements.txt`, ffmpeg, `python -m playwright install chromium`), then `setup` (280 MB once). `setup --voice` adds 700 MB and is only needed to time words by ear. Ask before downloading on the user's computer. Models are shared with `mash-tube-video-skill`.

Ask once, if you do not know it: the user's own channel logo and channel name. Never use one creator's logo or name in another's video.

## The run
1. **Start.** `doldol.py new P --song song.mp3 --title "..." --lyrics L.srt --credit "কথা ও সুর: ..." --logo LOGO.png --brand "NAME NAME"`. It measures loy, taal and scale. Look up who wrote the words and the tune, use a reliable source, and leave `--credit` out when you find none.
2. **Time every word.** `doldol.py time P`. With a singer in the song it listens and corrects the order. If it stops with "a karaoke track without a lead singer", read `references/timing.md`: an .srt made for another recording never fits, and guessing is not allowed.
3. **Understand, then cast.** Read all the lyrics. Write `P/plan.json` new, following `references/feelings.md`: what each part means, who these people are, where they are, what they feel. The cast in the sample file is only an example. When the user says "change the characters", this file is what changes, nothing else.
4. **Pictures.** `doldol.py prompts P` writes `P/pictures_to_make.md`. Make 12 to 18 with the image maker the user prefers, all in one chat so faces stay the same. If the free limit ends, make scenes from behind or far away with another tool: no face, no mismatch. Save as `P/pictures/NAME.jpg`. Using the user's own account needs their yes. If a site shows a bot check or a limit, stop there and use another tool.
5. **Look at every picture.** Same faces, right hands, face clearly lit, no letters in it. Zoom in on the hair: any red in the parting, make it again.
6. **Storyboard.** `doldol.py story P`, then improve `P/shots.txt`: the picture belongs to the meaning of its line, no picture twice in a row, 6 to 8 seconds each, wide and close in turn, faces clear of the lyrics.
7. **Look.** `doldol.py look P --at 5,60,120,...` with one time per picture, the opening and the ending. Open `P/look.jpg`. If a face is under the words, use `wide` or a picture with more room below. `doldol.py check P` must show no FIX line.
8. **Film.** `doldol.py film P`. Five to seven times the length of the song on two cores: start it in the background, it goes on where it stopped. Then `film P --short` for phones and `cover P --at SECONDS` for the thumbnail: choose a moment with both faces.
9. **Before you hand it over:** open `P/check.jpg`, compare three word starts with the sound, read title and credit letter by letter.

**Small change later?** `doldol.py redo P --only 0,12 --only 340,365` films only those seconds and joins them in. Use it for a new title, credit or ending.

## Say it honestly
- You cannot hear. Say how the times were measured, and ask the user to sing along with the first chorus.
- Name every word you changed in the lyrics and why.
- Someone else's recording can be claimed or blocked on YouTube. Say it once and suggest a private upload first.
- Never print full lyrics in chat, and never put a song, its lyrics or its film into a public repo.

## With the other MASH skills
`mash-tube-video-skill` changes loy, taal or scale, splits a song into parts and writes Suno prompts: do that first, then use its `karaoke.wav` as the song here. `mash-tube-glass-effect-promo` is for repos, apps and websites, not for songs.
