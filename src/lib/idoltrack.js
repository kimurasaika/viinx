// Build-time client for the public Idol Track MCP endpoint (idoltrack.thaicyberpoint.com/dev).
// One batched request per build; the last good response is kept in src/data/idoltrack-cache.json
// so a build still succeeds if the API is down or rate-limited.
import fs from 'node:fs';
import path from 'node:path';

const ENDPOINT = 'https://idoltrack.thaicyberpoint.com/mcp';
const CACHE = path.resolve('src/data/idoltrack-cache.json');
export const GROUP_ID = 1096;

let memo;

async function callBatch(ids) {
  const body = ids.map((id, i) => ({
    jsonrpc: '2.0', id: i + 1, method: 'tools/call',
    params: { name: 'get_artist', arguments: { id } },
  }));
  const res = await fetch(ENDPOINT, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json', Accept: 'application/json', 'User-Agent': 'viinx-fan-site (static build, daily)' },
    body: JSON.stringify(body),
    signal: AbortSignal.timeout(20000),
  });
  if (!res.ok) throw new Error(`Idol Track HTTP ${res.status}`);
  const out = await res.json();
  return out.map((r) => {
    if (r.error) throw new Error(r.error.message);
    return r.result.structuredContent;
  });
}

/** @param {number[]} memberIds */
export async function loadIdolTrack(memberIds) {
  if (memo) return memo;
  try {
    const [group, ...members] = await callBatch([GROUP_ID, ...memberIds]);
    memo = { fetchedAt: new Date().toISOString(), group, members, stale: false };
    fs.writeFileSync(CACHE, JSON.stringify(memo, null, 2));
  } catch (err) {
    console.warn('[idoltrack] live fetch failed, using cache:', err.message);
    memo = { ...JSON.parse(fs.readFileSync(CACHE, 'utf-8')), stale: true };
  }
  return memo;
}

/** Group programs by local date → event. */
export function groupPrograms(programs) {
  const days = new Map();
  for (const p of programs) {
    if (!days.has(p.local_date)) days.set(p.local_date, new Map());
    const evs = days.get(p.local_date);
    if (!evs.has(p.event_slug)) evs.set(p.event_slug, { name: p.event_name, slug: p.event_slug, venue: p.venue, items: [] });
    evs.get(p.event_slug).items.push(p);
  }
  return [...days.entries()].map(([date, evs]) => ({ date, events: [...evs.values()] }));
}

const TH_DAYS = ['อาทิตย์', 'จันทร์', 'อังคาร', 'พุธ', 'พฤหัสบดี', 'ศุกร์', 'เสาร์'];
const TH_MONTHS = ['ม.ค.', 'ก.พ.', 'มี.ค.', 'เม.ย.', 'พ.ค.', 'มิ.ย.', 'ก.ค.', 'ส.ค.', 'ก.ย.', 'ต.ค.', 'พ.ย.', 'ธ.ค.'];
export function thaiDate(iso) {
  const [y, m, d] = iso.slice(0, 10).split('-').map(Number);
  const dow = new Date(Date.UTC(y, m - 1, d)).getUTCDay();
  return `${TH_DAYS[dow]} ${d} ${TH_MONTHS[m - 1]} ${y}`;
}

export const decode = (s) => (s ?? '')
  .replace(/&amp;/g, '&').replace(/&lt;/g, '<').replace(/&gt;/g, '>')
  .replace(/&quot;/g, '"').replace(/&#0?39;/g, "'");
