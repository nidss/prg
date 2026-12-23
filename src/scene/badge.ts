import * as THREE from 'three';
import type { Status } from '../state';

const K = 3; // canvas pixels per map pixel

function star(g: CanvasRenderingContext2D, x: number, y: number, r: number) {
  g.beginPath();
  for (let i = 0; i < 10; i++) {
    const a = -Math.PI / 2 + (i * Math.PI) / 5, q = i % 2 ? r * 0.52 : r;
    g.lineTo(x + Math.cos(a) * q, y + Math.sin(a) * q);
  }
  g.closePath();
}

const PIN: Record<Status, string> = { new: '#00c36f', pending: '#3478f0', reject: '#e92a2f', approve: '#f79a2d' };

/** Difficulty stars, status pin and quest number, stacked as in the design. */
export function drawBadge(id: number, status: Status, difficulty: number, score: number) {
  const count = Math.ceil(difficulty), w = Math.max(74, count * 28 + 16), h = 132;
  const c = document.createElement('canvas');
  c.width = w * K; c.height = h * K;
  const g = c.getContext('2d')!;
  g.scale(K, K);
  const mid = w / 2;

  const sw = count * 28 + 12;
  g.beginPath(); g.roundRect(mid - sw / 2, 2, sw, 32, 16);
  g.fillStyle = 'rgba(255,255,255,.42)'; g.fill();
  g.strokeStyle = '#e3b13e'; g.lineWidth = 1.2; g.stroke();
  g.lineJoin = 'round';
  for (let i = 0; i < count; i++) {
    const x = mid - (count - 1) * 14 + i * 28, y = 18.5;
    const half = i + 1 > difficulty; // the last star of an x.5 difficulty is half size
    const gained = Math.max(0, Math.min(1, score - i));
    star(g, x, y, 11);
    g.lineWidth = 5; g.strokeStyle = status === 'approve' ? '#b81414' : '#e8b440'; g.stroke();
    g.lineWidth = 3; g.strokeStyle = '#fff'; g.stroke();
    g.save();
    g.clip();
    g.fillStyle = '#fff'; g.fillRect(x - 14, 0, 28, 36);
    if (half) { g.fillStyle = '#e9dfc8'; g.fillRect(x, 0, 14, 36); }
    if (gained > 0) { g.fillStyle = '#ff2314'; g.fillRect(x - 14, 0, 28 * gained, 36); }
    g.restore();
    if (gained > 0) { g.beginPath(); g.ellipse(x - 3, y - 5, 2.6, 1.6, -0.6, 0, 7); g.fillStyle = 'rgba(255,255,255,.75)'; g.fill(); }
  }

  const py = 60;
  g.shadowColor = 'rgba(0,0,0,.3)'; g.shadowBlur = 8; g.shadowOffsetY = 4;
  g.fillStyle = '#fff';
  g.beginPath(); g.arc(mid, py, 21, 0, 7); g.fill();
  g.beginPath(); g.moveTo(mid - 9, py + 17); g.lineTo(mid, py + 28); g.lineTo(mid + 9, py + 17); g.fill();
  g.shadowColor = 'transparent';
  g.fillStyle = PIN[status];
  g.beginPath(); g.arc(mid, py, 17, 0, 7); g.fill();
  g.strokeStyle = g.fillStyle = '#fff'; g.lineWidth = 4; g.lineCap = 'round';
  if (status === 'approve') { g.beginPath(); g.moveTo(mid - 7, py); g.lineTo(mid - 2, py + 5.5); g.lineTo(mid + 8, py - 5); g.stroke(); }
  else if (status === 'pending') {
    g.lineWidth = 2.4;
    g.beginPath(); g.moveTo(mid - 7, py - 9); g.lineTo(mid + 7, py - 9); g.moveTo(mid - 7, py + 9); g.lineTo(mid + 7, py + 9);
    g.moveTo(mid - 5, py - 9); g.lineTo(mid + 5, py + 9); g.moveTo(mid + 5, py - 9); g.lineTo(mid - 5, py + 9); g.stroke();
  } else {
    g.font = '700 25px Kanit'; g.textAlign = 'center'; g.textBaseline = 'middle';
    g.fillText(status === 'new' ? '?' : '!', mid, py + 1.5);
  }

  g.beginPath(); g.roundRect(mid - 27.5, 96, 55, 30, 15);
  g.fillStyle = 'rgba(255,255,255,.86)'; g.fill();
  g.fillStyle = '#5b3b22'; g.font = '600 21px Kanit'; g.textAlign = 'center'; g.textBaseline = 'middle';
  g.fillText(String(id), mid, 112);

  const tex = new THREE.CanvasTexture(c);
  tex.colorSpace = THREE.SRGBColorSpace;
  tex.anisotropy = 4;
  return { tex, w: w / 100, h: h / 100 };
}

export function starTexture(color: string) {
  const c = document.createElement('canvas');
  c.width = c.height = 64;
  const g = c.getContext('2d')!;
  star(g, 32, 34, 27); g.fillStyle = color; g.fill(); g.lineWidth = 4; g.strokeStyle = '#fff'; g.stroke();
  const t = new THREE.CanvasTexture(c);
  t.colorSpace = THREE.SRGBColorSpace;
  return t;
}
