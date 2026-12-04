// Build-time group image for link previews (Discord/LINE/X): the 8 members' covers from one shoot in a 4x2 grid.
// Generated into dist at build from the hotlinked X photos; no image file is stored in the repo.
import sharp from 'sharp';
import members from '../data/members.json';

const W = 1200, H = 630, COLS = 4, ROWS = 2, GAP = 6;
const tw = Math.floor((W - GAP * (COLS + 1)) / COLS), th = Math.floor((H - GAP * (ROWS + 1)) / ROWS);

export async function GET() {
  const tiles = await Promise.all(members.map(async (m: any, i: number) => {
    const url = (m.covers?.[0] ?? m.cover).replace('name=large', 'name=small');
    const buf = Buffer.from(await (await fetch(url)).arrayBuffer());
    const input = await sharp(buf).resize(tw, th, { fit: 'cover', position: 'top' }).jpeg().toBuffer();
    return { input, left: GAP + (i % COLS) * (tw + GAP), top: GAP + Math.floor(i / COLS) * (th + GAP) };
  }));
  const img = await sharp({ create: { width: W, height: H, channels: 3, background: '#fff8ec' } })
    .composite(tiles).jpeg({ quality: 84 }).toBuffer();
  return new Response(img, { headers: { 'Content-Type': 'image/jpeg' } });
}
