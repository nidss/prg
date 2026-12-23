// What each hero can do: four skills on the keys 1 to 4 and one thing that always holds. How they work is in skills.ts.
export interface Skill {
  id: string; name: string; text: string; mp: number; cd: number; level: number; icon: string; color: string;
  /** Needs an enemy, at most this far away; 0 means as far as the weapon reaches. */
  reach?: number;
}
export interface Job { trait: { name: string; text: string }; skills: Skill[] }
const COST = [[6, 4, 1], [12, 8, 2], [15, 14, 3], [24, 18, 4]] as const;
const job = (trait: [string, string], ...list: [id: string, name: string, text: string, color: string, icon: string, reach?: number][]): Job => ({
  trait: { name: trait[0], text: trait[1] },
  skills: list.map(([id, name, text, color, icon, reach], i) => ({ id, name, text, color, icon, reach, mp: COST[i][0], cd: COST[i][1], level: COST[i][2] })),
});

export const JOBS: Record<string, Job> = {
  knight: job(['Guardrails', 'You take 12% less damage.'],
    ['bash', 'System Prompt', 'A heavy blow for 180% that stuns for 1.5 seconds.', '#ffc24a', '<path d="M12 2 4 5v6c0 5 3.4 9 8 11 4.6-2 8-6 8-11V5l-8-3zm1 4v5h4l-6 8v-6H7l6-7z"/>', 0],
    ['cleave', 'Merge Sweep', 'A wide swing that hits everything in front of you for 170%.', '#ff8a4c', '<path d="M3 17C5 8 12 3 21 3c-5 3-8 6-9 10 3-2 6-2 9-1-5 1-8 4-11 9-2-2-4-3-7-4z"/>'],
    ['guard', 'Content Shield', 'Recover 20% of your health and raise a shield worth 35% of it for 8 seconds.', '#6fc4ff', '<path d="M12 2 4 5v6c0 5 3.4 9 8 11 4.6-2 8-6 8-11V5l-8-3zm-1.5 5h3v3h3v3h-3v3h-3v-3h-3v-3h3V7z"/>'],
    ['judge', 'Final Review', 'Leap at the target. A sword of light lands with you: 330% around it, and a short stun.', '#ffe27a', '<path d="M11 2h2l1 10h3v2h-4v3l2 1v2h-6v-2l2-1v-3H7v-2h3l1-10zM4 18l3 1-4 3 1-4zm16 0-1 4-2-3 3-1z"/>', 9]),
  brawler: job(['Continuous Integration', 'Every sixth blow counts double.'],
    ['combo', 'Rapid Commits', 'Four quick punches for 52% each.', '#ff7a5c', '<path d="M6 9h3V5h3v4h1V4h3v5h1V6h3v9c0 4-3 6-7 6s-7-2-7-6V9zM2 7h2v2H2V7zm0 4h2v2H2v-2z"/>', 0],
    ['quake', 'Stack Overflow', 'Stomp the ground: 135% to everything near you, thrown back and stunned for a moment.', '#ffb14a', '<path d="M10 2h4v8h4l-6 6-6-6h4V2zM2 18l5-1-1 4-4-3zm20 0-4 3-1-4 5 1zM10 18h4l1 4H9l1-4z"/>'],
    ['breath', 'Hot Reload', 'Recover 35% of your health and strike a third faster for 8 seconds.', '#7ee08a', '<path d="M12 4a8 8 0 0 1 7.5 5.2L22 8l-1 6-5.5-2.5 1.8-.9A5.5 5.5 0 0 0 6.7 11L4 10a8.5 8.5 0 0 1 8-6zm0 16a8 8 0 0 1-7.5-5.2L2 16l1-6 5.5 2.5-1.8.900A5.5 5.5 0 0 0 17.3 13l2.7 1a8.5 8.5 0 0 1-8 6z"/>'],
    ['push', 'Force Push', 'Charge through to the target: 300% to it and 130% to those around it.', '#ff4f6d', '<path d="m13 3 9 9-9 9v-6H8V9h5V3zM2 9h4v2H2V9zm1 4h3v2H3v-2z"/>', 10]),
  mage: job(['Long Context', 'A quarter more mana, and it comes back twice as fast in a fight.'],
    ['bolts', 'Token Stream', 'Three sparks that find their own way to the target, 68% each.', '#ffd84f', '<path d="m17 3 1.5 4L22 8.5 18.5 10 17 14l-1.5-4L12 8.5 15.5 7 17 3zM7 9l1 2.5L10.5 13 8 14 7 17l-1-3-2.5-1L6 11.5 7 9zm6 7 .8 2 2.2 1-2.2.900L13 22l-.8-2.1L10 19l2.2-1 .8-2z"/>', 12],
    ['frost', 'Frozen Layers', 'Ice bursts up around the target: 125%, and everything there is slowed for 4 seconds.', '#8fe0ff', '<path d="M11 2h2v4l3-2 1 2-4 2.5v2l2-1L19 7l1.5 1.5-3 1.5 4 1v2l-4 1 3 1.5L19 17l-4-2.5-2-1v2L17 18l-1 2-3-2v4h-2v-4l-3 2-1-2 4-2.5v-2l-2 1L5 17l-1.5-1.5 3-1.5-4-1v-2l4-1-3-1.5L5 7l4 2.5 2 1v-2L7 6l1-2 3 2V2z"/>', 11],
    ['cache', 'Cache Hit', 'Recover 30% of your health and 25% of your mana.', '#7fb8ff', '<path d="M12 2c5 6 7 9 7 13a7 7 0 0 1-14 0c0-4 2-7 7-13zm-1 9v3H8v2h3v3h2v-3h3v-2h-3v-3h-2z"/>'],
    ['meteor', 'Grand Epoch', 'Five meteors fall around the target, 80% each to all they hit.', '#ff8b5c', '<path d="M22 2 14 5l2 1-6 3 2 1-4 2a5.5 5.5 0 1 0 4.5 5.5L16 13l1 2 3-7 1 2 1-8zM9 14a3 3 0 1 1-1 5.8A3 3 0 0 1 9 14z"/>', 12]),
  shadow: job(['Edge Cases', 'Critical hits come twice as often.'],
    ['backdoor', 'Backdoor', 'Slip behind the target and strike. Always critical, about 225%.', '#b98cff', '<path d="M5 3h9v18H5V3zm7 8v2h-1v-2h1zm3-4 6 5-6 5v-3h-1v-4h1V7z"/>', 9],
    ['fan', 'Zero-Day Knives', 'A fan of knives hits all before you for 100%, and poison takes another 90% over 5 seconds.', '#7be07a', '<path d="M12 2l2 10-2 3-2-3 2-10zM4 5l6.5 8L10 16.5 7 15 4 5zm16 0-3 10-3 1.5-.5-3.5L20 5zM11 17h2v5h-2v-5z"/>'],
    ['fade', 'Incognito', 'Recover 25% of your health and vanish for 4 seconds. The next blow does double.', '#9fa8d8', '<path d="M12 5c5 0 9 4 10 7-1 3-5 7-10 7-1 0-2-.2-3-.5L18 8 4 21l-1.5-1.5 3-3C3.7 15 2.4 13.3 2 12c1-3 5-7 10-7zm0 3a4 4 0 0 0-3.8 5.3l5-5A4 4 0 0 0 12 8z"/>'],
    ['diffs', 'Thousand Diffs', 'Eight cuts from every side, 44% each. Nothing touches you while it lasts.', '#ff6fae', '<path d="M3 3l8 7 10-7-7 9 7 9-9-7-9 7 7-9-7-9zm8-1h2v5h-2V2zm0 15h2v5h-2v-5z"/>', 9]),
  ranger: job(['Look-ahead', 'Arrows do 15% more to anything over 6 metres away.'],
    ['pierce', 'Direct Vector', 'An arrow that flies through everything in its path for 185%.', '#ffe08a', '<path d="M21 3l-2 8-2-2L7 19H4l1-1-1-1-1 1v-3L15 7l-2-2 8-2zM3 21l1-3 2 2-3 1z"/>', 13],
    ['volley', 'Parallel Calls', 'An arrow each for up to five enemies near you, 125%.', '#8fdc6a', '<path d="M12 2l3 5h-2v11h-2V7H9l3-5zM5 5l3 4-2 .3V18H4V9.3L2 9l3-4zm14 0 3 4-2 .3V18h-2V9.3L16 9l3-4zM11 20h2v2h-2v-2z"/>', 13],
    ['rollback', 'Rollback', 'Spring back, recover 30% of your health and run a third faster for 5 seconds.', '#6fe0c8', '<path d="M11 5V1L4 7l7 6V9c4 0 6 2 6 5s-2 5-6 5H6v3h5c5.5 0 9-3.5 9-8s-3.5-9-9-9z"/>'],
    ['rain', 'Batch Rain', 'Arrows pour down around the target for 3 seconds, seven waves of 52%.', '#7fc6ff', '<path d="M7 2v9H5l3 5 3-5H9V2H7zm8 0v9h-2l3 5 3-5h-2V2h-2zM3 18h18v2H3v-2zm3 3h12v1H6v-1z"/>', 13]),
  cloth: job(['Few-shot Learner', 'You learn 15% faster.'],
    ['slash', 'Power Prompt', 'One strike for 190% damage.', '#ff9a3d', '<path d="M4 20 15 9l1-5 4 4-5 1L4 20z"/><path d="M4 13c1-6 6-9 9-9-4 2-7 5-9 9zM11 20c6-1 9-6 9-9-2 4-5 7-9 9z"/>', 0],
    ['spin', 'Batch Whirl', 'Spin and hit everything near you for 140%.', '#4fc3ff', '<path d="M12 3a9 9 0 0 1 9 9h-3a6 6 0 0 0-10-4.5L10 10H3V3l3 2.4A9 9 0 0 1 12 3zM12 21a9 9 0 0 1-9-9h3a6 6 0 0 0 10 4.5L14 14h7v7l-3-2.4A9 9 0 0 1 12 21z"/>'],
    ['heal', 'Fine-tune', 'Recover 40% of your health.', '#66e07a', '<path d="M9 3h6v6h6v6h-6v6H9v-6H3V9h6z"/>'],
    ['nova', 'Deploy to Prod', 'Call down a star on your target for 320% around it.', '#c77bff', '<path d="m12 2 2.6 6.8L22 9.3l-5.7 4.6L18.2 21 12 17l-6.2 4 1.9-7.1L2 9.3l7.4-.5z"/>', 12]),
};
/** The class that suits a weapon, for heroes saved before there were classes. */
export const jobOf = (weapon?: string) => ({ staff: 'mage', bow: 'ranger', dagger: 'shadow', fist: 'brawler', sword: 'knight', axe: 'knight' })[(weapon === 'sword_wood' ? '' : weapon ?? '').split('_')[0]] ?? 'cloth';
