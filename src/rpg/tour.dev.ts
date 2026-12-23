// Development only: pictures of every town from set points, side by side.
import * as THREE from 'three';
export async function tour(rpg: any, ids: string[], views: [number, number, number, number, number, number][], cols = 2, w = 480) {
  const { world, renderer, ZONES } = rpg, h = Math.round(w * 0.6), out = document.createElement('canvas'), g = out.getContext('2d')!; let n = 0;
  out.width = cols * w; out.height = Math.ceil(ids.length * views.length / cols) * h;
  const scene = world.group.parent as THREE.Scene, cam = new THREE.PerspectiveCamera(50, renderer.domElement.width / renderer.domElement.height, 0.1, 700);
  for (const id of ids) {
    await rpg.ui.depart(id); rpg.tick(0.05);
    for (const [x, y, z, a, b, c] of views) {
      const ax = ZONES.find((q: any) => q.id === id).ax, k = z < -80 ? ax : 0; cam.position.set(x + k, y, z); cam.lookAt(a + k, b, c); cam.updateMatrixWorld(); world.update(0, cam.position);
      for (const u of [...rpg.game.mobs, ...rpg.game.npcs, ...rpg.game.bots]) u.puppet.root.visible = !u.dead;
      const sun = scene.children.find((o) => o instanceof THREE.DirectionalLight) as THREE.DirectionalLight; sun.target.position.set(a + k, 0, c); sun.position.set(a + k - 38, 46, c + 34); sun.target.updateMatrixWorld();
      renderer.render(scene, cam); const e = renderer.domElement, r = Math.min(e.width / w, e.height / h), i = n++;
      g.drawImage(e, (e.width - w * r) / 2, (e.height - h * r) / 2, w * r, h * r, (i % cols) * w, Math.floor(i / cols) * h, w, h); if (cols > 1) g.fillStyle = '#000', g.font = '16px sans-serif', g.fillText(id, (i % cols) * w + 8, Math.floor(i / cols) * h + 20);
    }
  }
  document.querySelector('#tour')?.remove(); out.id = 'tour'; Object.assign(out.style, { position: 'fixed', inset: '0', width: '100vw', zIndex: '999' }); document.body.append(out);
}
/** Takes the picture of every town for the travel map and hands them to tools/cards.mjs. */
export async function cards(rpg: any) {
  for (const z of rpg.ZONES) {
    await tour(rpg, [z.id], [[0, 34, 98, 0, 0, 50]], 1, 720); const big = document.querySelector<HTMLCanvasElement>('#tour')!, small = document.createElement('canvas');
    small.width = 360; small.height = 220; small.getContext('2d')!.drawImage(big, 0, 0, 720, 432, 0, 0, 360, 220); big.remove();
    const b = await new Promise<Blob | null>((r) => small.toBlob(r, 'image/webp', 0.86)); await fetch(`http://127.0.0.1:5199/town-${z.id}`, { method: 'POST', body: await b!.arrayBuffer() });
  }
}
