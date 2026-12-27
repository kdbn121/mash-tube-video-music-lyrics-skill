# When the track has no lead singer

A karaoke mp3 has nothing to hear, and an .srt from the internet is often made for another recording. Three signs: the .srt ends minutes before the song does, `time` hears almost no words, or the first line does not start on a beat.

1. **Find the recording it comes from.** Read the file name, then compare lengths. The same song has many versions: the right one differs by a few seconds, not minutes.
2. **Measure it, copy nothing.** Open that recording in the user's own browser. Read the start of each line from its captions if it has them, and play it once while a small script notes loudness and tone changes. Keep only numbers. No sound or picture is saved.
3. **Find the shift.** Compare the rhythm of both tracks at ten places or more. One constant shift: subtract it from every time. A shift that grows means another tempo: use two fixed points and scale between them. Jumps mean another arrangement: do each part on its own.
4. **Set word starts** where the voice really begins a new sound near the caption time. Automatic captions often place a long held word near its end: trust the sound, not the caption. Lines that return in each chorus have the same inner rhythm, use the clearest one for all.
5. **Know your own error.** A long measuring window reads early (about 0.08 s with 2048 samples at 16 kHz). Test it once with a sound whose times you know, then correct every word.
6. **Check inside the user's own file.** Backing singers often stay in a karaoke track. Split the voice, compare their starts with your words. Good is 0 to 0.08 s early: singers need to see the word just before they sing it.

Write the result as an .srt with one line of the song per cue and give it as `--lyrics`: its times are kept. For exact word times use `mash-tube-font-doldoldolini-style` with a times file, one line of the song per row:

```
word word word | 12.40 12.95 13.60 e15.20
word word | 16.10 17.00 e18.40
```

One start for each word, `e` closes the line. A word that ends before the next begins gets its own `e`: `12.40 e12.80 13.60`.

Tell the user which recording you measured, every line you added or changed, and the measured error.
