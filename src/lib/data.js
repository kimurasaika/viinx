import members from '../data/members.json';
import songs from '../data/songs.json';
import { loadIdolTrack, decode } from './idoltrack.js';

export { members, songs };

export async function getSite() {
  const it = await loadIdolTrack(members.map((m) => m.idoltrackId));
  const socialById = Object.fromEntries(it.members.map((m) => [m.id, m.social || {}]));
  const programs = (it.group.upcoming_programs || [])
    .map((p) => ({ ...p, event_name: decode(p.event_name), venue: decode(p.venue) }))
    .sort((a, b) => a.start.localeCompare(b.start));
  return {
    fetchedAt: it.fetchedAt,
    stale: it.stale,
    groupSocial: it.group.social || {},
    programs,
    members: members.map((m) => ({ ...m, social: socialById[m.idoltrackId] || {} })),
  };
}

export const SOCIAL_LABELS = { twitter: 'X', instagram: 'Instagram', tiktok: 'TikTok', facebook: 'Facebook', youtube: 'YouTube' };
export const ICS_FEED = 'https://idoltrack.thaicyberpoint.com/artist/1096/feed';
