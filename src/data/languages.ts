export type LangId = 'golang' | 'java' | 'kotlin' | 'swift' | 'php' | 'perl' | 'python' | 'css' | 'ruby' | 'vb';

export interface Lang {
  id: LangId;
  name: string;
  /** Rect of the ribbon on the 1920x1080 world map, as placed in the design. */
  x: number; y: number; w: number; h: number;
}

export const LANGS: Lang[] = [
  { id: 'golang', name: 'Golang', x: 147, y: 322, w: 195, h: 77 },
  { id: 'java', name: 'Java', x: 220, y: 930, w: 195, h: 77 },
  { id: 'kotlin', name: 'Kotlin', x: 1490, y: 274, w: 195, h: 75 },
  { id: 'swift', name: 'Swift', x: 867, y: 558, w: 195, h: 77 },
  { id: 'php', name: 'PHP', x: 881, y: 934, w: 195, h: 77 },
  { id: 'perl', name: 'Perl', x: 500, y: 580, w: 195, h: 77 },
  { id: 'python', name: 'Python', x: 1615, y: 558, w: 195, h: 76 },
  { id: 'css', name: 'CSS', x: 1062, y: 153, w: 195, h: 75 },
  { id: 'ruby', name: 'Ruby', x: 1363, y: 826, w: 195, h: 77 },
  { id: 'vb', name: 'Visual Basic', x: 32, y: 567, w: 215, h: 77 },
];

/** Languages whose quest map is playable. */
export const OPEN: LangId[] = ['golang'];

const WITH_ICON: LangId[] = ['golang', 'java', 'kotlin', 'swift', 'php', 'perl', 'python'];
export const langIcon = (id: LangId) =>
  WITH_ICON.includes(id)
    ? `<span class="lang"><img src="${import.meta.env.BASE_URL}assets/ui/lang-${id}.webp" alt=""></span>`
    : `<span class="lang"><img src="${import.meta.env.BASE_URL}assets/ui/lang-blank.webp" alt=""><b>${id.toUpperCase()}</b></span>`;
