// Mandala Blocks: a picture of a world from straight above, one pixel per block (stage 1's contact sheets).
// Each column shows its top block in the Storybook pack's colours (storybook-colours.json: each block's
// top texture averaged, made from make_pack.py's Storybook terrain.png), lighter the higher it stands,
// with a soft light from the north-west so every step shows. Flowers and snow lie over what's beneath;
// water and ice show what's under them.
import fs from 'node:fs';
import zlib from 'node:zlib';
import { fileURLToPath } from 'node:url';

const COLOURS = JSON.parse(fs.readFileSync(fileURLToPath(new URL('./storybook-colours.json', import.meta.url)), 'utf8'));
const SPRITE = new Set([6, 37, 38, 39, 40, 51, 54]);         // sapling, flowers, mushrooms, rope, fire
const SEE_THROUGH = new Set([8, 9, 20, 60, 80]);             // water, glass, ice, Rivers' falling water

export function topView(blocks, W = 256, H = 64, L = 256) {
  const at = (x, y, z) => blocks[(y * L + z) * W + x];
  const height = new Int16Array(W * L);
  const rgb = new Uint8Array(W * L * 3);
  const colourOf = (b) => COLOURS[b] || [255, 0, 255];
  for (let z = 0; z < L; z++) for (let x = 0; x < W; x++) {
    let y = H - 1;
    while (y > 0 && at(x, y, z) === 0) y--;
    height[z * W + x] = y;
  }
  for (let z = 0; z < L; z++) for (let x = 0; x < W; x++) {
    let y = height[z * W + x];
    let b = at(x, y, z);
    let over = null, overMix = 0;
    if (SPRITE.has(b) || b === 53) {            // a flower or a snow layer: over the block beneath
      over = colourOf(b); overMix = b === 53 ? 0.85 : 0.55;
      y--; b = at(x, y, z);
    }
    let c = colourOf(b);
    if (SEE_THROUGH.has(b)) {                   // look down through the water or ice
      let d = y; while (d > 0 && SEE_THROUGH.has(at(x, d, z))) d--;
      const floor = colourOf(at(x, d, z)), depth = Math.min(4, y - d);
      const m = b === 60 ? 0.7 : 0.55 + depth * 0.08;
      c = c.map((v, i) => v * m + floor[i] * (1 - m));
    }
    if (over) c = c.map((v, i) => v * (1 - overMix) + over[i] * overMix);
    // height: lighter higher; the light from the north-west
    let f = 0.82 + (y - 24) * 0.012;
    const hn = height[Math.max(0, z - 1) * W + Math.max(0, x - 1)];
    if (hn > height[z * W + x]) f *= 0.8; else if (hn < height[z * W + x]) f *= 1.12;
    const o = (z * W + x) * 3;
    for (let i = 0; i < 3; i++) rgb[o + i] = Math.max(0, Math.min(255, Math.round(c[i] * f)));
  }
  return { width: W, height: L, rgb };
}

// A plain PNG writer (RGB, 8 bits), for the pictures only.
const CRC = (() => { const t = new Int32Array(256); for (let n = 0; n < 256; n++) { let c = n; for (let k = 0; k < 8; k++) c = c & 1 ? 0xEDB88320 ^ (c >>> 1) : c >>> 1; t[n] = c; } return t; })();
function crc(buf) { let c = -1; for (const b of buf) c = CRC[(c ^ b) & 255] ^ (c >>> 8); return (c ^ -1) >>> 0; }
function chunk(type, data) {
  const len = Buffer.alloc(4); len.writeUInt32BE(data.length);
  const td = Buffer.concat([Buffer.from(type, 'ascii'), data]);
  const c = Buffer.alloc(4); c.writeUInt32BE(crc(td));
  return Buffer.concat([len, td, c]);
}
export function png({ width, height, rgb }) {
  const raw = Buffer.alloc((width * 3 + 1) * height);
  for (let y = 0; y < height; y++) { raw[y * (width * 3 + 1)] = 0; Buffer.from(rgb.buffer, rgb.byteOffset + y * width * 3, width * 3).copy(raw, y * (width * 3 + 1) + 1); }
  const ihdr = Buffer.alloc(13); ihdr.writeUInt32BE(width, 0); ihdr.writeUInt32BE(height, 4); ihdr[8] = 8; ihdr[9] = 2;
  return Buffer.concat([Buffer.from([137, 80, 78, 71, 13, 10, 26, 10]), chunk('IHDR', ihdr), chunk('IDAT', zlib.deflateSync(raw, { level: 9 })), chunk('IEND', Buffer.alloc(0))]);
}
