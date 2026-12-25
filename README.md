<div align="center">

# MASH Tube Video Skill

**Your Bangla song goes in. A finished karaoke video comes out.**
গান দিন, লিরিক্স দিন, একটা ইউটিউব লিংক দিন। কারাওকে ভিডিও নিন।

![A finished sing-along video: semi-realistic village pictures with a slow cinema camera, Bangla words lighting up as they are sung](docs/media/scenes.webp)

[Watch the full explainer (72 s)](docs/promo.mp4) · [Install](#install) · [Use](#use) · [How it works](#how-it-works)

</div>

<!-- space:start -->
## Step inside

https://github.com/user-attachments/assets/74db51fb-3e48-47ca-881c-a8fd3ff7d597

Turn the sound on. 24 seconds. [Download it in full size](https://github.com/kdbn121/mash-tube-video-music-lyrics-skill/raw/main/docs/media/space.mp4).

| | |
|---|---|
| ![A song as a wave of golden light over a dark sea](docs/media/space-1.webp) | ![A flight through a tunnel of light to the Bangla word for song](docs/media/space-2.webp) |
| **1. Your song**<br>Give it the song, and the lyrics if you have them. | **2. It dives into the beat**<br>It finds the loy, the taal and the scale, and where each word falls. |
| ![The real tuner floats in space](docs/media/space-3.webp) | ![Two lines of Bangla turn gold from left to right](docs/media/space-4.webp) |
| **3. Tune every part**<br>Turn the singer, drums or bass up and down by ear. | **4. Each word lights up**<br>The words fill with colour as they are sung. |

The light shapes are drawn. The floating screen is the real one, with real clicks.

<!-- space:end -->

## Watch it

[![Watch the 72 second explainer](docs/promo-poster.jpg)](docs/promo.mp4)

72 seconds, with sound: click the picture. [Download it in full size](https://github.com/kdbn121/mash-tube-video-music-lyrics-skill/raw/main/docs/promo.mp4).

## What comes out

![A finished karaoke video, with the words filling with colour as they are sung](docs/media/karaoke.webp)

`/mash-tube-video-skill` is a skill for Claude Code and other agents that read `SKILL.md`. It also works as a plain command line tool.

| You give | You get |
|---|---|
| A song (`.mp3`, `.wav`, `.m4a`) | Karaoke MP4 without the singer, and a sing-along MP4 with the singer, 1920x1080 |
| Lyrics (`.txt`, `.srt`). No lyrics? It writes a rough draft by ear for you to correct | `.srt`, `.vtt` and word-timed `.lrc` |
| A reference link or file | The same loy (BPM), taal and scale on your song |
| Nothing more | A 1080x1920 short of the strongest minute, a YouTube cover, title, chapters and tags |

## Lyrics straight on the picture

![Lyrics on the picture: the active line is large and fills with gold, two more lines wait below](docs/lyrics.jpg)

No box, no panel. Three lines at a time: the active one large and filling with gold word by word, the next one under it, and the one after that waiting for its place. The picture darkens a little under bright scenes, and `check` measures that every line can be read.

## One song, every screen

| Phone version, 1080x1920 | YouTube cover, 1280x720 |
|---|---|
| ![The strongest minute of the song in the phone shape](docs/media/short.webp) | ![A cover with the song title over a happy couple by the river](docs/cover.jpg) |

## What it does well

- **Bangla first.** Reads and writes Bangla script, keeps conjuncts whole, times every word. The speech model covers 1600+ languages, so Hindi, English and others use the same engine.
- **Checks the lyrics against the voice.** Singers repeat, skip and swap verses. The engine scores every line in every slot and corrects the order.
- **Scale, loy and taal.** Measures the reference, moves your song to it, then measures again and prints both. With `--keep-taal` your song keeps its own style and only the speed and scale move.
- **Scenes from your words.** দোল brings a swing, হাট a village market, চাঁদ a moonlit river. 20 scenes, cut on the beat.
- **Living pictures, cinema calm.** Semi-realistic character pictures in your own style (a built-in set is included). One slow camera push per shot, soft dissolves, people breathe and blink, rich deep colour, a darker background and one soft light on the people. No shaking, no sudden zooms, and no code-drawn figures. It writes the picture prompts for you.
- **Suno and Mozart AI prompts.** Point it at a song or link: it finds loy, taal, scale, instruments, style and singing style, and writes a prompt you can paste.
- **Directed, not a slide show.** Wide, medium and close shots, one hero moment on the strongest line, calm shots of about five seconds.
- **Checks its own work.** Before filming: variety, reading speed, contrast. After: black or frozen picture, silence, loudness, sound length. Every problem comes with its fix. A render that is stopped goes on where it was.
- **Ready for every screen.** `shorts` films the best minute in the phone shape with the faces in the middle. `pack` makes the cover and the upload text.
- **Private and free.** Runs on your computer. No accounts, no fees per video.

## Every word lands on the voice

![Bangla words dropping into place under the sound wave](docs/media/timing.webp)

## Tune it by ear

https://github.com/user-attachments/assets/2b6ec490-04ab-45f8-8d47-85ae1d8b82cf

53 seconds, no sound. It is the real tuner, with a song made by `demo/make_song.py`. [Download it in full size](https://github.com/kdbn121/mash-tube-video-music-lyrics-skill/raw/main/docs/media/tuner-film.mp4).

| Turn any part up, down or off | Change taal, loy and scale while it plays |
|---|---|
| ![The singer is taken out, then the bass plays alone](docs/media/mixer.webp) | ![Khemta is picked from the list and the bols change on the beat](docs/media/taal.webp) |

`python scripts/mashtube.py tune -p my_project --ref ref.json --title "My song"` makes one page with your song in it. Open it in Chrome or Edge, press play, click a card and pick from the list. The song changes while it plays.

- **Loy:** 50 to 180 beats a minute.
- **Taal:** 26, with bols: popular, classical, Rabindrik and rare. "Fits" taals only add tabla. The others also reshape the beat of the song.
- **Scale:** all 24 names, in a higher or lower voice.
- **Every part on its own slider:** main singer, backing vocals, chorus, music, bass, drums, and the added tabla. Silence one, or hear only one. "Karaoke" takes out the main singer and keeps the backing vocals and the chorus.
- **Download** the mix, one part, or all parts in a ZIP, as MP3 (320k or small), WAV (16 or 24 bit), FLAC or OGG.
- Repeat a part, compare with the original, save as many choices as you like.

Split the song first with `setup --parts` (once) and `parts SONG -p my_project`. For the cleanest voice split run `pip install torch audio-separator` before the setup.

Then `match SONG --choice choice.json` makes the final song, on the same beat as the page (within about 10 ms, measured).

## Measured on a real song

`Dol Dol Doloni`, 4:23, with a karaoke track as reference:

| | Song before | Matched to the reference | Final video, own choice |
|---|---|---|---|
| Loy | 111.0 BPM | 96.1 BPM (reference 96.1) | **107.0 BPM** |
| Taal | dadra (6) | dadra, kept with `--keep-taal` (reference keherwa) | **dadra** |
| Scale | D minor | F# minor (reference F# minor) | **C# minor** |

57 lines in the file, 56 sung. The engine found that the singer sang a different verse at 4:00 and corrected three lines. When a converted voice was timed again from scratch, 90% of the 227 words landed within 20 ms of the subtitles.

## Install

**Claude Code**
```
/plugin marketplace add kdbn121/mash-tube-video-music-lyrics-skill
/plugin install mash-tube-video-skill@mashwood-tube
```

**Tools it needs** (once)
```
pip install -r requirements.txt
python skills/mash-tube-video-skill/scripts/mashtube.py setup
python skills/mash-tube-video-skill/scripts/mashtube.py doctor
```
Also: [ffmpeg](https://ffmpeg.org), [rubberband](https://breakfastquay.com/rubberband/) (`apt install rubberband-cli`, `brew install rubberband`, or the Windows download, with its folder on PATH) and Chrome or Edge. `setup` downloads the models, about 1 GB.

## Use

Ask your agent:
```
/mash-tube-video-skill make a karaoke video from my song.mp3 and lyrics.txt,
same scale, loy and taal as https://youtu.be/...
```
Or run it yourself:
```
python mashtube.py make song.mp3 --lyrics lyrics.txt --ref LINK --title "দোল দোল দুলুনি" -p my_video
```
Step by step: `ref`, `srt`, `parts`, `tune`, `match`, `story`, `pictures`, `stills`, `check`, `render`, `shorts`, `pack`. Run `mashtube.py --help`.

**Get a music prompt**
```
/mash-tube-video-skill find out the suno.ai prompt to create similar music to LINK
python mashtube.py prompt song.mp3 -p my_song
```
You get a Styles box, an Exclude box, a Lyrics box with section tags and a one-box version for Mozart AI. It describes the sound, and names no artist.

**Use your own characters**
```
python mashtube.py pictures -p my_video --style-image my_style.jpg
```
Make the listed pictures in any image maker, save them in `my_video/pictures`, then run `render`. People are cut out of the picture and move; `pictures/helpers.json` fixes a cut-out by hand when needed. Characters never wear sindoor.

| Option | What it does |
|---|---|
| `--keep-taal` | keep the song's own style and taal, change only scale and loy |
| `--images FOLDER` | mix your own pictures into the video |
| `--no-check` | keep the lyrics exactly as written |
| `--brand "NAME"` | your name in the corner |
| `--logo my.png` | your channel logo top left, its background is taken away |
| `--bars` | sound bars that move with the music (off unless you ask) |
| `--look warm` | one colour mood for the whole video: `warm cool rose film` |
| `--tall` | stills and check in the phone shape |

## How it works

```mermaid
flowchart LR
  A[Song] --> B[Split voice and music]
  L[Lyrics] --> C[Time every word]
  B --> C --> D[Check against the voice]
  R[Reference link] --> E[Measure loy, taal, scale]
  B --> F[Match scale and loy]
  E --> F --> G[Rebuild taal, mix, -14 LUFS]
  D --> H[Storyboard from the words]
  G --> I[Render MP4]
  H --> I
```

## Good to know

- Taal detection tells the 6-beat family (dadra) from the 8-beat family (keherwa). Jhaptal, rupak, teentaal and others need your ear.
- A big scale move or a changed taal can colour the voice. Try `--keep-taal` too and choose.
- Some networks block video links. `references/browser-probe.md` measures the reference in your own browser instead.
- Use songs and lyrics you have the right to use. The reference is only measured, nothing from it is copied into your video.

## Credits

- Live sound in the tuner: [Signalsmith Stretch](https://signalsmith-audio.co.uk/code/stretch), MIT. MP3 and OGG files: [wasm-media-encoders](https://github.com/arseneyr/wasm-media-encoders) (MIT) with LAME (LGPL) and libvorbis (BSD). Main singer split: Mel-Band RoFormer karaoke model by aufr33 and viperx, run through [audio-separator](https://github.com/nomadkaraoke/python-audio-separator); bass and drums: KUIELab MDX-Net. Taal bols checked against [geetabitan.com](https://www.geetabitan.com/taal/index.html) and [ragajunglism.org](https://ragajunglism.org/ragas/talas).

The code here is original. Ideas were studied in these projects, no code was copied: [OpenMontage](https://github.com/OpenMontageInc/OpenMontage) (quality checks, shot grammar, platform sizes; see [what was used and what was left out](skills/mash-tube-video-skill/references/openmontage.md)), [claude-video](https://github.com/bradautomates/claude-video), [video-shotcraft](https://github.com/Vincentwei1021/video-shotcraft), [hyperframes](https://github.com/heygen-com/hyperframes), [openmotion](https://github.com/nexu-io/openmotion), [lemo-opuscar](https://github.com/lemomo-ai/lemo-opuscar), [ffmpeg-skill](https://github.com/kajisho5/ffmpeg-skill), [better-lyrics](https://github.com/better-lyrics/better-lyrics), [Lyricify](https://github.com/WXRIW/Lyricify-App), [LyricsX](https://github.com/ddddxxx/LyricsX), [lyrics.ovh](https://github.com/NTag/lyrics.ovh), [faster-whisper](https://github.com/SYSTRAN/faster-whisper), [whisper.cpp](https://github.com/ggml-org/whisper.cpp), [Bunnys Caption](https://github.com/uday629/Bunnys-Caption-Plugin), [BanglaSongLyricsScraper](https://github.com/KhanShaheb34/BanglaSongLyricsScraper).

Downloaded by `setup`: [Omnilingual ASR](https://github.com/facebookresearch/omnilingual-asr) (Apache-2.0) in the [sherpa-onnx](https://github.com/k2-fsa/sherpa-onnx) build, the Kim Vocal 2 separation model from the [UVR](https://github.com/Anjok07/ultimatevocalremovergui) community, [CED](https://github.com/RicherMans/CED) audio tagging, [Depth Anything V2 Small](https://github.com/DepthAnything/Depth-Anything-V2), ISNet from [rembg](https://github.com/danielgatis/rembg) and [YuNet](https://github.com/opencv/opencv_zoo). Fonts: Baloo Da 2 and Galada (SIL OFL).

MIT licence. MASHWOOD CREATIONS.
