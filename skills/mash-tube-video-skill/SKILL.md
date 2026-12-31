---
name: mash-tube-video-skill
description: "Make karaoke and music videos from a song with word-timed subtitles, Bangla first; make AI movies with new characters and a real story from lyrics, an .srt or a prompt, in the look of a sample picture; write Suno / Mozart AI prompts; make narrated story films; add ready openings, titles and transitions. Use for /mash-tube-video-skill, 'make a karaoke video', '.srt for my Bangla song', 'same loy, taal, scale as this link', 'lyric video', 'Shorts from my song', 'Suno prompt for this song', 'AI movie', 'AI music video with Bangladeshi characters', 'story drama like this video', 'follow the style of my photo', 'movie from my prompt', 'cinematic video about', 'documentary about', 'explainer with voice', 'title animation', 'opening or outro', 'product promo with camera moves'. Free, on the user's own computer. Exports MP4, .srt, .lrc. Bangla, Hindi, English and others. The approved Dol Dol look with painted couples: mash-tube-font-doldoldolini-style. Glass style films, not for songs: mash-tube-glass-effect-promo."
---

# MASH Tube Video Skill

Five jobs. Pick by what the user wants:

| They want | Job | Go to |
|---|---|---|
| Karaoke, sing-along, lyric video, .srt | **A. Song video** | "The run" |
| A prompt for Suno, Mozart AI | **B. Music prompt** | "Music prompt" |
| A story told by a voice: documentary, explainer, biography, the story behind a song, a launch film | **C. Story film** | "Story film" |
| Real moving scenes with new people and a story, from lyrics, an .srt or an idea; "in the style of this picture"; "like this drama" | **E. AI movie** | "AI movie" |
| One opening, title, transition, ending, or a product promo built from camera moves | **D. Ready shots** | "Ready shots" |

They work together: E makes the moving background of A, C tells the story behind the song, `join` puts the pieces in one file. **The user wants the look of Dol Dol or Je Prem, or only "my style with new characters":** use `mash-tube-font-doldoldolini-style`, it does nothing else. Everything runs on the machine you are on. `S` below is this folder's `scripts/`.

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
| Song + .srt | pass the .srt as `--lyrics`; its times are used. First compare its last time with the length of the song: an .srt from another recording never fits, see `references/timing.md` |
| A karaoke track without a lead singer | nothing to hear in it: `references/timing.md` |
| Link only | step 1, then report loy, taal, scale and look. Ask for their song |
| Artist and title, no lyrics | `lyrics --artist A --title T` tries free services. Lyrics belong to their writers: use them for timing the user's own video, never print them in full in chat |

## The run
1. **Reference.** `mashtube.py ref LINK -p P` gives `P/reference/ref.json`, captions if the video has any, and six stills. Look at the stills: lines on screen, colours, sweep. If the link will not open, follow `references/browser-probe.md`.
2. **Subtitles.** First check the words: `mashtube.py bangla L.txt -p P` (see "Bangla spelling check"); `srt` also runs it and writes `P/bangla_check.txt`. Then `mashtube.py srt SONG --lyrics L.txt -p P`. Read the report. The engine compares every line with the voice and corrects the order where the singer sings something else. Tell the user every change. "Weak lines" need a look; `--no-check` keeps the file order.
3. **Match.** `mashtube.py match SONG --ref P/reference/ref.json -p P`. It prints song, reference and measured result. Loy and scale of the result must agree with the reference, and the taal too when it was changed. **Use `--keep-taal` by default:** the song keeps its own style, taal and instruments, and only loy and scale move to the reference. Leave it out only when the user clearly asks for a new taal: then, if the families differ (6 beats against 8), the groove is rebuilt and a dholak-tabla layer is added.
   **Split the song first.** `mashtube.py setup --parts` (once), then `mashtube.py parts SONG -p P` makes six parts: main singer, backing vocals (soft voices behind the singer), chorus (the group singing out loud), music, bass, drums. After that "karaoke" means only the main singer is out: backing vocals and chorus stay. The strong voice model needs `pip install torch audio-separator` (about 15 minutes for a 4 minute song on 2 cores); without it a lighter model is used, say so. Tell the user at which seconds the group sings.
   **Let the user tune it.** After every match, and whenever the user wants to choose loy, taal or scale by ear: `mashtube.py tune -p P --ref P/reference/ref.json --title "..."` builds `P/tuner.html`, one file to send. The user opens it in Chrome or Edge, presses play, clicks a card (Loy 50 to 180, 26 taals, 24 scales), moves the slider of every part, hears the change at once, saves it, and downloads the mix or single parts as MP3, WAV, FLAC or OGG. They send back the text from "Copy for Claude" or `choice.json`. On the user's own computer `--serve` saves straight into the project.
   **Use the saved choice.** Put it in `P/choice.json`, then `mashtube.py match SONG --choice P/choice.json -p P`, and go on with step 4. The choice beats the reference.
   The song stays private: never put `tuner.html` in a public repo, the whole song is inside it.
