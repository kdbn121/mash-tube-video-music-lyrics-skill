# Scenes

A shot in `storyboard.json`: `{"scene":"swing","start":57.3,"end":59.8,"mood":"day","v":1}`. `v` changes sari colour, side and crowd so a repeat looks new. `size` = `wide`, `medium`, `close` or `hero` (slow push-in, once per song). `turn` = open with flowers.

| Scene | Shows | Typical words |
|---|---|---|
| title | river, boat, kash grass | opening |
| river | boatman, huts, birds | নদী নৌকা মাঝি |
| swing | girl on a flower swing, in time with the loy | দোল |
| comb | red comb and hair bun | চিরুনি |
| haat | village market, man with a gift | হাট মেলা |
| maan | couple, sulk melts into hearts | মান প্রেম |
| khopa, ribbon, dopati | bun with flowers, red ribbon, flower garden | খোঁপা ফিতা ফুল |
| dalim, bird | pomegranate flowers and bees, cuckoo singing | ডালিম পাখি |
| anklet, gold, nolok, churi | feet and anklets, jewellery, nose ring, glass bangles | মল গয়না নোলক চুড়ি |
| moon, lonely | moon and stars, man alone in a boat in rain | চাঁদ একা বিরহ |
| smile, sit | sulk turns to smile, couple by the river | হাসো বসো |
| dance | girls dancing under lanterns | নাচ, music breaks |
| image | an extra picture with a slow camera (`"image":"file:///..."`) | anything |

Words are linked to scenes in `scenes/words.json`.

## Draw a new scene
Add a function to `SC` in `scenes/scenes.js`: `name(t,u,D){ ... }`. `t` = seconds of the film, `u` = 0 to 1 through the shot, `D.b` = beats so far (use it so movement follows the loy), `D.mood`, `D.v`, `D.l` = seconds into the shot. The stage is 1920x1080; lyrics lie on y 640 to 1010, so keep faces above y 620. Reuse `kit.js`: `sky hills treeline water hut banyan boat palm lantern flower bird bee bustF bustM sitGirl standGirl standMan backHead sparkles petals hearts`. Then add its words to `words.json` and check with `mashtube.py stills`.
No character ever wears sindoor. Draw original people and places only, no film characters, logos or real people.

## Help the cut-out: `pictures/helpers.json`
Only for pictures where the stills show a fault. Points on a 960x540 grid. Delete `pictures/_ready/SCENE*` after a change.
```json
{"swing":{"strokes":[[24,[[272,28],[281,280],[286,372]]]]},
 "dopati":{"add":[[[530,262],[588,262],[570,345]]]},
 "haat":{"only":[[425,100],[550,95],[640,260],[560,540],[320,540]]}}
```
`strokes` = line width and points, `add` = an area: always part of the person. `only` = a rough outline around the person, for when the background gets cut out too.
