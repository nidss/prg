let ctx: AudioContext | null = null;
let muted = false;
export const toggleMute = () => (muted = !muted);

function tone(freq: number, at: number, len: number, type: OscillatorType, vol: number, to = freq) {
  const c = ctx!, o = c.createOscillator(), g = c.createGain(), t = c.currentTime + at;
  o.type = type;
  o.frequency.setValueAtTime(freq, t);
  o.frequency.exponentialRampToValueAtTime(to, t + len);
  g.gain.setValueAtTime(vol, t);
  g.gain.exponentialRampToValueAtTime(0.0001, t + len);
  o.connect(g).connect(c.destination);
  o.start(t); o.stop(t + len);
}

/** Short synthesised effects. The first one always follows a click, so browsers allow it. */
export function sfx(name: 'click' | 'hit' | 'win' | 'coin' | 'no' | 'step') {
  if (muted) return;
  ctx ??= new AudioContext();
  if (ctx.state === 'suspended') void ctx.resume();
  if (name === 'click') tone(420, 0, 0.07, 'triangle', 0.12, 640);
  if (name === 'step') tone(150, 0, 0.05, 'triangle', 0.035, 80);
  if (name === 'hit') { tone(210, 0, 0.14, 'square', 0.08, 60); tone(900, 0, 0.05, 'triangle', 0.1, 300); }
  if (name === 'coin') { tone(988, 0, 0.08, 'square', 0.05); tone(1319, 0.08, 0.2, 'square', 0.05); }
  if (name === 'no') tone(200, 0, 0.25, 'sawtooth', 0.05, 110);
  if (name === 'win') [523, 659, 784, 1047].forEach((f, i) => tone(f, i * 0.1, 0.25, 'triangle', 0.13));
}
