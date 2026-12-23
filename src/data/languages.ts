export type LangId = 'golang' | 'java' | 'kotlin' | 'swift' | 'php' | 'perl' | 'python' | 'css' | 'ruby' | 'vb';

export interface Lang {
  id: LangId;
  name: string;
}

export const LANGS: Lang[] = [
  { id: 'golang', name: 'Golang' },
  { id: 'java', name: 'Java' },
  { id: 'kotlin', name: 'Kotlin' },
  { id: 'swift', name: 'Swift' },
  { id: 'php', name: 'PHP' },
  { id: 'perl', name: 'Perl' },
  { id: 'python', name: 'Python' },
  { id: 'css', name: 'CSS' },
  { id: 'ruby', name: 'Ruby' },
  { id: 'vb', name: 'Visual Basic' },
];

/** Languages whose quest map is playable. */
export const OPEN: LangId[] = ['golang'];

const WITH_ICON: LangId[] = ['golang', 'java', 'kotlin', 'swift', 'php', 'perl', 'python'];
export const langIcon = (id: LangId) =>
  WITH_ICON.includes(id)
    ? `<span class="lang"><img src="${import.meta.env.BASE_URL}assets/ui/lang-${id}.webp" alt=""></span>`
    : `<span class="lang"><img src="${import.meta.env.BASE_URL}assets/ui/lang-blank.webp" alt=""><b>${id.toUpperCase()}</b></span>`;
