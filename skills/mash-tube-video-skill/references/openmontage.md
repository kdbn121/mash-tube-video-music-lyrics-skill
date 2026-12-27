# What was learned from OpenMontage

[OpenMontage](https://github.com/OpenMontageInc/OpenMontage) is a large video studio for agents, licence AGPL-3.0. This skill is MIT, so **no code, text or preset from it is in here**. The ideas below were rebuilt from scratch for music videos.

## Used
| Idea there | Here |
|---|---|
| Lyric overlay without a panel, short fades, no two lines stacked | `scenes/lyrics.js`: three lines on the picture, the active one lit, two waiting |
| Slideshow risk and variation checks | `check.py plan`: same scene twice, three equal shot sizes, a scene used too often, shots that stay too long |
| Shot size, camera movement, hero frame | `size` in the storyboard: wide, medium, close, and one `hero` shot on the strongest line |
| Few kinds of transition, no flashy cuts | one kind only: a soft dissolve. Two short lines share one shot, so a shot lasts about five seconds |
| Reading speed, safe zones, text contrast | text size shrinks to fit, 21 characters a second limit, contrast measured on the real picture, phone layout keeps clear of the buttons |
| Reviewer: every problem needs a fix | each line of `check` ends with what to do; `FIX` stops the render, `LOOK` is advice |
| Visual check of the finished file | black picture, frozen picture, silence, sound length, loudness, peak, contact sheet |
| Loudest part finder | `shorts` picks the strongest minute, in whole lines |
| Size profiles per platform | 1920x1080, and 1080x1920 for Shorts, Reels, TikTok |
| Follow the face when reframing | faces are already known from the pictures, so the phone version centres on them |
| Export bundle with metadata and chapters | `pack`: cover, title, chapters, tags, subtitles, upload reminders |
| Colour looks | `--look warm cool rose film` |
| Plan, look, then render | stills and `check` come before the long render |

## Left out, and why
- Paid video, picture, voice and 3D services (about 90 of its tools): they cost money per use, and this skill must run free and private.
- HyperFrames: a heavy extra install. The canvas engine here already draws every karaoke frame. Remotion is used only for the ready shots (`mashtube.py shot`), and only when one is wanted.
- Talking heads, avatars, lip-sync, dubbing, screen recording, podcast clips, data charts, stock footage search: not music videos.
- Speech-to-text by Whisper: the engine here times sung Bangla better, because it lines up the known lyrics with the voice.
- Approval at every stage: the user is asked where taste matters (lyrics, tuning, look), not at each step.