4. **Storyboard.** `mashtube.py story -p P --title "..."`. Open `P/storyboard.json` and improve it: read the lyrics, understand the story, choose the scene, mood (`morning day dusk night`), `size` (`wide medium close`, one `hero`) and order for each shot. `references/scenes.md` lists the scenes and how to draw a new one. `--images FOLDER` mixes in the user's own pictures.
5. **Characters.** `mashtube.py pictures -p P [--style-image USER.jpg]` writes `P/pictures_to_make.md`: one ready prompt for every scene the video needs. The only look is grown-up, semi-realistic digital painting (warm Bangla village, saree, moonlight, like `scenes/pack/`). **Drawn figures are removed from the skill: never draw people with code.** Without own pictures the built-in set in `scenes/pack/` is used.
   - Make the pictures with the image maker the user prefers. All in one chat or with one fixed character text, so faces stay the same. If the user gave a style picture, attach it as style only, never copy the person in it.
   - Save each as `P/pictures/SCENE.jpg`. `render` turns them into living pictures with calm cinema motion: one slow push-in per shot (never a zoom-out, never a pulse on the beat), a little depth, breathing and blinking, crisp rebuilt background, 1.2 s dissolves between shots, soft fireflies, birds or rain. No sway, nod, bob, wind warp or fast wipes: they tire the eyes.
   - **House look, for every made-up person, woman or man, from any country:** fair, bright, glowing skin, a beautiful well-proportioned face, a slim healthy build, the face clearly lit. It stays until the user asks for something else. Dark, grey or off-tone faces are made again. The colour of every film is a cinema grade like a Hollywood feature. Only for invented people: a real person's photo keeps its own skin and body.
   - **House rule: never sindoor.** No character ever has sindoor (red vermilion in the hair parting), in pictures, drawings or prompts. Every picture prompt ends with the "never" line from `scenes/pictures.json`. Zoom in on the hair of every finished picture; if there is any red in the parting, have it redone before using it.
   - Look at a still of every scene. If part of a person is cut away (a flower in the hand, swing ropes, dark cloth), or the background was cut out with them, add `P/pictures/helpers.json`, see `references/scenes.md`.
   - A little red left in a parting can also be recoloured to the skin colour beside it instead of making the picture again.
   - Missing scenes borrow the closest finished picture. 12 to 20 pictures make a full song feel rich. Change the characters in `scenes/pictures.json`.
   - Using the user's own account for an image maker, or many downloads, needs their yes first. If a site shows a bot check, stop and use another tool.
