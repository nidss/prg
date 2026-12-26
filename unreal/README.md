# Prior Squad Quest in Unreal

A small trial with Unreal Engine 5.9: Goldport at the size of real people, a swordsman, five townspeople and one kind of monster, to see whether the look is worth a rewrite. The Unity version stays the main one.

- The land of the Unity version stands 1.6 times as large here, people are 1.8 m tall, and storeys, doors, windows and railings have their real measures.
- Everything in `PriorSquad/Raw` is made by four Blender scripts, `blender -b --factory-startup -P unreal/tools/<script>`, in this order. Add `-- folder` to `town.py` and `people.py`, or `-- golang folder` to `prepare.py`, to get pictures of the result.
  - `town.py` builds the houses, the academy, the walls and the street furniture.
  - `nature.py` takes trees, plants and stones from the nature kit.
  - `people.py` puts outfits, heads and hair together and makes the movements.
  - `prepare.py -- golang` lays out the land: where everything stands and where one can walk.
- The kits are by [Quaternius](https://quaternius.com) and free to use (CC0): Stylized Nature MegaKit, Modular Character Outfits - Fantasy and Universal Base Characters, each in its Standard version. The scripts look for them in `~/Desktop/prg`, or where `KIT` says.
- `tools/import.sh` brings `PriorSquad/Raw` into the project: models, patterns, materials and the level. `ONLY=materials tools/import.sh` redoes only the materials; `ONLY=people,town` those models too (also `nature`, `slime`).
- `tools/build.sh` builds the Mac app, `build/Mac/Prior Squad Quest.app`. It needs Unreal 5.9 and Xcode 26.1.1; set `UE` if Unreal is not in `/Users/Shared/Epic Games/UE_5.9`.
- `tools/web.sh` builds the web version, `build/web-Shipping/Wasm`; `tools/web.sh Development` keeps the log and the test switches. It needs the Web platform of Unreal 5.9 (Epic Games Launcher) and emsdk 6.0.10 in `~/emsdk-6.0.10`, or where `WASM_EMSDK_ROOT` says.
- `tools/pages.py` puts that build into `public/unreal` for the live site: big files are packed and cut into pieces of 24 MB, because GitHub takes none over 100 MB, and the page joins them again.
- `PriorSquad/` is the Unreal project: `Town` builds the land and answers where one can walk, `Motion` blends the movements, `Actors` holds the swordsman, the townspeople, the slimes, the bars and the rules.

Left click walks or attacks, hold it to keep walking. Drag with the right button to turn, use the wheel to zoom. WASD or the arrows walk, Space attacks the nearest slime.

For tests: `-Auto` plays by itself, `-At=x,y` starts somewhere else, `-Shots=folder` takes ten pictures and quits (the app may only write inside its own container), `-Bench="command;command"` measures console commands.

On the web the page picks the renderer by itself: `?tier=forward` or `?tier=deferred` chooses, `?debug=1` shows frames per second, and in the Development build `?args=-Auto` passes the switches above. It needs a desktop browser with WebGPU, such as a recent Chrome or Edge. To try the live site here, run `npm run build` and serve `dist`. The web has no Lumen and no Nanite, so shaded sides look flatter than in the Mac app, grass ends nearer and clothes have half the picture size. `PriorSquad/Platforms/Wasm/Config` holds what keeps the download small.

There are no skills, items, quests, sounds, saves or Thai texts here, and only this one town.
