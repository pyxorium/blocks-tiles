// Writes the SHA-256 of each recorded recipe's .cw. Version 1 is FROZEN (Dec 26 2026, ccdacda): these must not change;
// only add new recipes.
//   node dango/test/make-expected.mjs > dango/test/expected-v1.json
import crypto from 'node:crypto';
import { roll } from '../dango.js';
import { RECIPES } from './recipes.mjs';
console.log(JSON.stringify(Object.fromEntries(Object.entries(RECIPES).map(([k, r]) => [k, crypto.createHash('sha256').update(roll(r.recipe, r.house).cw).digest('hex')])), null, 1));