6. **Look.** `mashtube.py stills -p P --at 5,60,120` and view them: right scene for the line, faces clear of the lyrics, nothing cut off. `--tall` shows the phone shape. `--look warm|cool|rose|film` gives the whole video one colour mood; leave it out unless asked. Then `mashtube.py check -p P`: fix every `FIX` line, judge every `LOOK` line.
7. **Render.** `mashtube.py render -p P` gives the karaoke version (main singer out) and the sing-along version, 1920x1080, -14 LUFS, subtitles inside, and checks both files. On two CPU cores the filming takes five to seven times the length of the song: start it in the background, read the log after two minutes, then wait. Every scene is drawn once before filming starts, and finished pieces are kept: if it stops, run the same command again and it goes on.
8. **For every platform.** `mashtube.py shorts -p P` films the strongest minute as 1080x1920 (`--part 57,110` to choose it, `--length 30`). `mashtube.py pack -p P --title "File name"` makes `P/upload`: cover 1280x720, YouTube title, chapters, tags, subtitles (`--at 62` picks the moment for the cover). Look at the cover before sending it.
9. **Last check.** `mashtube.py check -p P` again, open the contact sheets `check - *.jpg`, and watch ten seconds of the first chorus against the sound.

## Bangla spelling check
`mashtube.py bangla FILE -p P [--repair]` reads .txt, .srt, .lrc or .vtt and checks every Bangla word. `check` runs it on `P/karaoke.srt` too. Levels:
- **FIX**: typing that is never right: hidden characters, a sign typed before its letter (`েক` for `কে`), two vowel signs, `াে` for `ো`, `অা` for `আ`, `|` or `৷` for the daari, an English letter inside a word, Assamese letters, old Bijoy font text. `--repair` writes `FILE (fixed).ext` with only these repaired; the times of an .srt stay as they are.
- **STYLE**: an older spelling where the standard one differs (বাড়ী > বাড়ি, সরকারী > সরকারি, ভালবাসা > ভালোবাসা), or, with a word bank, a common slip the dictionary spells otherwise (উজ্জল > উজ্জ্বল). Suggest it; a song may keep the old form if the user wants.
- **CHECK**: not in the dictionary, with the closest real words. Never change it on your own.
- **SONG**: a real word with a sung ending (পায়েতে, আপনজনা) or two words joined (নিত্যরাতে). Usually right in lyrics.
- **MIX**: sadhu forms (করিয়া, তাহার) in a chalito text or the other way round. **INFO**: repeated words, spaces, mixed digits.
Tell the user every FIX, STYLE and CHECK line, with the line number, and ask before changing a word. Names and village words they confirm go into `bangla_allow.txt` next to the lyrics, one per line. Dictionary: the Hunspell bn_BD word list (88 000 stems with endings) and the 50 000 most used words, downloaded once (12 MB) into `~/.mash/bangla` by `setup`, plus every private word bank in `~/.mash/bangla/banks/` (its headwords come first among the suggestions). Run it alone: `python S/bangla_check.py FILE [--fix OUT] [--style] [--poem] [--json OUT]`.
**Word bank from a dictionary the user owns:** `python S/bangla_dict.py build DICT.pdf --name adhunik` reads a scanned dictionary (two columns, Tesseract Bangla, two models must agree, pronunciation and word history left out) into `~/.mash/bangla/banks/adhunik.txt`; it goes on where it stopped. A ready list: `bangla_dict.py install WORDS.txt --name adhunik`. The owner keeps their banks in their own PRIVATE GitHub repo: `bangla_dict.py pull` copies them in (set MASH_WORD_BANK_REPO for another repo). Needs tesseract and poppler. A word list from a published dictionary belongs to its publisher: keep it on the user's computer, never in a repo.

