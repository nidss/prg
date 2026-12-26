# Prior Squad Online

Play:

* 2.5D - https://nidss.github.io/prg/classic.html
* 3D - https://nidss.github.io/prg/
* Unity - https://nidss.github.io/prg/unity/
* Unreal - https://nidss.github.io/prg/unreal/ (one town; needs a desktop browser with WebGPU)

## The 3D game

A 3D action RPG in the browser, in Thai and English, with ten towns, each with its own land, monsters, boss, gear and questions about one side of AI. Towns open by level and are reached through the portal in each town. A hero starts as a swordsman, fighter, witch, shadow, archer or plain newcomer, each with an outfit, a weapon, four skills and a trait of their own; anyone can wear and wield everything later. A Home Link, sold in every shop and dropped by monsters, takes a hero back to town. It is single-player; the characters marked BOT are simulated. Saves are kept in the browser, one entry each under `prior-squad-save:…`, apart from the 2.5D game: the game keeps one for every hero by itself, and the Save button (K) adds more or downloads one as a file. The opening screen lists them all.

The Unity version is for computers with a browser that has WebGL 2. Its project is in `unity/`, see `unity/README.md`; the built page is in `public/unity/` and is copied to the site as it is. Its saves are its own.

The game's Help panel (H) lists the controls. The page is `index.html`; `public/rpg.html` forwards the game's earlier address to it.

## Development

```bash
npm install
npm run dev
```

`npm run build` writes the site to `dist/`. Every push to `main` deploys it to GitHub Pages.

## Code

- `src/rpg/data.ts`: items, monsters, people, quests and the AI questions
- `src/rpg/towns.ts`: people, monsters, gear, stories and questions of the nine towns after Goldport; `data.ts` turns them into items, monsters and quests
- `src/rpg/lang.ts`: Thai or English. The choice is kept in the browser under `prior-squad-lang`; the first visit follows the browser's language.
- `src/rpg/th.ts`, `src/rpg/th-towns.ts`: all Thai text, in the same order as `data.ts` and `towns.ts`. New interface text goes through `tr('…')` and needs a line in `th.ts`; in development the console warns when one is missing.
- `src/rpg/jobs.ts`, `src/rpg/skills.ts`: the skills and trait of every class, and what each skill does when it is used
- `src/rpg/plans.ts`: the street plan of every town: squares, streets, water, walls, and where houses, stalls and people stand
- `src/rpg/zones.ts`: how each town's land looks: hills, water, colours, sky and plants
- `src/rpg/world.ts`: builds the land, what stands on it, collisions and path finding
- `src/rpg/game.ts`: movement, fighting, drops, quests
- `src/rpg/models.ts`: loads the models and moves them: mixes standing, walking and running by speed, lets people strike while they run, and adds leaning, looking and swaying hair
- `src/rpg/saves.ts`: saved games in the browser and as files; whatever is read is checked field by field
- `src/rpg/ui.ts`: everything drawn over the scene
- `src/rpg/cursors/`: the mouse cursors for the ground, monsters and people. Each `.svg` is also there as `.png` in 40 and 80 pixels, made with `sips -s format png`.
- `src/rpg/autoplay.dev.ts`: development only. In the browser console, `await (await autoplay()).play(600)` plays 600 seconds of the quest line, travel included, in a few real seconds and reports levels, deaths and finished quests.
- `src/rpg/tour.dev.ts`: development only. `await tour(['css', 'vb'], [[24, 17, 12, -3, 2, 52]])` shows towns side by side, each view given as camera position and target. `await cards()` takes the ten pictures for the travel map; run `node tools/cards.mjs` first, which saves them to `public/assets/rpg`.

All models are made by Python scripts in Blender 5.3:

```bash
B=/Applications/Blender.app/Contents/MacOS/Blender
$B -b --factory-startup -P tools/blender/hero.py
$B -b --factory-startup -P tools/blender/gear.py
$B -b --factory-startup -P tools/blender/nature.py
for m in slime raptor stego tyrant; do $B -b --factory-startup -P tools/blender/monsters.py -- $m; done
for m in crab wisp golem shroom serpent drone mammoth dragon; do $B -b --factory-startup -P tools/blender/beasts.py -- $m; done
for m in glitch bug chat popup virus bot server; do $B -b --factory-startup -P tools/blender/digital.py -- $m; done
for t in golang python java kotlin perl css php swift ruby vb; do $B -b --factory-startup -P tools/blender/towns.py -- $t; done
$B -b --factory-startup -P tools/blender/gear2.py
$B -b --factory-startup -P tools/blender/icons.py -- /tmp/icons
```

They write `public/models/*.glb` for the game and `tools/blender/files/*.blend` to open in Blender. Add `-- <folder>` (after the monster's name for monsters) to render previews there; `gear.py`, `gear2.py` and `icons.py` (outfits) render the icons used in `public/assets/rpg`. `towns.py` makes the plants and rocks of a town and `city.py` its buildings; `city.py -- <town> <folder>` only takes a picture of them. The people are made of `body.py` (bones, face, hair), `outfits.py` (clothes) and `hero.py` (movements); `sculpt.py` has the smooth shapes they are built from. The alpha of a vertex colour says how shiny the surface is: 1 for cloth, about 0.5 for hair, 0.15 for metal, 0 for a lamp that shines by itself. After changing a model, raise the `?v=` number in `models.ts`, so that browsers fetch it again.

## Prior Enhancement Squad, the 2.5D game

The earlier game, `classic.html`.

A 2.5D browser game about coding quests. Walk across a large world map, enter one of ten language towns, and beat each monster by sending a GitHub repository link. There are 82 quests: ten in Golang and eight in each other town.

### Controls

| Input | Action |
| --- | --- |
| WASD / arrow keys | Walk |
| Shift | Run |
| Click the ground, a place or the small map | Walk there by the shortest way |
| Drag | Look around |
| Scroll | Zoom |
| Enter | Enter a town or open a quest nearby (walking up to it does the same) |
| Esc | Close |
| M | Sound on or off |

### Limits

- There is no server. Sign-in is local, the password is not checked, sent or saved, and progress stays in the browser.
- The supervisor review is simulated. It checks that the link points at a repository and does not read the code.
- Leaderboard opponents are sample names.

### Maps

`tools/build_maps.py` lays out all eleven maps: coast, rivers, roads, bridges and scenery. Edit it and run `python tools/build_maps.py`, or `python tools/build_maps.py preview-folder java` for one map with a preview picture (needs numpy, opencv-python and pillow). It writes `src/data/maps/*.json` and `public/assets/*/land.webp`. Ground colours are in `src/data/palettes.json`, quests in `src/data/quests/`. `tools/draw_extra.py` draws the volcano, crystals and bare trees.

`tools/slice_map.py` and `tools/slice_ui.py` cut the sprites out of the original design renders in `tools/src/`, which are not part of this repository.
