// The recipes whose bytes are recorded in expected-v1.json (also rolled by check_browser.py).
import { START_RECIPE } from '../dango.js';
export const ROOM = { kind: 'room', things: { 'floor-left': 'tv', 'desk-1': 'comicStack', 'desk-2': 'controller' } };
const colours = ['dango', 'lavender', 'mint', 'peach', 'sky', 'butter', 'rose', 'ink'];
export const RECIPES = Object.fromEntries([1, 2, 3, 4, 7, 8, 10, 16, 18, 23, 4417, 1732643716, 2147483647].map((seed, i) => {
  const choices = { land: 'meadow', colour: colours[i % 8] }, house = i % 3 === 2 ? ROOM : undefined;
  return [`meadow-${choices.colour}-${seed}${house ? '-room' : ''}`, { recipe: { seed, choices }, house }];
}));
RECIPES['start'] = { recipe: START_RECIPE };
// stage 3: two homes furnished from room records (made up, in the records' own words)
const slots = (o) => ({ kind: 'room', slots: Object.entries(o).map(([place, v]) => { const [item, variant] = v.split('/'); return { place, item, variant }; }) });
RECIPES['meadow-peach-77-home'] = { recipe: { seed: 77, choices: { land: 'meadow', colour: 'peach' } }, house: slots({ wallpaper: 'tilePaper/mint', flooring: 'plaidCarpet/navy', 'floor-left': 'fireplace/stone',
  'floor-back': 'bookcase/walnut', 'on-floor-back-1': 'cookieJar/mint', 'wall-mid': 'snowyWindow/warm', rug: 'shagRug/cream', 'floor-mid': 'comicStack/pastel', 'front:100': 'guitar/butter' }) };
RECIPES['meadow-ink-78-home'] = { recipe: { seed: 78, choices: { land: 'meadow', colour: 'ink' } }, house: slots({ wallpaper: 'starPaper/night', flooring: 'cabinFloor/walnut', 'rear:64': 'fireplace/brick', 'wall:48,32': 'stainedGlassWindow/jewel',
  'wall:104,52': 'wallLedge/oak', 'wall:104,52/1': 'quill/butter', 'wall:104,52/2': 'recordPlayer/mint', 'front:36': 'longLowTable/oak', 'front:36/1': 'typewriter/rose', 'front:36/2': 'cocoaMug/red',
  'back:20': 'floorCushion/sky', 'rear:104': 'sunflower/sky', 'front:96': 'lowTable/oak', 'front:96/1': 'bedsideLamp/rose', 'rear:20': 'floorLamp/butter', 'back:112': 'monstera/cream' }) };
// round 2: every special feature of the Woods and the Cove, and every colour, at least once
for (const land of ['woods', 'cove']) [1, 2, 3, 4, 5, 6, 14, 2147483647].forEach((seed, i) => {
  const choices = { land, colour: colours[i % 8] }; RECIPES[`${land}-${choices.colour}-${seed}`] = { recipe: { seed, choices } };
});
