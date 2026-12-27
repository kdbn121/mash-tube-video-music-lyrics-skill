# Browser probe

A karaoke track without a lead singer, or an .srt made for another recording: read `timing.md` first.

Use this when `mashtube.py ref LINK` cannot open the link (blocked network, bot check). Open the video in the user's browser (Claude in Chrome), run `scripts/probe.js` in the page, let the video play once (it is silent), then call `await mashProbeResult()`. Save the JSON it returns as `ref.json`.

- It measures the sound while it plays and keeps only numbers. No audio or video is saved.
- Turn YouTube autoplay off, or the next video mixes into the numbers. The probe also stops by itself when the address changes.
- Take three screenshots (start, a verse, a chorus) to see the look of the lyrics: how many lines, colours, sweep direction.
- Never try to get around a sign-in, an age check or a CAPTCHA. Ask the user.
