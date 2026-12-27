// The recipes whose bytes are recorded in expected-v1.json (also rolled by check_browser.py).
import { START_RECIPE } from '../dango.js';
export const ROOM = { kind: 'room', things: { 'floor-left': 'tv', 'desk-1': 'comicStack', 'desk-2': 'controller' } };
const colours = ['dango', 'lavender', 'mint', 'peach', 'sky', 'butter', 'rose', 'ink'];
export const RECIPES = Object.fromEntries([1, 2, 3, 4, 7, 8, 10, 16, 18, 23, 4417, 1732643716, 2147483647].map((seed, i) => {
  const choices = { land: 'meadow', colour: colours[i % 8] }, house = i % 3 === 2 ? ROOM : undefined;
  return [`meadow-${choices.colour}-${seed}${house ? '-room' : ''}`, { recipe: { seed, choices }, house }];
}));
RECIPES['start'] = { recipe: START_RECIPE };
// round 2: every special feature of the Woods and the Cove, and every colour, at least once
for (const land of ['woods', 'cove']) [1, 2, 3, 4, 5, 6, 14, 2147483647].forEach((seed, i) => {
  const choices = { land, colour: colours[i % 8] }; RECIPES[`${land}-${choices.colour}-${seed}`] = { recipe: { seed, choices } };
});