## Lyrics on screen: house style
- **Never a box, panel, pill or bar behind the lyrics.** They sit straight on the picture.
- Three lines at a time: the active line large, filling with gold word by word; under it the next line; under that the line after, small and dim, waiting for its place. A line that has been sung leaves at once, it never stays above.
- They are readable because of size (132 px, shrinks only when a line is too long), a thin dark edge, a soft shadow, and the lower part of the picture getting a little darker, more on bright pictures. `check` measures this.
- A small gold dot hops over the word being sung. **The fill, the dot and the count-in are only for songs** (music video, karaoke). A drama, movie, short or micro video gets plain subtitles or none.
- Clips from Google Flow, day by day, and micro dramas in episodes: `mash-ai-micro-video-creator`.
- Four dots count in before the first line of each part. In music breaks the lyrics are gone and a small "♪ মিউজিক ♪" shows. Never write "বাজনা", it is old-fashioned.
- Top left: one column, all the same width: the channel logo, under it the first word of the channel name, under that the second word. 60% see-through, same corner in the wide and the phone shape, clear of the edges that phones cut off (`logoAlpha` in the storyboard changes it: 0.4 = 60% see-through). Never the song name there: it belongs only on the opening card and the cover.
- **Opening and ending are always the Dol Dol style:** the song's name in golden brush letters (Galada) straight on a quiet picture, under it কারাওকে, then loy, taal and scale, then the writer (`"credit"` in the storyboard). At the end ধন্যবাদ in the same letters, the channel name, like/share/subscribe, only after the last word. **Never glass, crystal, chrome, neon or thick 3D letters in a song video,** and no glass film in front of it: they break the look.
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

## AI movie
Lyrics, an .srt or an idea becomes a film with its own people and story, made on the user's own ComfyUI with free models (FLUX.2 klein 4B for pictures, Wan 2.2 5B for movement, both Apache 2.0). **Read `movie/guide.md` before the first one.** The understanding is your work, not the engine's.

1. `movie new -p P --lyrics song.srt --song song.mp3 --people "Bangladeshi" [--style sample.jpg | --look drama] [--tall]`, or `--idea "..." --length 60`. After a karaoke run `movie new -p P` takes the timed lyrics and the song by itself.
2. **Understand every line**, then fill `P/movie/movie.json`: meaning, feeling, story, cast, places, one action for each shot. `movie check` refuses lines without meaning, holes, thin people, words that describe someone from the sample, shake and flash, and sindoor.
3. Show the user the story in one page. Wait for a yes.
4. `movie jobs -p P [--fast]`, then `1 MAKE PICTURES.bat` on the user's computer. Models are 8 GB for pictures and 18 GB for movement: check the free space and ask before downloading. `movie sheet`: look at every picture, show it.
5. One test clip, tell the user the real time for the whole film, then `2 MAKE CLIPS.bat`.
6. `movie cut -p P`: exact song times, soft dissolves, colours matched. Then `story`, `check`, `render`: the karaoke words go over the film by themselves. A tall film (`--tall`) is used by `shorts`.

The house look (fair bright skin, beautiful faces, slim build, cinema grade colour) is in `movie/house.json` and goes into every prompt by itself; leave skin out of `look`. The sample picture gives light, colour and rendering only. The people are always new, and a portrait that looks like the person in the sample is made again. No graphics card: `P/movie/to_make.md` works with any website the user likes, and pictures alone get a slow camera. Higgsfield is not used (paid credits).

## Story film
One slow camera over one big board of photos, cards, maps and numbers. Everything appears on the word the voice says. All code, no paid service. Read `film/guides/workflow.md` before the first one, `story.md` for the script, `film.md` before writing the scene.

First time: `pip install -r film/requirements.txt`, `mashtube.py film check`. A free scratch voice needs espeak-ng on Windows and Linux.

1. `film new P`, then write `P/script.json`: short lines, one hero per line, numbers as words in `spoken`. Look up every fact and keep its source in `fact_notes`. 60 to 90 seconds is 150 to 230 words.
2. `film beats -p P`. Fix each warning. **The user approves `beats.md`.**
3. Pictures: `film pictures search|category|get` finds free archive photos with their licence. The user's own go to `P/assets/photos/`, listed in `photos.json`. Made people follow the character rules above.
4. `film voice -p P` (`--voice bn` for Bangla). It is only a robot voice for timing. The final voice: the user records, or any TTS they may use, saved as `P/audio/takes/NAME.wav`, then `film voice -p P --keep-takes`. The scene times itself again.
5. `film prep -p P`, then write `P/scene.py`. Ask for words, never seconds: `doc.W(4, "নব্বই")`. Bangla, Hindi and English all work. Other scripts need their font as `P/fonts/joined.ttf`.
6. `film look -p P --probe 2,5,9`: one still per line, look at all. **Show the user the opening.**
7. `film make -p P --size 1280x720` for a draft, then 1920x1080. A 21 second draft took two minutes on two cores. `--music` only with a track the user may use.
8. `film captions -p P`: `out/final - captions.mp4` and `out/final.srt`. Keep numbers and labels out of the bottom quarter, the captions sit there.

