# AI Quest in Unity

A separate version of the game, made with Unity 6000.7.1f1 (Universal Render Pipeline). All six classes and all ten towns, each with the land north of it; the portal in a town leads to the others.

- `art/` makes the models with Blender: `blender -b --factory-startup -P art/ingame.py -- swordsman`; outfits are `suit_…`, and the hair and eyes of each class `look_…`
- `art/town.py -- css` makes the buildings of a town, `art/nature.py -- css` its plants, `art/monsters.py` the monsters, `art/gear.py` what lies on the ground
- `tools/export.mjs` writes the words, numbers and the lie of the land from the web version: `node unity/tools/export.mjs`
- `game/` is the Unity project. `Setup.Make` makes the materials and the scene, `Setup.Mac` the app:
  `Unity -batchmode -quit -projectPath unity/game -executeMethod Setup.Mac -to "unity/build/AI Quest.app"`
- `AI Quest -tour <folder>` lets the game play itself, take pictures and write down what went wrong. `-job mage` picks a class, `-skills mage,ranger` shows every skill of some classes. `-town css` starts in Goldport, takes the portal to that town and plays its quests.
- `Setup.Land -town css,perl -cam "yaw,pitch,distance,x,z" -out <folder>` takes pictures of towns without starting the game; those on the travel window are in `Resources/Towns`.
- `Setup.Web` makes the page for browsers (WebGL 2, desktop), with a lighter copy of the picture settings:
  `Unity -batchmode -quit -buildTarget WebGL -projectPath unity/game -executeMethod Setup.Web -to "unity/build/web"`
- `python3 unity/tools/serve.py` serves that page on this computer; open `http://test.localhost:5179/`. With `?tour=<name>` it plays itself there (`&town=css&job=mage`, as above) and writes to `build/tour/<name>`; `?tour=<name>&bench` measures what each part of the picture costs.
- Models and lands (`game/Assets/Models`, `game/Assets/World`) are packed one file each beside the game, so that a browser only fetches what the town it goes to needs (`Scripts/Files.cs`). Saves of the page stay in that browser.
- The live page, https://nidss.github.io/prg/unity/, is `public/unity/`. GitHub cannot run Unity, so after `Setup.Web` replace that folder with the new build: `rsync -a --delete unity/build/web/ public/unity/`.
