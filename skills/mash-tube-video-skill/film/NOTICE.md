# Notice

`scripts/`, `guides/` and `assets/` come from [cinematic-skill](https://github.com/Moh4696/cinematic-skill) 1.0.1, commit bf43556, by exploraX, MIT License (`LICENSE-cinematic.txt`).

Changed here for the MASH house style:
- Bangla, Hindi and other joined scripts are shaped properly (HarfBuzz) and timed by their own letters. The original drew letter by letter and counted only a to z.
- The camera is calm: no handheld wobble, no shake. `film.calm = False` brings them back, only when the user asks.
- Every built-in red (labels, string, pins, stamps, pen) is now one house colour, `HOUSE` in `engine.py`.
- Captions are `clean` by default: text straight on the picture, no box. `redbar` is now called `bar`.
- Text for the espeak voice is escaped, so "&" no longer breaks it.