House rules here too: no shake or handheld wobble (`film.calm` stays on), no red as the accent, no box behind captions, no code-drawn people. Real photos get their credit (`credits.md` goes with the film). A made picture or a drawn document is never shown as real evidence.

## Ready shots
124 cards, 150 working shots: openings, titles, transitions, 3D camera moves, charts, endings. Needs Node.js; the first use installs Remotion (about 400 MB, tell the user). Remotion is free for one person and small teams, larger companies need its paid licence: say it once for company work.

1. `shot list [word]` shows the 81 calm ones. **Those are the house style.** `--all` adds the 43 strong ones (flash, shake, neon, hard hits): only when the user asks for that energy, never in a song video.
2. `shot read NAME`: read the whole card. The numbers in it are tested, keep them. Cards and guides are in Chinese: read them yourself and speak to the user in their language.
3. `shot new NAME -p P` puts the code in `P/shots`. In `src/demos` change every word, logo, colour and picture to the user's own. **The sample name "video-shotcraft", its logo and its screens must never stay in a finished video.** For Bangla load a Bangla font, for example `fonts/BalooDa2.ttf`.
4. `shot stills -p P --at 30,75`, look, then `shot film -p P`.
5. `join opening.mp4 "Song - Karaoke.mp4" -o "Song - final.mp4" --srt P/karaoke.srt` puts it in front and moves the subtitles by the same time. Do `check` before the join, and add the length of the opening to the chapter times of `pack`. For a song only when the user asks for another opening: the golden title is the rule.

Good with songs: `letterspace-materialize`, `marker-underline-title`, `paper-title-card` (opening), `gradient-transition`, `circle-match-iris` (transition), `outro-group-photo-launch` (ending), `type-rhythm-sync` part B (karaoke fill).

A whole product promo: read `shots/guides/pipeline.md`, or `guided-free-creation.md` when the user wants to decide along the way, and check it with `aesthetic-rules.md`: one idea per shot, hold a name at least one second, nothing on every beat. Real screens of the product, never drawn copies, private data hidden. Beat timing: `music-beat-sync.md`. Sound effects: `sfx-sourcing.md`. The ready Ink Press promo template and the shot workbench: `shot full` downloads them. A promo in glass: use `mash-tube-glass-effect-promo`.

## Look and motion (house style)
- Every picture gets a deep, rich cinema colour by itself (`rich` and `light_on` in `living.py`): full colours, deep shadows, pale skies turned to gold, a darker background with one soft light on the people. A picture that is a night scene already gets a gentler curve, so stars, city lights and light beams stay. Never flat, never pale, no bright background. Do not brighten or wash out pictures afterwards.
- Directed, not decorated: slow steady camera, gentle dissolves, nothing sudden. Check with `stills` and a frame-to-frame change test (no spikes outside dissolves).
- New picture sets: same semi-realistic style, bare hair parting (recolour any red in the parting before use).

## Say it honestly
- You cannot hear. Instruments and singer come from a sound classifier; low scores are guesses.
- Report what was measured (BPM, taal pulse, scale, timing error) and ask the user to listen to the first chorus.
- A scale move above 3 semitones or a changed taal can colour the voice. Say so.
- Taal detection separates the 6-beat family (dadra) from the 8-beat family (keherwa). For jhaptal, rupak, teentaal and others say so and set it by ear with the user.
- The reference is only measured. Never copy its audio, pictures, logo or lyrics into the user's video.
- The user needs the right to use the song they upload. Say it once when it is someone else's song.

## Licences
MIT. Some files in `film/`, `shots/`, `scenes/` and `fonts/` have their own open licences, with the texts and notices inside those folders. Never delete those files, and keep them when the skill is copied.
