# Prior Enhancement Squad

A 2.5D browser game about coding quests. Fly a balloon over the world map, enter a town, and beat each monster by sending a GitHub repository link.

Play: https://nidss.github.io/prg/

## Controls

| Input | Action |
| --- | --- |
| Click, or WASD / arrow keys | Fly |
| Drag | Look around |
| Scroll | Zoom |
| Enter | Enter a town or open a quest |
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

`tools/*.py` cut the map and UI art into sprites. They need the original design renders in `tools/src/`, which are not part of this repository.
