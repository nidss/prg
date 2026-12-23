# Prior Enhancement Squad

A 2.5D browser game about coding quests. Walk across a large world map, enter a town, and beat each monster by sending a GitHub repository link.

Play: https://nidss.github.io/prg/

## Controls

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

## Development

```bash
npm install
npm run dev
```

`npm run build` writes the site to `dist/`. Every push to `main` deploys it to GitHub Pages.

## Current limits

- Golang is the only playable town. The others show "Under Construction".
- There is no server. Sign-in is local, the password is not checked, sent or saved, and progress stays in the browser.
- The supervisor review is simulated. It checks that the link points at a repository and does not read the code.
- Leaderboard opponents are sample names.

## Maps

`tools/build_maps.py` lays out both maps: coast, rivers, roads, bridges and scenery. Edit it and run `python tools/build_maps.py` (needs numpy, opencv-python and pillow). It writes `src/data/*.json` and `public/assets/*/land.webp`.

`tools/slice_map.py` and `tools/slice_ui.py` cut the sprites out of the original design renders in `tools/src/`, which are not part of this repository.
