# The director's guide

`movie new` gives an empty plan with exact times. You fill `P/movie/movie.json`. The engine cannot understand a song, you can: this file is how.

## 1. Understand first, picture later
Read all lines three times before writing anything.
1. **Who speaks, to whom, when, where?** Bangla hides it in the verb and in তুমি / তুই / আপনি. Say it out loud in one sentence.
2. **Line by line, `means`:** what is really said, in plain words. Explain idioms, not words: "বুক ফাটে তবু মুখ ফোটে না" is a love that stays silent, not a chest that breaks. River, boat, bird, kohl, monsoon nearly always stand for a person or a wait. `feels`: one or two words.
3. **The turn.** Which line changes the story? There the picture changes too: new light, new place, or someone arrives.
4. **The refrain** (`refrain` has the same number each time): same place, same act, but time has moved. First alone, then doubtful, then answered. Never the same picture twice.
5. Unsure what a line means? Ask the user. A wrong meaning ruins every picture after it.

An idea instead of lyrics: write the story first, then divide it: a quarter to meet the person and the wish, half for the obstacle, the turn near three quarters, a quiet last picture. No spoken lines: tell it with faces, hands and things. A voice can be laid over it with `--sound`.

## 2. The story block
`theme` one true sentence. `logline` who wants what, and what stands in the way. `want`, `obstacle`, `turn`, `ending`. `thread`: one small thing seen from start to end (a lamp, a letter, an anklet) that changes with the story. The thread is what makes a music video feel like a film.

## 3. The sample picture gives the look, never the people
Open `P/movie/style.jpg` and look. Write `style.words`: kind of picture (near-real, 3D animation, painting), skin and cloth rendering, main light, second light, depth of field, lens, colour, grain. Nothing about faces, clothes, objects or places from it. `check` refuses such words.
The sample is used only once, for the portraits and places. After that every shot is built on the new portraits, so nobody from the sample can walk into the film. **Compare each new portrait with the sample: if the face is alike, change the seed and make it again.**
No sample: `--look drama` (near-real short drama), `donghua` (3D animated cinema), `painting`, `film`.

## 4. Cast and places
At most three main people. For each: `id`, `name`, `sex`, `age` (a number), `look` (people, shape of the face, eyes, hair; **no skin tone**, the house look adds fair bright skin, a beautiful face and a slim build by itself), `clothes` (colour, cloth, how it is worn). These words go into every picture unchanged, so choose things that are easy to repeat: one colour for each person.
The user says "Bangladeshi people": write it in `look`, and dress and house them as in Bangladesh: cotton or jamdani saree with a full blouse, panjabi, lungi, gamcha; tin or thatched roofs, ghat, kash grass, rickshaw, tea stall, monsoon light. Not a mixture of countries.
House look, women and men, any country: `movie/house.json`. When the user asks for another skin tone or build, write it in `people_look` of this film.
Never sindoor. Grown-ups in every love story. Invented people only: no actor, singer or real private person.
Two to four places. Say what stands where and where the light comes from.

## 5. Shots
| Field | Write |
|---|---|
| `size` | `far wide medium close detail over`. Two alike in a row at most. Feeling: `close`. Two people: `over`, then the other face. Something small that matters: `detail` |
| `move` | `still in side up follow`. Half of the shots `still` |
| `action` | One visible thing that happens now, with eyes and hands. "She shelters the flame with her palm and looks past it at the dark water", not "she feels sad" |
| `motion` | What moves in five seconds: one small act, plus wind, water, cloth or light. One act only, the video model does not manage two |
| `cast` | Two people at most |
| `why` | How this shows the line. If you cannot write it, the shot is wrong |

What the popular story dramas do, and this engine follows: one strong face in a shot; over-the-shoulder pairs for two people; dark rooms, warm lamp in front so the face is bright, cool window behind; blurred background; rich cloth close to the lens; a cut when the feeling changes. Tall 9:16 with `--tall`.
Show, do not translate: "মন উড়ে যায়" can be a door left open and a curtain in the wind. A picture that only repeats the noun is weak.
Hands hold simple things. No crowds, no fights with contact, no writing, no mirrors: models fail there.

## 6. The order of work
1. `movie new`, write the story, `movie check` until no `FIX` is left.
2. **Show the user the story on one page** (logline, cast, one line for each shot) and wait for a yes. A changed story costs nothing now and hours later.
3. `movie jobs`. On the user's computer: `1 MAKE PICTURES.bat`. It downloads nothing, it lists missing models with their size. Ask before downloading.
4. `movie sheet`, look at every picture, and at `hair.jpg`: any red in a parting, even a thin line, means make it again. Same face, fair bright skin and a clearly lit face (dark or grey: make it again), right clothes, five fingers, plain hair parting, no writing, room for the lyrics. Bad ones: delete the file, change `seed` or `action`, run `movie jobs` and the maker again. Only missing ones are made.
5. **Show the user the sheet.**
6. Make ONE clip first: `python maker.py clips 3`. It tells how many seconds a clip takes on this computer: tell the user the time for the whole film before starting. `--fast` with `movie jobs` uses 4 steps instead of 20.
7. `2 MAKE CLIPS.bat`, for long songs overnight. It can be stopped and goes on.
8. `movie cut`. It adds the cinema grade by itself, do not grade again. Look at frames from every dissolve and listen to the first refrain. Karaoke: `story`, `stills`, `check`, `render` as always, the film is found by itself. A song that plays without words: `movie - with sound.mp4`.

An agent with a ComfyUI tool can send the `graph` part of each file in `P/movie/jobs` itself, after uploading the pictures named in `needs`.

## 7. Without a graphics card
`P/movie/to_make.md` has every prompt, which pictures to attach and the file name. Any website works, also the free daily credits of some video sites. The user signs in and makes them; free plans often add a watermark, and their terms decide about YouTube use, so check there. Never remove a watermark. With only the pictures, `movie cut` gives each one a slow camera.

## 8. Say it honestly
Free local models are behind the best paid ones: hands, fast action and talking mouths are weak, faces can drift a little. There is no lip-sync. Short calm shots hide most of it, that is why the rules above ask for them.
The user needs the right to the song. When a film with near-real people goes online, the AI label of the platform must be switched on.
