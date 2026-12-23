// Saves the pictures that `await cards()` takes in the game's browser console (npm run dev) to public/assets/rpg.
import { createServer } from 'node:http';
import { writeFileSync } from 'node:fs';
const dir = new URL('../public/assets/rpg/', import.meta.url);
let left = 10;
const server = createServer((q, a) => {
  const name = /^\/(town-[a-z]+)$/.exec(q.url)?.[1], parts = [];
  a.setHeader('Access-Control-Allow-Origin', '*');
  if (q.method !== 'POST' || !name) { a.statusCode = 404; return a.end(); }
  q.on('data', (d) => parts.push(d)).on('end', () => { writeFileSync(new URL(name + '.webp', dir), Buffer.concat(parts)); console.log(name); a.end(); if (!--left) server.close(); });
}).listen(5199, '127.0.0.1');
