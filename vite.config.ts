import { defineConfig } from 'vite';

// main.ts uses top-level await. Three.js alone is about 600 kB.
// The relative base lets the build run from any folder, such as /prg/ on GitHub Pages.
export default defineConfig({ base: './', build: { target: 'es2022', chunkSizeWarningLimit: 900, rolldownOptions: { input: ['index.html', 'classic.html'] } } });
