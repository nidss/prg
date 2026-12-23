import palettes from '../data/palettes.json';
import type { MapScene } from './map';
import { area } from './sprite';
import type { Layer } from './terrain';

const rgb = (hex: string) => [1, 3, 5].map((i) => parseInt(hex.slice(i, i + 2), 16));

/** The small map in the corner. A click on it sends the player there. */
export class Overview {
  private back = document.createElement('canvas');

  constructor(private el: HTMLCanvasElement, private map: MapScene) {
    el.height = Math.round((el.width * area.h) / area.w);
    const { width: w, height: h } = el, { land } = map;
    const paint = Object.fromEntries(Object.entries(palettes[map.name]).map(([k, v]) => [k, rgb(v)]));
    this.back.width = w; this.back.height = h;
    const g = this.back.getContext('2d')!, px = g.createImageData(w, h);
    for (let y = 0; y < h; y++) for (let x = 0; x < w; x++) {
      const on = (l: Layer, at = 0.5) => land.get(l, ((x + 0.5) / w) * land.w, ((y + 0.5) / h) * land.h) > at;
      const c = on('water', 0.4) ? paint.water : on('lava', 0.4) ? paint.lava : on('road', 0.35) ? paint.road : on('snow') ? paint.snow : on('light') ? paint.light : paint.base;
      px.data.set([...c, 255], (y * w + x) * 4);
    }
    g.putImageData(px, 0, 0);
    g.globalAlpha = 0.55;
    for (const p of map.thickets()) {
      g.fillStyle = p.color; g.beginPath(); g.ellipse(p.x * w, p.y * h, p.r * w, p.r * w * 0.55, 0, 0, 7); g.fill();
    }
    el.addEventListener('click', (e) => {
      const r = el.getBoundingClientRect();
      if (!map.paused) map.walkTo(map.place((e.clientX - r.left) / r.width, (e.clientY - r.top) / r.height));
    });
  }

  draw() {
    const g = this.el.getContext('2d')!, { width: w, height: h } = this.el, o = this.map.overview();
    const dot = (x: number, y: number, r: number, fill: string) => {
      g.beginPath(); g.arc(x * w, y * h, r, 0, 7); g.fillStyle = fill; g.fill();
      g.lineWidth = 1.5; g.strokeStyle = '#33201a'; g.stroke();
    };
    g.drawImage(this.back, 0, 0);
    for (const s of o.spots) dot(...s.at, 4, s.type === 'exit' ? '#7a4a2a' : s.done ? '#fff' : s.type === 'town' ? '#f2a02f' : '#3fae6a');
    dot(...o.hero, 5, '#e0181d');
  }
}
