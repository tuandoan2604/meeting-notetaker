'use strict';
/* Meeting Notetaker: giao diện web (một trang, không cần bước build) */

// ---------------------------------------------------------------- icons (lucide)
const I = {
  library: '<path d="m16 6 4 14"/><path d="M12 6v14"/><path d="M8 8v12"/><path d="M4 4v16"/>',
  plus: '<path d="M5 12h14"/><path d="M12 5v14"/>',
  download: '<path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4"/><path d="m7 10 5 5 5-5"/><path d="M12 15V3"/>',
  chat: '<path d="M7.9 20A9 9 0 1 0 4 16.1L2 22Z"/>',
  search: '<circle cx="11" cy="11" r="8"/><path d="m21 21-4.3-4.3"/>',
  mic: '<path d="M12 2a3 3 0 0 0-3 3v7a3 3 0 0 0 6 0V5a3 3 0 0 0-3-3Z"/><path d="M19 10v2a7 7 0 0 1-14 0v-2"/><path d="M12 19v3"/>',
  monitor: '<rect width="20" height="14" x="2" y="3" rx="2"/><path d="M8 21h8"/><path d="M12 17v4"/>',
  users: '<path d="M16 21v-2a4 4 0 0 0-4-4H6a4 4 0 0 0-4 4v2"/><circle cx="9" cy="7" r="4"/><path d="M22 21v-2a4 4 0 0 0-3-3.87"/><path d="M16 3.13a4 4 0 0 1 0 7.75"/>',
  folder: '<path d="M20 20a2 2 0 0 0 2-2V8a2 2 0 0 0-2-2h-7.9a2 2 0 0 1-1.69-.9L9.6 3.9A2 2 0 0 0 7.93 3H4a2 2 0 0 0-2 2v13a2 2 0 0 0 2 2Z"/>',
  youtube: '<path d="M2.5 17a24.12 24.12 0 0 1 0-10 2 2 0 0 1 1.4-1.4 49.56 49.56 0 0 1 16.2 0A2 2 0 0 1 21.5 7a24.12 24.12 0 0 1 0 10 2 2 0 0 1-1.4 1.4 49.55 49.55 0 0 1-16.2 0A2 2 0 0 1 2.5 17"/><path d="m10 15 5-3-5-3z"/>',
  drive: '<path d="M8 3h8l6 10.5-4 7H6l-4-7Z"/><path d="M8 3 14 13.5h8"/><path d="m2 13.5 6-10.5"/><path d="M6 20.5 12 10"/>',
  film: '<rect width="18" height="18" x="3" y="3" rx="2"/><path d="M7 3v18"/><path d="M3 7.5h4"/><path d="M3 12h18"/><path d="M3 16.5h4"/><path d="M17 3v18"/><path d="M17 7.5h4"/><path d="M17 16.5h4"/>',
  link: '<path d="M10 13a5 5 0 0 0 7.54.54l3-3a5 5 0 0 0-7.07-7.07l-1.72 1.71"/><path d="M14 11a5 5 0 0 0-7.54-.54l-3 3a5 5 0 0 0 7.07 7.07l1.71-1.71"/>',
  clock: '<circle cx="12" cy="12" r="10"/><path d="M12 6v6l4 2"/>',
  cal: '<rect width="18" height="18" x="3" y="4" rx="2"/><path d="M16 2v4"/><path d="M8 2v4"/><path d="M3 10h18"/>',
  chev: '<path d="m9 18 6-6-6-6"/>',
  more: '<circle cx="12" cy="12" r="1"/><circle cx="19" cy="12" r="1"/><circle cx="5" cy="12" r="1"/>',
  refresh: '<path d="M3 12a9 9 0 0 1 9-9 9.75 9.75 0 0 1 6.74 2.74L21 8"/><path d="M21 3v5h-5"/><path d="M21 12a9 9 0 0 1-9 9 9.75 9.75 0 0 1-6.74-2.74L3 16"/><path d="M8 16H3v5"/>',
  copy: '<rect width="14" height="14" x="8" y="8" rx="2"/><path d="M4 16c-1.1 0-2-.9-2-2V4c0-1.1.9-2 2-2h10c1.1 0 2 .9 2 2"/>',
  edit: '<path d="M12 20h9"/><path d="M16.5 3.5a2.12 2.12 0 0 1 3 3L7 19l-4 1 1-4Z"/>',
  trash: '<path d="M3 6h18"/><path d="M19 6v14c0 1-1 2-2 2H7c-1 0-2-1-2-2V6"/><path d="M8 6V4c0-1 1-2 2-2h4c1 0 2 1 2 2v2"/>',
  ext: '<path d="M15 3h6v6"/><path d="M10 14 21 3"/><path d="M18 13v6a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V8a2 2 0 0 1 2-2h6"/>',
  spark: '<path d="M9.94 15.5A2 2 0 0 0 8.5 14.06l-6.14-1.58a.5.5 0 0 1 0-.96L8.5 9.94A2 2 0 0 0 9.94 8.5l1.58-6.14a.5.5 0 0 1 .96 0l1.58 6.14a2 2 0 0 0 1.44 1.44l6.14 1.58a.5.5 0 0 1 0 .96l-6.14 1.58a2 2 0 0 0-1.44 1.44l-1.58 6.14a.5.5 0 0 1-.96 0Z"/>',
  list: '<path d="M8 6h13"/><path d="M8 12h13"/><path d="M8 18h13"/><path d="M3 6h.01"/><path d="M3 12h.01"/><path d="M3 18h.01"/>',
  check: '<path d="M20 6 9 17l-5-5"/>',
  checksq: '<path d="m9 11 3 3L22 4"/><path d="M21 12v7a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h11"/>',
  flag: '<path d="M4 15s1-1 4-1 5 2 8 2 4-1 4-1V3s-1 1-4 1-5-2-8-2-4 1-4 1z"/><path d="M4 22v-7"/>',
  help: '<circle cx="12" cy="12" r="10"/><path d="M9.09 9a3 3 0 0 1 5.83 1c0 2-3 3-3 3"/><path d="M12 17h.01"/>',
  quote: '<path d="M16 3a2 2 0 0 0-2 2v6a2 2 0 0 0 2 2 1 1 0 0 1 1 1v1a2 2 0 0 1-2 2 1 1 0 0 0-1 1v2a1 1 0 0 0 1 1 6 6 0 0 0 6-6V5a2 2 0 0 0-2-2z"/><path d="M5 3a2 2 0 0 0-2 2v6a2 2 0 0 0 2 2 1 1 0 0 1 1 1v1a2 2 0 0 1-2 2 1 1 0 0 0-1 1v2a1 1 0 0 0 1 1 6 6 0 0 0 6-6V5a2 2 0 0 0-2-2z"/>',
  image: '<rect width="18" height="18" x="3" y="3" rx="2"/><circle cx="9" cy="9" r="2"/><path d="m21 15-3.09-3.09a2 2 0 0 0-2.82 0L6 21"/>',
  text: '<path d="M17 6.1H3"/><path d="M21 12.1H3"/><path d="M15.1 18H3"/>',
  upload: '<path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4"/><path d="m17 8-5-5-5 5"/><path d="M12 3v12"/>',
  alert: '<circle cx="12" cy="12" r="10"/><path d="M12 8v4"/><path d="M12 16h.01"/>',
  send: '<path d="m22 2-7 20-4-9-9-4Z"/><path d="M22 2 11 13"/>',
  stop: '<rect width="14" height="14" x="5" y="5" rx="2"/>',
  file: '<path d="M15 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V7Z"/><path d="M14 2v4a2 2 0 0 0 2 2h4"/>',
  db: '<ellipse cx="12" cy="5" rx="9" ry="3"/><path d="M3 5v14a9 3 0 0 0 18 0V5"/><path d="M3 12a9 3 0 0 0 18 0"/>',
  hdd: '<path d="M22 12H2"/><path d="M5.45 5.11 2 12v6a2 2 0 0 0 2 2h16a2 2 0 0 0 2-2v-6l-3.45-6.89A2 2 0 0 0 16.76 4H7.24a2 2 0 0 0-1.79 1.11z"/><path d="M6 16h.01"/><path d="M10 16h.01"/>',
  music: '<path d="M9 18V5l12-2v13"/><circle cx="6" cy="18" r="3"/><circle cx="18" cy="16" r="3"/>',
  arrow: '<path d="M5 12h14"/><path d="m12 5 7 7-7 7"/>',
  play: '<polygon points="6 3 20 12 6 21 6 3"/>',
  pause: '<rect x="14" y="4" width="4" height="16" rx="1"/><rect x="6" y="4" width="4" height="16" rx="1"/>',
  gear: '<path d="M12.22 2h-.44a2 2 0 0 0-2 2v.18a2 2 0 0 1-1 1.73l-.43.25a2 2 0 0 1-2 0l-.15-.08a2 2 0 0 0-2.73.73l-.22.38a2 2 0 0 0 .73 2.73l.15.1a2 2 0 0 1 1 1.72v.51a2 2 0 0 1-1 1.74l-.15.09a2 2 0 0 0-.73 2.73l.22.38a2 2 0 0 0 2.73.73l.15-.08a2 2 0 0 1 2 0l.43.25a2 2 0 0 1 1 1.73V20a2 2 0 0 0 2 2h.44a2 2 0 0 0 2-2v-.18a2 2 0 0 1 1-1.73l.43-.25a2 2 0 0 1 2 0l.15.08a2 2 0 0 0 2.73-.73l.22-.39a2 2 0 0 0-.73-2.73l-.15-.08a2 2 0 0 1-1-1.74v-.5a2 2 0 0 1 1-1.74l.15-.09a2 2 0 0 0 .73-2.73l-.22-.38a2 2 0 0 0-2.73-.73l-.15.08a2 2 0 0 1-2 0l-.43-.25a2 2 0 0 1-1-1.73V4a2 2 0 0 0-2-2z"/><circle cx="12" cy="12" r="3"/>',
  shield: '<path d="M20 13c0 5-3.5 7.5-7.66 8.95a1 1 0 0 1-.67-.01C7.5 20.5 4 18 4 13V6a1 1 0 0 1 1-1c2 0 4.5-1.2 6.24-2.72a1.17 1.17 0 0 1 1.52 0C14.51 3.81 17 5 19 5a1 1 0 0 1 1 1z"/>',
  tag: '<path d="M12.586 2.586A2 2 0 0 0 11.172 2H4a2 2 0 0 0-2 2v7.172a2 2 0 0 0 .586 1.414l8.704 8.704a2.426 2.426 0 0 0 3.42 0l6.58-6.58a2.426 2.426 0 0 0 0-3.42z"/><circle cx="7.5" cy="7.5" r=".5" fill="currentColor"/>',
  smile: '<circle cx="12" cy="12" r="10"/><path d="M8 14s1.5 2 4 2 4-2 4-2"/><path d="M9 9h.01"/><path d="M15 9h.01"/>',
  target: '<circle cx="12" cy="12" r="10"/><circle cx="12" cy="12" r="6"/><circle cx="12" cy="12" r="2"/>',
  bolt: '<polygon points="13 2 3 14 12 14 11 22 21 10 12 10 13 2"/>',
  chevUp: '<path d="m18 15-6-6-6 6"/>',
  chevDown: '<path d="m6 9 6 6 6-6"/>',
  bug: '<path d="m8 2 1.88 1.88"/><path d="M14.12 3.88 16 2"/><path d="M9 7.13v-1a3.003 3.003 0 1 1 6 0v1"/><path d="M12 20c-3.3 0-6-2.7-6-6v-3a4 4 0 0 1 4-4h4a4 4 0 0 1 4 4v3c0 3.3-2.7 6-6 6"/><path d="M12 20v-9"/><path d="M6.53 9C4.6 8.8 3 7.1 3 5"/><path d="M6 13H2"/><path d="M3 21c0-2.1 1.7-3.9 3.8-4"/><path d="M20.97 5c0 2.1-1.6 3.8-3.5 4"/><path d="M22 13h-4"/><path d="M17.2 17c2.1.1 3.8 1.9 3.8 4"/>',
  bulb: '<path d="M15 14c.2-1 .7-1.7 1.5-2.5 1-.9 1.5-2.2 1.5-3.5A6 6 0 0 0 6 8c0 1 .2 2.2 1.5 3.5.7.7 1.3 1.5 1.5 2.5"/><path d="M9 18h6"/><path d="M10 22h4"/>',
  scale: '<path d="m16 16 3-8 3 8c-.87.65-1.92 1-3 1s-2.13-.35-3-1Z"/><path d="m2 16 3-8 3 8c-.87.65-1.92 1-3 1s-2.13-.35-3-1Z"/><path d="M7 21h10"/><path d="M12 3v18"/><path d="M3 7h2c2 0 5-1 7-2 2 1 5 2 7 2h2"/>',
  package: '<path d="m7.5 4.27 9 5.15"/><path d="M21 8a2 2 0 0 0-1-1.73l-7-4a2 2 0 0 0-2 0l-7 4A2 2 0 0 0 3 8v8a2 2 0 0 0 1 1.73l7 4a2 2 0 0 0 2 0l7-4A2 2 0 0 0 21 16Z"/><path d="m3.3 7 8.7 5 8.7-5"/><path d="M12 22V12"/>',
  history: '<path d="M3 12a9 9 0 1 0 9-9 9.75 9.75 0 0 0-6.74 2.74L3 8"/><path d="M3 3v5h5"/><path d="M12 7v5l4 2"/>',
};
// Logo thương hiệu (giữ màu gốc): Google Drive, YouTube, thư mục kiểu Finder
const BRAND = {
  drive: '<svg class="logo" viewBox="0 0 87.3 78" aria-hidden="true"><path d="m6.6 66.85 3.85 6.65c.8 1.4 1.95 2.5 3.3 3.3l13.75-23.8h-27.5c0 1.55.4 3.1 1.2 4.5z" fill="#0066da"/><path d="m43.65 25-13.75-23.8c-1.35.8-2.5 1.9-3.3 3.3l-25.4 44a9.06 9.06 0 0 0-1.2 4.5h27.5z" fill="#00ac47"/><path d="m73.55 76.8c1.35-.8 2.5-1.9 3.3-3.3l1.6-2.75 7.65-13.25c.8-1.4 1.2-2.95 1.2-4.5h-27.502l5.852 11.5z" fill="#ea4335"/><path d="m43.65 25 13.75-23.8c-1.35-.8-2.9-1.2-4.5-1.2h-18.5c-1.6 0-3.15.45-4.5 1.2z" fill="#00832d"/><path d="m59.8 53h-32.3l-13.75 23.8c1.35.8 2.9 1.2 4.5 1.2h50.8c1.6 0 3.15-.45 4.5-1.2z" fill="#2684fc"/><path d="m73.4 26.5-12.7-22c-.8-1.4-1.95-2.5-3.3-3.3l-13.75 23.8 16.15 28h27.45c0-1.55-.4-3.1-1.2-4.5z" fill="#ffba00"/></svg>',
  youtube: '<svg class="logo" viewBox="0 0 28 20" aria-hidden="true"><path d="M27.4 3.1A3.5 3.5 0 0 0 24.9.6C22.7 0 14 0 14 0S5.3 0 3.1.6A3.5 3.5 0 0 0 .6 3.1C0 5.3 0 10 0 10s0 4.7.6 6.9a3.5 3.5 0 0 0 2.5 2.5C5.3 20 14 20 14 20s8.7 0 10.9-.6a3.5 3.5 0 0 0 2.5-2.5C28 14.7 28 10 28 10s0-4.7-.6-6.9Z" fill="#ff0000"/><path d="m11.2 14.3 7.3-4.3-7.3-4.3z" fill="#fff"/></svg>',
  finder: '<svg class="logo" viewBox="0 0 24 24" aria-hidden="true"><path d="M2 6.2A2.2 2.2 0 0 1 4.2 4h4.6c.6 0 1.1.25 1.5.7L11.7 6.3h8.1A2.2 2.2 0 0 1 22 8.5v9.3a2.2 2.2 0 0 1-2.2 2.2H4.2A2.2 2.2 0 0 1 2 17.8Z" fill="#3a8ee6"/><path d="M2 9.3A1.3 1.3 0 0 1 3.3 8h17.4A1.3 1.3 0 0 1 22 9.3v8.5a2.2 2.2 0 0 1-2.2 2.2H4.2A2.2 2.2 0 0 1 2 17.8Z" fill="#6cb4f7"/></svg>',
  github: '<svg class="logo" viewBox="0 0 16 16" aria-hidden="true"><path fill="currentColor" d="M8 0c4.42 0 8 3.58 8 8a8.013 8.013 0 0 1-5.45 7.59c-.4.08-.55-.17-.55-.38 0-.27.01-1.13.01-2.2 0-.75-.25-1.23-.54-1.48 1.78-.2 3.65-.88 3.65-3.95 0-.88-.31-1.59-.82-2.15.08-.2.36-1.02-.08-2.12 0 0-.67-.22-2.2.82-.64-.18-1.32-.27-2-.27-.68 0-1.36.09-2 .27-1.53-1.03-2.2-.82-2.2-.82-.44 1.1-.16 1.92-.08 2.12-.51.56-.82 1.28-.82 2.15 0 3.06 1.86 3.75 3.64 3.95-.23.2-.44.55-.51 1.07-.46.21-1.61.55-2.33-.66-.15-.24-.6-.83-1.23-.82-.67.01-.27.38.01.53.34.19.73.9.82 1.13.16.45.68 1.31 2.69.94 0 .67.01 1.3.01 1.49 0 .21-.15.45-.55.38A7.995 7.995 0 0 1 0 8c0-4.42 3.58-8 8-8Z"/></svg>',
};
const ico = n => BRAND[n] || `<svg viewBox="0 0 24 24">${I[n] || ''}</svg>`;

// ---------------------------------------------------------------- helpers
const $ = s => document.querySelector(s);
const $$ = s => [...document.querySelectorAll(s)];
const esc = s => String(s ?? '').replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
const fmtTs = ms => { const s = Math.floor((ms || 0) / 1000), h = Math.floor(s / 3600), m = Math.floor(s % 3600 / 60), x = s % 60; return (h ? h + ':' + String(m).padStart(2, '0') : m) + ':' + String(x).padStart(2, '0'); };
const parseTs = t => String(t || '0').split(':').reduce((a, x) => a * 60 + (+x || 0), 0) * 1000;
const fmtDur = s => { s = Math.round(s || 0); if (!s) return '—'; if (s < 60) return t('durSec', { s }); const h = Math.floor(s / 3600), m = Math.round(s % 3600 / 60); return h ? (m ? t('durHrMin', { h, m }) : t('durHr', { h })) : t('durMin', { m }); };
const fmtDurShort = s => { s = Math.round(s || 0); if (!s) return '—'; if (s < 60) return t('durSec', { s }); const h = Math.floor(s / 3600), m = Math.round(s % 3600 / 60); return h ? t('durShortHrMin', { h, m: String(m).padStart(2, '0') }) : t('durMin', { m }); };
const fmtSize = b => b >= 1e9 ? (b / 1e9).toFixed(1) + ' GB' : b >= 1e6 ? (b / 1e6).toFixed(1) + ' MB' : b >= 1e3 ? Math.round(b / 1e3) + ' KB' : (b || 0) + ' B';
const fmtDateTime = ts => {
  if (!ts) return '—';
  const d = new Date(ts * 1000), p = n => String(n).padStart(2, '0');
  return `${fmtDate(`${d.getFullYear()}-${p(d.getMonth() + 1)}-${p(d.getDate())}`)} ${p(d.getHours())}:${p(d.getMinutes())}`;
};
const fmtDate = d => { if (!d) return '—'; const [y, m, dd] = d.split('-'); if (!dd) return d; return LANG === 'en' ? `${y}-${m.padStart(2, '0')}-${dd.padStart(2, '0')}` : `${dd.padStart(2, '0')}/${m.padStart(2, '0')}/${y}`; };
const PALETTE = ['#6366f1', '#ec4899', '#f59e0b', '#10b981', '#06b6d4', '#8b5cf6', '#ef4444', '#84cc16', '#0ea5e9', '#f97316'];
const hash = s => { let h = 0; for (const c of String(s)) h = (h * 31 + c.charCodeAt(0)) | 0; return Math.abs(h); };
const colorOf = s => PALETTE[hash(s) % PALETTE.length];
const initials = n => { const b = String(n || '?').replace(/^(Người nói|Speaker)\s*/i, '').split(/\s+[–—(-]\s*|[,(]/)[0]; return b.split(/\s+/).filter(Boolean).slice(-2).map(w => w[0]).join('').toUpperCase().slice(0, 2) || '?'; };
const shortName = n => String(n || '').split(/\s+[–—(-]\s*|[,(]/)[0].trim();
const avatar = (key, name, cls = '') => `<span class="avatar ${cls}" style="background:${colorOf(key)}" title="${esc(name)}">${esc(initials(name))}</span>`;
function fold(s) { return String(s).normalize('NFD').replace(/[\u0300-\u036f]/g, '').replace(/đ/g, 'd').replace(/Đ/g, 'D').toLowerCase(); }
// Đường dẫn bộ sưu tập gọn, không dấu: #/bo-suu-tap/thu-nghiem
const collSlug = name => fold(name || '').replace(/[^a-z0-9]+/g, '-').replace(/^-|-$/g, '') || 'chua-phan-loai';
const collHref = name => '#/bo-suu-tap/' + collSlug(name);
const collFromSlug = slug => { const c = S.colls.find(x => collSlug(x.name) === slug); return c ? c.name : slug === 'chua-phan-loai' ? '' : slug; };
function foldMap(text) { let f = '', map = []; for (let i = 0; i < text.length; i++) for (const ch of fold(text[i])) { f += ch; map.push(i); } return [f, map]; }
function highlight(text, q) {
  text = String(text || ''); const words = fold(q || '').split(/\s+/).filter(w => w.length > 1);
  if (!words.length) return esc(text);
  const [f, map] = foldMap(text), mk = new Array(text.length).fill(false);
  for (const w of words) { let i = f.indexOf(w); while (i >= 0) { for (let k = i; k < i + w.length; k++) mk[map[k]] = true; i = f.indexOf(w, i + 1); } }
  let o = '', on = false; for (let i = 0; i < text.length; i++) { if (mk[i] !== on) { o += mk[i] ? '<mark>' : '</mark>'; on = mk[i]; } o += esc(text[i]); }
  return o + (on ? '</mark>' : '');
}
function snippet(text, q, len = 360) {
  const words = fold(q || '').split(/\s+/).filter(w => w.length > 1), [f, map] = foldMap(text);
  let pos = -1; for (const w of words) { const i = f.indexOf(w); if (i >= 0 && (pos < 0 || i < pos)) pos = i; }
  if (pos < 0) return text.slice(0, len);
  const st = Math.max(0, map[pos] - 100); return (st ? '…' : '') + text.slice(st, st + len) + (st + len < text.length ? '…' : '');
}
function md(src) {
  const inl = s => esc(s).replace(/\*\*(.+?)\*\*/g, '<b>$1</b>').replace(/(^|[^*])\*([^*]+)\*/g, '$1<i>$2</i>').replace(/`([^`]+)`/g, '<code>$1</code>');
  const out = []; let list = null;
  for (const raw of String(src || '').split('\n')) {
    const line = raw.trimEnd(), h = line.match(/^#{1,6}\s+(.*)/), li = line.match(/^\s*[-*•]\s+(.*)/), ol = line.match(/^\s*\d+[.)]\s+(.*)/);
    if (li || ol) { const tag = li ? 'ul' : 'ol'; if (list !== tag) { if (list) out.push(`</${list}>`); out.push(`<${tag}>`); list = tag; } out.push(`<li>${inl((li || ol)[1])}</li>`); continue; }
    if (list) { out.push(`</${list}>`); list = null; }
    if (h) out.push(`<h3>${inl(h[1])}</h3>`); else if (line.trim()) out.push(`<p>${inl(line)}</p>`);
  }
  if (list) out.push(`</${list}>`);
  return out.join('');
}
async function api(path, opt = {}) {
  if (opt.json !== undefined) { opt.body = JSON.stringify(opt.json); opt.headers = { 'Content-Type': 'application/json' }; opt.method = opt.method || 'POST'; }
  const r = await fetch(path, opt);
  if (!r.ok) { let t = await r.text(); try { t = JSON.parse(t).detail || t; } catch (e) { } throw new Error(t || ('HTTP ' + r.status)); }
  return (r.headers.get('content-type') || '').includes('json') ? r.json() : r.text();
}
function toast(msg, type = '', ms = 3200) { const el = document.createElement('div'); el.className = 'toast ' + type; el.textContent = msg; $('#toasts').appendChild(el); setTimeout(() => el.remove(), ms); }

const STEPS = ['queued', 'downloading', 'extracting_images', 'preparing', 'uploading', 'transcribing', 'summarizing'];
const ACTIVE = new Set(STEPS);
const RUNNING = new Set(STEPS.slice(1));
const stLabel = st => t('st_' + st);
const SRC_ICO = { youtube: 'youtube', gdrive: 'drive', recording: 'mic', file: 'film', upload: 'upload', url: 'link', document: 'file' };
const srcInfo = k => [SRC_ICO[k] || 'file', SRC_ICO[k] ? t('src_' + k) : ''];
const typeLabel = k => { if (!k) return ''; const key = 'type_' + k; return Object.prototype.hasOwnProperty.call(I18N.vi, key) ? t(key) : ''; };
function badge(st, prog) {
  if (st === 'done') return `<span class="badge done">${ico('check')}${t('st_done')}</span>`;
  if (st === 'error') return `<span class="badge error">${ico('alert')}${t('st_error')}</span>`;
  if (st === 'queued') return `<span class="badge queued">${ico('clock')}${stLabel('queued')}</span>`;
  if (RUNNING.has(st)) {
    const pct = prog && prog.pct != null ? ` ${prog.pct}%` : '';
    return `<span class="badge active"><span class="spin"></span>${stLabel(st)}${pct}</span>`;
  }
  return `<span class="badge">${esc(stLabel(st) || st || '')}</span>`;
}
async function setLang(l) {
  if (l !== 'vi' && l !== 'en') return;
  LANG = l;
  localStorage.setItem('ui_lang', l);
  applyStaticI18n();
  render();
  try { await api('/api/settings', { json: { ui_lang: l } }); } catch (e) { }
}
const miniProgress = st => { const i = STEPS.indexOf(st); return `<div class="mini-progress">${STEPS.map((_, k) => `<i class="${k < i ? 'on' : k === i ? 'cur' : ''}"></i>`).join('')}</div>`; };

// ---------------------------------------------------------------- state & router
const S = { status: null, colls: [], items: [], filter: 'all', type: '', sort: localStorage.getItem('libSort') === 'added' ? 'added' : 'date', q: '', page: 1, pageSize: 50, lastColl: undefined, item: null, chat: [], scan: null, recMode: localStorage.getItem('recMode') || 'online', follow: true, editLine: null, update: null, about: null };
function route() { const h = location.hash.replace(/^#\/?/, ''); const [name, ...rest] = h.split('/'); return { name: name || 'library', arg: rest.map(decodeURIComponent).join('/') }; }
window.addEventListener('hashchange', () => { closePalette(); closeLightbox(); $('#main').scrollTop = 0; render(); });

async function render() {
  const r = route(); renderNav(r); clearTimeout(S.itemTimer); stopPlayerPoll(); closeSpkPop(); S.editLine = null;
  const m = $('#main');
  try {
    if (r.name === 'item') await viewItem(m, r.arg);
    else if (r.name === 'add') viewAdd(m);
    else if (r.name === 'record') viewRecord(m);
    else if (r.name === 'ask') viewAsk(m);
    else if (r.name === 'search') viewSearch(m);
    else if (r.name === 'storage') await viewStorage(m);
    else if (r.name === 'settings') await viewSettings(m);
    else if (r.name === 'c') { location.replace(collHref(r.arg)); return; }  // đường dẫn cũ #/c/<tên>
    else await viewLibrary(m, r.name === 'bo-suu-tap' ? collFromSlug(r.arg) : null);
  } catch (e) { m.innerHTML = `<div class="page"><div class="notice error">${ico('alert')}<div>${esc(e.message)}</div></div></div>`; }
  if (r.name === 'settings') while (_afterSettings.length) _afterSettings.shift()();
}

// ---------------------------------------------------------------- sidebar
function renderNav(r) {
  applyStaticI18n();
  const total = S.colls.reduce((a, c) => a + c.count, 0), rec = S.status?.recorder;
  const cur = r.name === 'bo-suu-tap' || r.name === 'item' ? '' : r.name;
  const live = rec?.active ? `<span class="live-pill"><i></i>${fmtTs(rec.elapsed * 1000)}</span>` : '';
  const nav = [['record', 'mic', t('navRecord'), live], ['library', 'library', t('navLibrary'), `<span class="count">${total}</span>`],
    ['add', 'download', t('navAdd'), ''], ['ask', 'chat', t('navAsk'), ''], ['search', 'search', t('navSearch'), '']];
  $('#nav').innerHTML = nav.map(([k, ic, l, x]) => `<a href="#/${k === 'library' ? '' : k}" class="${cur === k ? 'on' : ''}" title="${esc(l)}">${ico(ic)}<span class="lbl">${l}</span>${x}</a>`).join('');
  $('#colls').innerHTML = S.colls.length ? S.colls.map(c => `<a href="${collHref(c.name)}" class="${r.name === 'bo-suu-tap' && r.arg === collSlug(c.name) ? 'on' : ''}" title="${esc(c.name)}">
    <span class="dot" style="background:${colorOf(c.name)}"></span><span class="name">${esc(c.name || t('uncategorized'))}</span><span class="count">${c.count}</span></a>`).join('') : `<div class="empty">${t('noneYet')}</div>`;
  const ver = S.about?.version;
  const hasUpd = !!(S.update?.available && S.update.latest && !S.update.skipped);
  const verTitle = hasUpd ? t('updAvailable', { v: S.update.latest }) : ver ? t('sideVersionTitle', { v: ver }) : '';
  const verBtn = ver
    ? `<button type="button" class="side-ver${hasUpd ? ' has-upd' : ''}" id="sideVer" title="${esc(verTitle)}" onclick="onSideVersionClick()">${hasUpd ? '<i class="upd-dot" aria-hidden="true"></i>' : ''}<span>v${esc(ver)}</span></button>`
    : '';
  $('#sideFoot').innerHTML = `<a href="#/settings" class="${cur === 'settings' ? 'on' : ''}" title="${esc(t('navSettings'))}">${ico('gear')}<span class="lbl">${t('navSettings')}</span></a>
    <a href="#/storage" class="${cur === 'storage' ? 'on' : ''}" title="${esc(t('navStorage'))}">${ico('hdd')}<span class="lbl">${t('navStorage')}</span></a>
    <div class="side-foot-row">
      <div class="lang-toggle" role="group" aria-label="Language"><button type="button" class="${LANG === 'vi' ? 'on' : ''}" onclick="setLang('vi')">VI</button><button type="button" class="${LANG === 'en' ? 'on' : ''}" onclick="setLang('en')">EN</button></div>
      ${verBtn}
    </div>`;
  const st = S.status;
  if (st) {
    const c = st.counts || {}, act = STEPS.reduce((a, k) => a + (c[k] || 0), 0);
    const nextHtml = (st.api_key ? '' : `<a class="warn" href="#/settings">${t('warnNoKey')}</a>`) +
      (act ? `<div class="act"><span class="spin"></span>${t('nProcessing', { n: act })}</div>` : '');
    if ($('#sideStatus').innerHTML !== nextHtml) $('#sideStatus').innerHTML = nextHtml;
  }
  drawUpdateNotice();
}

// ---------------------------------------------------------------- updates
const _afterSettings = [];
let _updShownVersion = null;
let _updRetryTimer = 0;
function updateNotes(u) {
  const n = u?.notes;
  if (!n) return '';
  if (typeof n === 'string') return n.trim();
  return String(n[LANG] || n.vi || n.en || '').trim();
}
function fmtPublishedAt(s) {
  if (!s) return '';
  const raw = String(s).trim();
  const d = new Date(/^\d{4}-\d{2}-\d{2}$/.test(raw) ? raw + 'T12:00:00' : raw);
  if (Number.isNaN(d.getTime())) return '';
  try { return new Intl.DateTimeFormat(LANG === 'vi' ? 'vi-VN' : 'en-US', { dateStyle: 'medium' }).format(d); }
  catch (e) { return ''; }
}
function notifyNativeUpdate() {
  try { Promise.resolve(window.webkit?.messageHandlers?.notetaker?.postMessage({ action: 'refreshUpdate' })).catch(() => { }); }
  catch (e) { }
}
function isUserBusy() {
  if ($('.modal-bg') || $('#paletteBg')?.classList.contains('on') || $('#lightbox')?.classList.contains('on')) return true;
  const a = document.activeElement;
  if (!a) return false;
  const tag = a.tagName;
  return tag === 'INPUT' || tag === 'TEXTAREA' || tag === 'SELECT' || a.isContentEditable;
}
function downloadUpdate(url) {
  if (!url) return;
  window.open(url, '_blank', 'noopener');
  toast(t('toastUpdDownload'), '', 6000);
}
function dismissUpdate(v) {
  if (v) localStorage.setItem('updDismissed', v);
  drawUpdateNotice();
}
function syncSideVersion() {
  const btn = $('#sideVer');
  if (!btn || !S.about?.version) return;
  const hasUpd = !!(S.update?.available && S.update.latest && !S.update.skipped);
  btn.classList.toggle('has-upd', hasUpd);
  btn.title = hasUpd ? t('updAvailable', { v: S.update.latest }) : t('sideVersionTitle', { v: S.about.version });
  const nextHtml = `${hasUpd ? '<i class="upd-dot" aria-hidden="true"></i>' : ''}<span>v${esc(S.about.version)}</span>`;
  if (btn.innerHTML !== nextHtml) btn.innerHTML = nextHtml;
}
async function goAbout() {
  if (route().name !== 'settings') {
    await new Promise(resolve => { _afterSettings.push(resolve); location.hash = '#/settings'; });
  } else if (!$('#aboutGroup')) {
    await new Promise(resolve => { _afterSettings.push(resolve); });
  }
  const smooth = !window.matchMedia('(prefers-reduced-motion: reduce)').matches;
  $('#aboutGroup')?.scrollIntoView({ behavior: smooth ? 'smooth' : 'auto', block: 'end' });
}
function onSideVersionClick() {
  if (S.update?.available && S.update.latest && !S.update.skipped) openUpdateDialog(S.update);
  else goAbout();
}
function openUpdateDialog(u) {
  if (!u?.available || !u.latest || $('.upd-modal')) return;
  clearTimeout(_updRetryTimer);
  _updRetryTimer = 0;
  const prevFocus = document.activeElement;
  const pub = fmtPublishedAt(u.published_at);
  const sub = t('updCurrent', { v: u.current || '' }) + (pub ? ' · ' + pub : '');
  const lines = updateNotes(u).split(/\r?\n/).map(l => l.replace(/^\s*[-*•]\s+/, '').trim()).filter(Boolean);
  const notesHtml = lines.length
    ? `<ul class="upd-dlg-list">${lines.map(l => `<li>${esc(l)}</li>`).join('')}</ul>`
    : `<p class="upd-dlg-empty small muted">${esc(t('updNoNotes'))}</p>`;
  const linkHtml = u.release_url
    ? `<a class="upd-dlg-link" href="${esc(u.release_url)}" target="_blank" rel="noopener">${esc(t('updFullNotes'))}${ico('ext')}</a>`
    : '';
  const el = document.createElement('div');
  el.className = 'modal-bg';
  el.innerHTML = `<div class="modal upd-modal" role="dialog" aria-modal="true" aria-labelledby="updDlgTitle">
    <div class="upd-dlg-head">
      <span class="upd-dlg-ico" aria-hidden="true">${ico('download')}</span>
      <div class="grow">
        <h3 id="updDlgTitle">${esc(t('updDlgTitle', { v: u.latest }))}</h3>
        <div class="small muted">${esc(sub)}</div>
      </div>
    </div>
    <div class="upd-dlg-sec">${esc(t('updWhatsNew'))}</div>
    <div class="upd-dlg-notes">${notesHtml}</div>
    ${linkHtml}
    <div class="modal-foot upd-dlg-foot">
      <button type="button" class="btn ghost upd-dlg-skip" id="updDlgSkip">${esc(t('btnSkipVersion'))}</button>
      <div class="upd-dlg-acts">
        <button type="button" class="btn" id="updDlgLater">${esc(t('btnRemindLater'))}</button>
        <button type="button" class="btn accent" id="updDlgDl">${ico('download')}<span>${esc(t('btnDownloadUpdate'))}</span></button>
      </div>
    </div></div>`;
  const close = () => {
    _updShownVersion = u.latest;
    el.remove();
    document.removeEventListener('keydown', onKey);
    if (prevFocus && document.contains(prevFocus)) prevFocus.focus?.();
  };
  const onKey = e => { if (e.key === 'Escape') { e.preventDefault(); close(); } };
  el.onclick = e => { if (e.target === el) close(); };
  document.addEventListener('keydown', onKey);
  document.body.appendChild(el);
  el.querySelector('#updDlgLater').onclick = close;
  const dlBtn = el.querySelector('#updDlgDl');
  dlBtn.onclick = () => { downloadUpdate(u.url); close(); };
  const skipBtn = el.querySelector('#updDlgSkip');
  skipBtn.onclick = async () => {
    skipBtn.disabled = true;
    try {
      await api('/api/settings', { json: { skipped_update: u.latest } });
      if (S.update && S.update.latest === u.latest) S.update.skipped = true;
      drawUpdateNotice();
      toast(t('toastUpdSkipped', { v: u.latest }));
      notifyNativeUpdate();
      close();
    } catch (e) {
      toast(e.message, 'error');
      skipBtn.disabled = false;
    }
  };
  dlBtn.focus();
}
function maybeAutoOpenUpdate(u) {
  clearTimeout(_updRetryTimer);
  _updRetryTimer = 0;
  if (!u?.available || !u.latest || u.skipped || _updShownVersion === u.latest) return;
  if (isUserBusy()) {
    _updRetryTimer = setTimeout(() => maybeAutoOpenUpdate(S.update), 30 * 1000);
    return;
  }
  openUpdateDialog(u);
}
function drawUpdateNotice() {
  syncSideVersion();
  const foot = $('#sideFoot'); if (!foot) return;
  let el = $('#updNotice');
  if (!el) {
    el = document.createElement('div');
    el.id = 'updNotice';
    el.className = 'upd-notice';
    foot.parentNode.insertBefore(el, foot);
  }
  const u = S.update;
  const show = !!(u?.available && u.latest && !u.skipped && localStorage.getItem('updDismissed') !== u.latest);
  if (!show) {
    if (el.dataset.key) { el.dataset.key = ''; el.innerHTML = ''; }
    return;
  }
  const notes = updateNotes(u);
  // Skip redundant DOM rebuilds during periodic nav ticks so button focus stays intact
  const key = `${LANG}|${u.latest}|${u.current || ''}|${u.url || ''}|${notes}`;
  if (el.dataset.key === key) return;
  el.dataset.key = key;
  el.innerHTML = `<div class="card upd-card">
    <button type="button" class="upd-body-btn" title="${esc(t('updViewDetails'))}">
      <div class="upd-head">
        <span class="upd-ico" aria-hidden="true">${ico('download')}</span>
        <div class="upd-titles">
          <div class="upd-title">${esc(t('updAvailable', { v: u.latest }))}</div>
          <div class="small muted">${esc(t('updCurrent', { v: u.current || '' }))}</div>
        </div>
      </div>
      ${notes ? `<div class="upd-notes small muted">${esc(notes)}</div>` : ''}
    </button>
    <div class="upd-acts">
      <button type="button" class="btn sm accent upd-dl" title="${esc(t('updAvailable', { v: u.latest }))}" aria-label="${esc(t('btnDownloadUpdate'))} ${esc(u.latest)}">${ico('download')}<span>${esc(t('btnDownloadUpdate'))}</span></button>
      <button type="button" class="btn sm upd-later">${esc(t('btnLater'))}</button>
    </div>
  </div>`;
  el.querySelector('.upd-body-btn').onclick = () => openUpdateDialog(u);
  el.querySelector('.upd-dl').onclick = () => downloadUpdate(u.url);
  el.querySelector('.upd-later').onclick = () => dismissUpdate(u.latest);
}
async function checkUpdate(force = false) {
  try {
    S.update = await api('/api/update' + (force ? '?force=1' : ''));
    drawUpdateNotice();
    if (!force) maybeAutoOpenUpdate(S.update);
    return S.update;
  } catch (e) {
    if (force) {
      S.update = { ...(S.update || {}), available: false, error: e.message || 'error' };
      drawUpdateNotice();
      if (!$('#updStatus')) toast(t('updError'), 'error');
      return S.update;
    }
    return null;
  }
}
function renderUpdStatus(u) {
  const el = $('#updStatus'); if (!el) return;
  if (!u) { el.innerHTML = ''; return; }
  if (u.checking) {
    el.innerHTML = `<div class="upd-st-line muted"><span class="spin"></span><span>${esc(t('updChecking'))}</span></div>`;
    return;
  }
  if (u.error) {
    el.innerHTML = `<div class="upd-st-line upd-st-err">${esc(t('updError'))}</div>`;
    return;
  }
  if (u.available) {
    const notes = updateNotes(u);
    el.innerHTML = `<div class="upd-st-line upd-st-avail"><span>${esc(t('updAvailable', { v: u.latest }))}</span>`
      + (u.url ? `<button type="button" class="btn sm accent" id="updDlInline">${esc(t('btnDownloadUpdate'))}</button>` : '')
      + `<button type="button" class="btn sm" id="updDetailsInline">${esc(t('updViewDetails'))}</button>`
      + `</div>${notes ? `<div class="upd-st-notes small muted">${esc(notes)}</div>` : ''}`;
    const dl = el.querySelector('#updDlInline');
    if (dl) dl.onclick = () => downloadUpdate(u.url);
    const det = el.querySelector('#updDetailsInline');
    if (det) det.onclick = () => openUpdateDialog(u);
    return;
  }
  el.innerHTML = `<div class="upd-st-line muted">${esc(t('updUpToDate'))}</div>`;
}
async function runUpdateCheck() {
  const btn = $('#updCheck');
  if (!btn || btn.disabled) return;
  btn.disabled = true;
  renderUpdStatus({ checking: true });
  const u = await checkUpdate(true);
  if ($('#updCheck')) $('#updCheck').disabled = false;
  renderUpdStatus(u || { error: true });
  if (u?.available) openUpdateDialog(u);
}
window.checkUpdateNow = async () => {
  await goAbout();
  if ($('#updCheck')) await runUpdateCheck();
};
window.showUpdateDialog = async () => {
  if (!S.update?.available) await checkUpdate(true);
  if (S.update?.available) { openUpdateDialog(S.update); return; }
  await window.checkUpdateNow();
};
async function refreshStatus() {
  const [st, cs] = await Promise.all([api('/api/status'), api('/api/collections')]);
  const changed = JSON.stringify(st.counts) !== JSON.stringify(S.status?.counts);
  if (!S.langSynced && (st.ui_lang === 'vi' || st.ui_lang === 'en') && !localStorage.getItem('ui_lang')) {
    LANG = st.ui_lang;
    applyStaticI18n();
  }
  S.langSynced = true;
  S.status = st; S.colls = cs; renderNav(route()); return changed;
}

// ---------------------------------------------------------------- library
function groupOf(i) {
  const d = i.recorded_at && S.sort !== 'added' ? new Date(i.recorded_at + 'T12:00:00') : new Date((i.created_at || 0) * 1000);
  const now = new Date(), day = 864e5, diff = Math.floor((new Date(now.toDateString()) - new Date(d.toDateString())) / day);
  if (diff <= 0) return t('today'); if (diff === 1) return t('yesterday'); if (diff < 7) return t('last7d'); if (diff < 31) return t('last30d');
  return t('monthYear', { m: d.getMonth() + 1, y: d.getFullYear() });
}
async function viewLibrary(m, coll) {
  if (S.lastColl !== coll) { S.page = 1; S.lastColl = coll; }
  S.items = await api('/api/items' + (coll !== null ? '?collection=' + encodeURIComponent(coll) : ''));
  const its = S.items, done = its.filter(i => i.status === 'done');
  const typeCounts = {};
  for (const i of its) { if (typeLabel(i.type)) typeCounts[i.type] = (typeCounts[i.type] || 0) + 1; }
  const types = Object.keys(typeCounts).sort((a, b) => typeCounts[b] - typeCounts[a]);
  if (S.type && !typeCounts[S.type]) S.type = '';
  const stat = (ic, k, v) => `<div class="stat"><div class="k">${ico(ic)}${k}</div><div class="v">${v}</div></div>`;
  const chips = coll === null && S.colls.length > 1 ? `<div class="coll-strip">${S.colls.map(c => `<a class="coll-chip" href="${collHref(c.name)}">
      <span class="dot" style="background:${colorOf(c.name)}"></span>${esc(c.name || t('uncategorized'))}<span class="n">${c.count}</span></a>`).join('')}</div>` : '';
  m.innerHTML = `<div class="page">
    ${coll !== null ? `<div class="crumbs"><a href="#/">${t('navLibrary')}</a>${ico('chev')}<span>${t('crumbCollection')}</span></div>` : ''}
    <div class="head lib-head"><div class="grow"><h1>${coll !== null ? `<span class="dot big" style="background:${colorOf(coll)}"></span>` + esc(coll || t('uncategorized')) : t('navLibrary')}</h1></div>
      ${coll ? `<a class="btn" href="/api/export?collection=${encodeURIComponent(coll)}" target="_blank">${ico('file')}${t('exportBundle')}</a>
        <button type="button" class="btn icon" title="${esc(t('renameCollBtn'))}" onclick="renameCollModal(${esc(JSON.stringify(coll))})">${ico('edit')}</button>
        <button type="button" class="btn icon ghost-danger" title="${esc(t('deleteCollBtn'))}" onclick="deleteCollConfirm(${esc(JSON.stringify(coll))})">${ico('trash')}</button>` : ''}
      <a class="btn" href="#/add">${ico('download')}${t('btnImport')}</a><a class="btn primary" href="#/record">${ico('mic')}${t('navRecord')}</a></div>
    ${its.length ? `<div class="stats">${stat('list', t('statRecordings'), its.length)}${stat('clock', t('statDuration'), fmtDurShort(its.reduce((a, i) => a + (i.duration || 0), 0)))}
      ${stat('checksq', t('statTasks'), done.reduce((a, i) => a + (i.n_actions || 0), 0))}${stat('image', t('statFrames'), done.reduce((a, i) => a + (i.n_frames || 0), 0))}</div>
    ${chips}
    ${keyBanner()}
    <div class="lib-tools"><div class="search">${ico('search')}<input class="input" id="libq" placeholder="${esc(t('filterPlaceholder'))}" value="${esc(S.q)}"></div>
      <div class="seg" id="seg">${[['all', t('filterAll')], ['active', t('filterActive')], ['error', t('filterError')]].map(([k, l]) => `<button data-k="${k}" class="${S.filter === k ? 'on' : ''}">${l}</button>`).join('')}</div>
      <select class="input${types.length ? '' : ' hidden'}" id="libType" aria-label="${esc(t('filterTypeLabel'))}"><option value="">${esc(t('filterAllTypes'))}</option>${types.map(k => `<option value="${esc(k)}" ${S.type === k ? 'selected' : ''}>${esc(typeLabel(k))} (${typeCounts[k]})</option>`).join('')}</select>
      <select class="input" id="libSort" aria-label="${esc(t('sortLabel'))}">${[['date', t('sortByDate')], ['added', t('sortByAdded')]].map(([k, l]) => `<option value="${k}" ${S.sort === k ? 'selected' : ''}>${esc(l)}</option>`).join('')}</select></div>` : ''}
    ${its.length ? '' : keyBanner()}${errorBar(its, coll)}
    <div id="list"></div></div>`;
  if (its.length) {
    $('#libq').oninput = e => { S.q = e.target.value; S.page = 1; drawList(); };
    $$('#seg button').forEach(b => b.onclick = () => { S.filter = b.dataset.k; S.page = 1; $$('#seg button').forEach(x => x.classList.toggle('on', x === b)); drawList(); });
    $('#libType').onchange = e => { S.type = e.target.value; S.page = 1; drawList(); };
    $('#libSort').onchange = e => { S.sort = e.target.value; localStorage.setItem('libSort', S.sort); S.page = 1; drawList(); };
  }
  drawList();
}
const isLoginErr = e => /Google Drive này là riêng tư|cần đăng nhập tài khoản Google/.test(e || '');
function goConnect() { S.addMode = 'drive'; S.gForm = true; location.hash = '#/add'; }
function errorBar(its, coll) {
  const errs = its.filter(i => i.status === 'error'); if (!errs.length) return '';
  const login = errs.filter(i => isLoginErr(i.error)).length, other = errs.length - login;
  const msg = login && !other ? t('errLoginOnly', { n: login })
    : login ? t('errLoginMixed', { total: errs.length, login }) : t('errGeneric', { total: errs.length });
  return `<div class="banner error lib-errors">${ico('alert')}<div class="grow">${msg}</div><div class="banner-acts">
    ${login ? `<button class="btn sm accent" onclick="goConnect()">${ico('link')}${t('btnConnectGoogle')}</button>` : ''}
    <button class="btn sm" onclick="retryAll(${coll !== null ? esc(JSON.stringify(coll)) : 'null'})">${ico('refresh')}${t('btnRetryAll')}</button>
    <button class="btn sm ghost-danger" onclick="deleteErrors(${coll !== null ? esc(JSON.stringify(coll)) : 'null'}, ${errs.length})">${ico('trash')}${t('btnDeleteErrors')}</button></div></div>`;
}
async function retryAll(coll) {
  const r = await api('/api/retry-errors' + (coll !== null ? '?collection=' + encodeURIComponent(coll) : ''), { method: 'POST' });
  toast(t('toastRetried', { n: r.retried })); await refreshStatus(); render();
}
async function deleteErrors(coll, count) {
  if (!confirm(t('confirmDeleteErrors', { n: count }))) return;
  const r = await api('/api/errors' + (coll !== null ? '?collection=' + encodeURIComponent(coll) : ''), { method: 'DELETE' });
  toast(t('toastDeletedErrors', { n: r.deleted }));
  if (S.filter === 'error') S.filter = 'all';
  await refreshStatus(); render();
}
function drawList() {
  const el = $('#list'); if (!el) return;
  if (!S.items.length) {
    el.innerHTML = `<div class="card empty"><div class="ico">${ico('spark')}</div><h3>${t('emptyTitle')}</h3>
      <p>${t('emptyDesc')}</p>
      <div class="row" style="justify-content:center"><a class="btn" href="#/add">${ico('download')}${t('btnImport')}</a><a class="btn primary" href="#/record">${ico('mic')}${t('navRecord')}</a></div></div>`;
    return;
  }
  const q = fold(S.q.trim());
  const rows = S.items.filter(i => (S.filter === 'all' || (S.filter === 'active' ? ACTIVE.has(i.status) : i.status === 'error'))
    && (!S.type || i.type === S.type)
    && (!q || fold(`${i.recap_title || ''} ${i.title || ''} ${i.collection || ''}`).includes(q)));
  if (!rows.length) { el.innerHTML = `<div class="card empty"><p>${t('noMatch')}</p></div>`; return; }
  const added = S.sort === 'added';
  if (added) rows.sort((a, b) => (b.created_at || 0) - (a.created_at || 0));
  const pages = Math.max(1, Math.ceil(rows.length / S.pageSize));
  if (S.page > pages) S.page = pages;
  const start = (S.page - 1) * S.pageSize, slice = rows.slice(start, start + S.pageSize);
  let html = `<div class="table"><div class="thead"><span>${t('colName')}</span><span>${t('colCollection')}</span><span>${t('colDuration')}</span><span>${t(added ? 'colAdded' : 'colDate')}</span><span>${t('colStatus')}</span></div>`, g = null;
  for (const i of slice) {
    const gg = groupOf(i); if (gg !== g) { html += `<div class="group">${gg}</div>`; g = gg; }
    const [ic, label] = srcInfo(i.source_type);
    const tl = i.status === 'done' ? typeLabel(i.type) : '';
    const sub = i.error ? `<span class="err">${esc(i.error)}</span>` : i.status === 'done' && i.tldr ? esc(i.tldr)
      : ACTIVE.has(i.status) ? '' : esc(label);
    html += `<a class="trow" href="#/item/${i.id}">
      <div class="title"><span class="src ${i.source_type}" title="${label}">${ico(ic)}</span><div style="min-width:0">
        <div class="t-line"><span class="t clamp1">${esc(i.recap_title || i.title)}</span>${tl ? `<span class="tag">${esc(tl)}</span>` : ''}</div>
        ${sub ? `<div class="d clamp1">${sub}</div>` : ''}${RUNNING.has(i.status) ? miniProgress(i.status) : ''}</div></div>
      <div class="cell clamp1">${i.collection
        ? `<span class="coll-cell"><span class="coll-pill link" role="link" tabindex="0" title="${esc(t('openCollectionTitle', { name: i.collection }))}" onclick="event.preventDefault();event.stopPropagation();location.hash='${collHref(i.collection)}'"><span class="dot" style="background:${colorOf(i.collection)}"></span><span class="clamp1">${esc(i.collection)}</span></span><button type="button" class="coll-edit-btn" title="${esc(t('collChangeTitle'))}" onclick="event.preventDefault();event.stopPropagation();openCollPicker('${i.id}',${esc(JSON.stringify(i.collection))},${esc(JSON.stringify(i.recap_title || i.title))})">${ico('edit')}</button></span>`
        : `<button type="button" class="coll-add" onclick="event.preventDefault();event.stopPropagation();openCollPicker('${i.id}','',${esc(JSON.stringify(i.recap_title || i.title))})">${ico('plus')}${t('btnAssignColl')}</button>`}</div>
      <div class="cell">${fmtDurShort(i.duration)}</div>
      <div class="cell nowrap">${added ? fmtDateTime(i.created_at) : fmtDate(i.recorded_at)}</div>
      <div class="status-cell">${i.status === 'done'
        ? `<span class="row small faint">${ico('check')}${t('doneShort')}${i.n_frames ? ` · ${t('nFrames', { n: i.n_frames })}` : ''}${i.n_actions ? ` · ${t('nTasks', { n: i.n_actions })}` : ''}</span>`
        : badge(i.status, i.progress)}${i.status === 'queued' ? `<button type="button" class="btn xs prio-btn" title="${esc(t('btnPrioritizeTitle'))}" onclick="event.preventDefault();event.stopPropagation();prioritizeItem('${i.id}')">${ico('bolt')}${t('btnPrioritize')}</button>` : ''}</div></a>`;
  }
  const pager = pages > 1 ? `<div class="pager">
    <span>${t('pageInfo', { from: start + 1, to: start + slice.length, total: rows.length })}</span>
    <div class="pager-acts">
      <button type="button" class="btn sm" ${S.page <= 1 ? 'disabled' : ''} onclick="setPage(${S.page - 1})">${t('btnPrev')}</button>
      <span class="page-num">${t('pageNum', { p: S.page, pages })}</span>
      <button type="button" class="btn sm" ${S.page >= pages ? 'disabled' : ''} onclick="setPage(${S.page + 1})">${t('btnNext')}</button>
    </div></div>` : '';
  el.innerHTML = html + pager + '</div>';
}
function setPage(p) { S.page = Math.max(1, p); drawList(); $('#main').scrollTo({ top: 0, behavior: 'smooth' }); }
async function prioritizeItem(id) {
  const r = await api(`/api/items/${id}/prioritize`, { method: 'POST' });
  toast(r.already_running ? t('toastAlreadyRunning') : t('toastPrioritized'));
  await refreshStatus();
  if (route().name === 'item') $('#prioBtn')?.remove();
  else render();
}

// ---------------------------------------------------------------- item (split view)
async function viewItem(m, arg) {
  const [id, focus] = arg.split('/');
  const it = S.item = await api('/api/items/' + id);
  const r = it.recap || {}, [ic, label] = srcInfo(it.source_type), tl = typeLabel(r.type);
  const act = ACTIVE.has(it.status), names = it.speaker_names || {};
  const yt = it.source_type === 'youtube' ? (it.source.match(/[?&]v=([\w-]{11})/) || it.source.match(/youtu\.be\/([\w-]{11})/) || [])[1] : null;
  const hasAudio = !yt && it.audio_path;
  m.innerHTML = `<div class="split">
    <div class="notes"><div class="notes-inner">
      <div class="crumbs"><a href="#/">${t('navLibrary')}</a>${ico('chev')}${it.collection
        ? `<a href="${collHref(it.collection)}">${esc(it.collection)}</a><button type="button" class="coll-edit-btn" title="${esc(t('collChangeTitle'))}" onclick="openCollPicker('${it.id}',${esc(JSON.stringify(it.collection))},${esc(JSON.stringify(r.title || it.title))})">${ico('edit')}</button>`
        : `<button type="button" class="coll-add" onclick="openCollPicker('${it.id}','',${esc(JSON.stringify(r.title || it.title))})">${ico('plus')}${t('btnAssignColl')}</button>`}</div>
      <div class="title-block"><h1>${esc(r.title || it.title)}</h1>
        <div class="meta-line"><span id="itBadge">${it.status !== 'done' ? badge(it.status, it.progress) : ''}</span>
          ${tl ? `<span class="tag">${esc(tl)}</span>` : ''}
          <span>${ico('cal')}${fmtDate(it.recorded_at)}</span>${it.duration ? `<span>${ico('clock')}${fmtDur(it.duration)}</span>` : ''}<span>${ico(ic)}${label}</span>
          <span class="avatars${Object.keys(names).length ? '' : ' hidden'}" id="itAvatars">${Object.entries(names).slice(0, 5).map(([k]) => avatar(k, spk(k))).join('')}</span>
          ${['youtube', 'gdrive'].includes(it.source_type) ? `<a href="${esc(it.source)}" target="_blank">${ico('ext')}${t('openSource')}</a>` : ''}</div></div>
      <div class="toolbar">
        <button class="btn" onclick="askThis()">${ico('chat')}${t('askThisBtn')}</button>
        ${it.markdown ? `<button class="btn" onclick="copyMd()">${ico('copy')}${t('copyMdBtn')}</button><button class="btn" onclick="reveal()">${ico('folder')}${t('openMdBtn')}</button>` : ''}
        <div class="menu-wrap"><button class="btn icon" id="moreBtn" title="${esc(t('moreOptions'))}">${ico('more')}</button>
          <div class="menu hidden" id="menu">
            <button onclick="editMeta()">${ico('edit')}${t('editMetaBtn')}</button>
            <button onclick="regen()">${ico('spark')}${t('regenBtn')}</button>
            <button onclick="retry(false)">${ico('refresh')}${t('retryKeepBtn')}</button>
            <button onclick="retry(true)">${ico('refresh')}${t('retryFullBtn')}</button><hr>
            <button class="danger" onclick="delItem()">${ico('trash')}${t('delItemBtn')}</button></div></div>
      </div>
      ${act && it.recap ? `<div class="banner">${it.status === 'queued' ? ico('clock') : '<span class="spin"></span>'}<div class="grow">${t('processingBanner', { st: stLabel(it.status) })}</div>${RUNNING.has(it.status) ? miniProgress(it.status) : ''}</div>` : ''}
      ${it.error ? `<div class="banner error">${ico('alert')}<div class="grow">${esc(it.error)}</div>${isLoginErr(it.error) ? `<button class="btn sm accent" onclick="goConnect()">${ico('link')}${t('btnConnectGoogle')}</button>` : ''}<button class="btn sm" onclick="retry(false)">${ico('refresh')}${t('btnRetry')}</button></div>` : ''}
      <div class="doc">${docSections(it)}</div>
    </div></div>
    <aside class="rail">
      <div class="rail-head">
        ${yt ? `<div class="player-box"><div id="ytp"></div></div>` : ''}
        ${hasAudio ? `<div class="audio"><button class="play" id="pp">${ico('play')}</button><div class="track" id="trk"><i id="trkFill"></i></div><span class="time" id="ptime">0:00 / ${fmtTs((it.duration || 0) * 1000)}</span>
          <audio id="aud" preload="metadata" src="/api/items/${it.id}/audio"></audio></div>` : ''}
        <div class="rail-tools"><div class="search">${ico('search')}<input class="input" id="trq" placeholder="${esc(t('searchTranscriptPh'))}"></div>
          <button class="btn icon ${S.follow ? 'accent' : ''}" id="followBtn" title="${esc(t('followTitle'))}">${ico('target')}</button></div>
      </div>
      <div class="rail-body" id="trList">${transcriptHtml('')}</div>
    </aside></div>`;
  $('#moreBtn').onclick = e => { e.stopPropagation(); $('#menu').classList.toggle('hidden'); };
  $('#trq').oninput = e => { closeSpkPop(); S.editLine = null; $('#trList').innerHTML = transcriptHtml(e.target.value); };
  $('#followBtn').onclick = () => { S.follow = !S.follow; $('#followBtn').classList.toggle('accent', S.follow); };
  $('#trList').onclick = e => {
    const spkBtn = e.target.closest('[data-spk-edit]');
    if (spkBtn) { e.stopPropagation(); openSpkPop(spkBtn.dataset.spkEdit, spkBtn); return; }
    const editBtn = e.target.closest('[data-edit-line]');
    if (editBtn) { e.stopPropagation(); openLineEdit(+editBtn.dataset.editLine, editBtn.closest('.seg-line')); return; }
    if (e.target.closest('.seg-editor, .seg-line.editing, textarea, .rail-frame')) return;
    const el = e.target.closest('[data-t]');
    if (el) seek(+el.dataset.t);
  };
  $('.notes').onclick = e => {
    const spkBtn = e.target.closest('[data-spk-edit]');
    if (spkBtn) { e.stopPropagation(); openSpkPop(spkBtn.dataset.spkEdit, spkBtn); }
  };
  bindTasks(it.id);
  if (yt) setupYouTube(yt); if (hasAudio) setupAudio();
  if (focus === 'transcript') $('#trq').focus();
  if (act) pollItemProgress(m, id, arg, it.status);
}
function pollItemProgress(m, id, arg, lastStatus) {
  clearTimeout(S.itemTimer);
  const step = async () => {
    if (route().name !== 'item' || S.item?.id !== id) return;
    try {
      const r = await api(`/api/items/${id}/progress`);
      if (r.status === 'done' || r.status === 'error') { viewItem(m, arg); return; }
      const p = r.progress || {};
      const bd = $('#itBadge'); if (bd) bd.innerHTML = badge(r.status, p);
      const bt = $('#progTitle'); if (bt) bt.textContent = stLabel(r.status);
      const pd = $('#progDetail'); if (pd) pd.textContent = p.detail || '';
      const pb = $('#progBar'), pf = $('#progFill');
      if (pb && pf) {
        const hasPct = p.pct != null;
        pb.classList.toggle('indet', !hasPct);
        pf.style.width = hasPct ? Math.min(100, Math.max(2, p.pct)) + '%' : '38%';
      }
      const idx = STEPS.indexOf(r.status);
      $$('.prog-step').forEach(el => {
        const si = STEPS.indexOf(el.dataset.st);
        el.classList.toggle('done', si > 0 && si < idx);
        el.classList.toggle('cur', si === idx);
      });
      if (r.status !== lastStatus) {
        lastStatus = r.status;
        const icoEl = $('#progIco');
        if (icoEl) icoEl.innerHTML = r.status === 'queued' ? ico('clock') : '<span class="spin big"></span>';
        if (r.status !== 'queued') $('#prioBtn')?.remove();
      }
    } catch (e) { }
    S.itemTimer = setTimeout(step, 1500);
  };
  S.itemTimer = setTimeout(step, 1500);
}
document.addEventListener('click', () => $('#menu')?.classList.add('hidden'));
const spk = k => { const raw = S.item.speaker_names?.[k]; if (!raw || raw === 'Người nói ' + k) return t('speakerDefault', { k }); return raw; };
const spkTag = (it, k) => ({ mic: ` <span class="small faint" style="font-weight:400" title="${esc(t('yourVoiceTitle'))}">${t('yourVoiceTag')}</span>` })[it.speaker_source?.[k]] || '';

function docSections(it) {
  const r = it.recap;
  if (!r) {
    if (ACTIVE.has(it.status)) {
      const p = it.progress || {}, hasPct = p.pct != null, idx = STEPS.indexOf(it.status);
      const stepsHtml = STEPS.slice(1).map(st => {
        const si = STEPS.indexOf(st);
        const cls = si < idx ? 'done' : si === idx ? 'cur' : '';
        return `<span class="prog-step ${cls}" data-st="${st}">${esc(stLabel(st))}</span>`;
      }).join('');
      return `<div class="card empty">
        <div class="ico" id="progIco">${it.status === 'queued' ? ico('clock') : '<span class="spin big"></span>'}</div>
        <h3 id="progTitle">${esc(stLabel(it.status))}</h3>
        <p>${t('creatingNotesDesc')}</p>
        <div class="prog-wrap">
          <div class="prog-bar ${hasPct ? '' : 'indet'}" id="progBar"><i id="progFill" style="width:${hasPct ? Math.min(100, Math.max(2, p.pct)) : 38}%"></i></div>
          <div class="prog-detail" id="progDetail">${esc(p.detail || '')}</div>
        </div>
        <div class="prog-steps">${stepsHtml}</div>
        ${it.status === 'queued' ? `<button type="button" class="btn accent" id="prioBtn" style="margin-top:16px" onclick="prioritizeItem('${it.id}')">${ico('bolt')}${t('btnPrioritize')}</button>` : ''}
      </div>`;
    }
    return `<div class="card empty"><div class="ico">${ico('spark')}</div><h3>${t('noSummaryYet')}</h3><p>${t('noSummaryDesc')}</p></div>`;
  }
  const sec = (icon, title, body, n) => body ? `<section><h2>${ico(icon)}${title}${n ? ` <span class="n">${n}</span>` : ''}</h2>${body}</section>` : '';
  const pts = a => a?.length ? `<ul class="points">${a.map(x => `<li>${esc(x)}</li>`).join('')}</ul>` : '';
  const tasks = r.action_items?.length ? `<div class="tasks">${r.action_items.map((a, i) => `<div class="task ${localStorage.getItem(`task:${it.id}:${i}`) ? 'done' : ''}" data-i="${i}">
    <span class="box"></span><div class="txt">${esc(a.task)}${a.due ? `<span class="due">${esc(t('duePrefix', { due: a.due }))}</span>` : ''}</div>
    <span class="owner">${a.owner ? avatar(a.owner, a.owner) + esc(shortName(a.owner)) : ''}</span></div>`).join('')}</div>` : '';
  const chapters = r.topics?.length ? `<div class="chapters">${r.topics.map(tp => `<div class="chapter" onclick="seek(${parseTs(tp.start)})"><span class="ts">${ico('play')}${esc(tp.start || '0:00')}</span><div><b>${esc(tp.title)}</b><p>${esc(tp.summary || '')}</p></div></div>`).join('')}</div>` : '';
  const fr = it.frames || [];
  const slides = fr.length ? `<div class="slides">${fr.map(f => `<div class="slide" data-src="${frameUrl(it, f)}" onclick="openLightbox(this.dataset.src)"><img loading="lazy" src="${frameUrl(it, f)}" alt="">
    <div class="cap">${f.page ? `<span class="small faint">${t('pageLabel', { n: f.page })}</span>` : `<button class="ts" onclick="event.stopPropagation();seek(${f.t})">${ico('play')}${fmtTs(f.t)}</button>`}<b class="clamp2">${esc(f.title || t('screenFallback'))}</b></div></div>`).join('')}</div>` : '';
  const quotes = r.highlights?.length ? r.highlights.map(h => `<div class="quote">“${esc(h.quote)}”<div class="by">${avatar(h.speaker, spk(h.speaker))}${esc(shortName(spk(h.speaker)))}<button class="ts" onclick="seek(${parseTs(h.time)})">${esc(h.time || '')}</button></div></div>`).join('') : '';
  const cnt = {}; for (const u of it.utterances || []) cnt[u.spk] = (cnt[u.spk] || 0) + (u.e - u.s);
  const tot = Object.values(cnt).reduce((a, b) => a + b, 0) || 1;
  const talk = Object.keys(it.speaker_names || {}).length ? `<div class="talk">${Object.entries(it.speaker_names).map(([k]) => { const n = spk(k); return `<div class="talk-row"><button type="button" class="spk-av" data-spk-edit="${esc(k)}" title="${esc(t('renameSpkTitle'))}">${avatar(k, n)}</button>
    <span class="talk-who"><button type="button" class="spk-name" data-spk-edit="${esc(k)}" title="${esc(t('renameSpkTitle'))}">${esc(shortName(n))}</button>${spkTag(it, k)}${it.speaker_suggest?.[k] ? `<span class="small faint" style="font-weight:400" title="${esc(t('evidenceTitle', { ev: it.speaker_suggest[k].evidence }))}">${esc(t('suggestInline', { name: it.speaker_suggest[k].name }))}</span>` : ''}</span><div class="bar"><i style="width:${Math.round((cnt[k] || 0) / tot * 100)}%;background:${colorOf(k)}"></i></div><span class="pct">${Math.round((cnt[k] || 0) / tot * 100)}%</span></div>`; }).join('')}</div>
    <details id="spkDetails" style="margin-top:12px" ${S.spkOpen ? 'open' : ''}><summary class="small faint" style="cursor:pointer">${t('renameSpeakers')}</summary>
    <div class="field" style="margin-top:10px">${t('participantsLabel')} <span class="small faint" style="font-weight:400">${t('participantsHint')}</span>
      <div class="row"><input class="input grow" id="spkPeople" placeholder="${esc(t('participantsPh'))}" value="${esc(((it.meta || {}).participants || JSON.parse(localStorage.getItem('participants') || '[]')).join(', '))}">
      <button class="btn sm accent" id="spkAI" onclick="identifySpk()">${ico('spark')}${t('btnSuggestAI')}</button></div></div>
    <div class="speakers-edit" style="margin-top:10px">
    ${Object.entries(it.speaker_names).map(([k, n]) => { const s = (it.utterances || []).find(u => u.spk === k && u.text.length > 40)?.text || ''; const unnamed = !it.speaker_source?.[k];
      const g = it.speaker_suggest?.[k];
      const sugBtn = g ? `<button type="button" class="chip" style="align-self:flex-start;font-weight:400" title="${esc(t('evidenceTitle', { ev: g.evidence }))}" onclick="this.closest('label').querySelector('input').value=${esc(JSON.stringify(g.name))}">${ico('spark')}${esc(t('aiSuggestChip', { name: g.name }))}</button>` : '';
      return `<label class="field"><span>${esc(t('speakerDefault', { k }))}${spkTag(it, k)}</span><input class="input" data-spk="${esc(k)}" value="${unnamed ? '' : esc(n)}" placeholder="${esc(t('speakerPh'))}">${sugBtn}${s ? `<span class="small faint clamp1" style="font-weight:400" title="${esc(s)}">“${esc(s.slice(0, 90))}…”</span>` : ''}</label>`; }).join('')}</div>
    <button class="btn sm" style="margin-top:10px" onclick="saveSpk()">${t('btnSaveNames')}</button></details>` : '';
  return sec('spark', t('secTldr'), r.tldr ? `<div class="tldr">${esc(r.tldr)}</div>` : '')
    + sec('checksq', t('secTasks'), tasks, r.action_items?.length)
    + sec('flag', t('secDecisions'), pts(r.decisions))
    + sec('list', t('secKeyPoints'), pts(r.key_points))
    + sec('text', t('secSummary'), r.summary ? `<div class="prose">${md(r.summary)}</div>` : '')
    + sec('clock', t('secChapters'), chapters, r.topics?.length)
    + sec('image', t('secSlides'), slides, fr.length)
    + sec('quote', t('secQuotes'), quotes)
    + sec('help', t('secQuestions'), pts(r.open_questions))
    + sec('users', t('secSpeakers'), talk)
    + sec('tag', t('secEntities'), entitiesHtml(it), (it.entities || []).length)
    + sec('smile', t('secSentiment'), sentimentHtml(it))
    + ((r.tags || []).length ? `<section><div class="tags-row">${r.tags.map(tg => `<span class="tag">${esc(tg)}</span>`).join('')}</div></section>` : '');
}
function entLabel(k) { const v = t('ent_' + k); return v === 'ent_' + k ? k.replace(/_/g, ' ') : v; }
function entitiesHtml(it) {
  const ents = it.entities || []; if (!ents.length) return '';
  const groups = {}; for (const e of ents) (groups[e.type] = groups[e.type] || []).push(e);
  return `<div class="ents">${Object.entries(groups).map(([ty, list]) => `<div class="ent-row"><span class="ent-type">${esc(entLabel(ty))}</span>
    <div class="ent-vals">${list.slice(0, 30).map(e => `<button class="chip" onclick="seek(${e.s || 0})" title="${esc(t('listenMention'))}">${esc(e.text)}</button>`).join('')}</div></div>`).join('')}</div>`;
}
function sentimentHtml(it) {
  const sm = it.sentiment; if (!sm) return '';
  const rows = Object.entries(sm).map(([k, d]) => { const tot = (d.POSITIVE + d.NEUTRAL + d.NEGATIVE) || 1, pc = x => Math.round(x / tot * 100);
    return `<div class="senti-row">${avatar(k, spk(k))}<span class="clamp1">${esc(shortName(spk(k)))}</span>
      <div class="senti-bar"><i class="pos" style="width:${pc(d.POSITIVE)}%"></i><i class="neu" style="width:${pc(d.NEUTRAL)}%"></i><i class="neg" style="width:${pc(d.NEGATIVE)}%"></i></div>
      <span class="small faint">${t('sentiSummary', { pos: pc(d.POSITIVE), neg: pc(d.NEGATIVE) })}</span></div>`; }).join('');
  const neg = (it.sentiment_neg || []).map(x => `<div class="senti-neg"><button class="ts" onclick="seek(${x.s})">${ico('play')}${fmtTs(x.s)}</button>${esc(x.text)}</div>`).join('');
  return `<div class="senti">${rows}</div>${neg ? `<div class="small faint" style="margin:12px 0 6px">${t('sentiNegHeader')}</div>${neg}` : ''}`;
}
function transcriptHtml(q) {
  const it = S.item, ql = fold(q.trim()), frames = ql ? [] : [...(it.frames || [])], utts = it.utterances || [], canEdit = !ACTIVE.has(it.status);
  let h = '', prev = null;
  const fh = f => `<div class="rail-frame" data-src="${frameUrl(it, f)}" onclick="openLightbox(this.dataset.src)"><img loading="lazy" src="${frameUrl(it, f)}" alt="">
    <div class="cap"><span class="faint small">${ico('image')} ${f.page ? t('pageLabel', { n: f.page }) : t('onScreenAt', { ts: fmtTs(f.t) })}</span><b class="clamp2">${esc(f.title || t('screenFallback'))}</b></div></div>`;
  for (let i = 0; i < utts.length; i++) {
    const u = utts[i];
    while (frames.length && frames[0].t <= u.s + 1000) h += fh(frames.shift());
    if (ql && !fold(u.text).includes(ql)) continue;
    const cont = prev === u.spk && !ql, n = spk(u.spk);
    const editBtn = canEdit ? `<button type="button" class="btn icon ghost seg-edit" data-edit-line="${i}" title="${esc(t('editLineTitle'))}" aria-label="${esc(t('editLineTitle'))}">${ico('edit')}</button>` : '';
    h += `<div class="seg-line ${cont ? 'cont' : ''}" data-i="${i}" data-t="${u.s}" data-e="${u.e}"><button type="button" class="spk-av" data-spk-edit="${esc(u.spk)}" title="${esc(t('renameSpkTitle'))}" ${cont ? 'tabindex="-1" aria-hidden="true"' : ''}>${avatar(u.spk, n)}</button><div>
      ${cont ? '' : `<div class="who"><button type="button" class="spk-name" data-spk-edit="${esc(u.spk)}" style="color:${colorOf(u.spk)}" title="${esc(t('renameSpkTitle'))}">${esc(shortName(n))}</button><span class="ts">${fmtTs(u.s)}</span></div>`}
      <div class="txt">${ql ? highlight(u.text, q) : esc(u.text)}</div></div>${editBtn}</div>`;
    prev = u.spk;
  }
  h += frames.map(fh).join('');
  return h || `<div class="empty"><p>${ql ? t('trNoMatch') : ACTIVE.has(it.status) ? t('trPending') : t('trEmpty')}</p></div>`;
}

// player sync
let PL = { kind: null, yt: null, timer: null };
function stopPlayerPoll() { clearInterval(PL.timer); PL = { kind: null, yt: null, timer: null }; }
function currentMs() { if (PL.kind === 'yt' && PL.yt?.getCurrentTime) return PL.yt.getCurrentTime() * 1000; if (PL.kind === 'audio') return $('#aud').currentTime * 1000; return -1; }
function playing() { if (PL.kind === 'yt') return PL.yt?.getPlayerState?.() === 1; if (PL.kind === 'audio') return !$('#aud').paused; return false; }
function syncTranscript() {
  const ms = currentMs(); if (ms < 0 || (ms < 500 && !playing())) return;
  let cur = null; for (const el of $$('.seg-line')) { if (+el.dataset.t <= ms + 300) cur = el; else break; }
  $$('.seg-line.now').forEach(e => e !== cur && e.classList.remove('now'));
  if (cur && !cur.classList.contains('now')) { cur.classList.add('now'); if (S.follow && playing() && S.editLine === null) cur.scrollIntoView({ block: 'center', behavior: 'smooth' }); }
  if (PL.kind === 'audio') { const a = $('#aud'), d = a.duration || S.item.duration || 1; $('#trkFill').style.width = (a.currentTime / d * 100) + '%'; $('#ptime').textContent = `${fmtTs(a.currentTime * 1000)} / ${fmtTs(d * 1000)}`; }
}
function setupAudio() {
  PL.kind = 'audio'; const a = $('#aud');
  const pp = $('#pp');  // pause fires after the view is gone when navigating away mid-playback
  pp.onclick = () => a.paused ? a.play() : a.pause();
  a.onplay = () => pp.innerHTML = ico('pause'); a.onpause = () => pp.innerHTML = ico('play');
  $('#trk').onclick = e => { const r = e.currentTarget.getBoundingClientRect(); a.currentTime = (e.clientX - r.left) / r.width * (a.duration || S.item.duration || 0); syncTranscript(); };
  PL.timer = setInterval(syncTranscript, 400);
}
function setupYouTube(vid) {
  PL.kind = 'yt';
  const make = () => { PL.yt = new YT.Player('ytp', { videoId: vid, playerVars: { rel: 0, modestbranding: 1 } }); PL.timer = setInterval(syncTranscript, 400); };
  if (window.YT?.Player) make();
  else { window.onYouTubeIframeAPIReady = make; if (!$('#ytapi')) { const s = document.createElement('script'); s.id = 'ytapi'; s.src = 'https://www.youtube.com/iframe_api'; document.head.appendChild(s); } }
}
function seek(ms) {
  const it = S.item; if (!it) return;
  if (PL.kind === 'yt' && PL.yt?.seekTo) { PL.yt.seekTo(ms / 1000, true); PL.yt.playVideo(); }
  else if (PL.kind === 'audio') { const a = $('#aud'); a.currentTime = ms / 1000; a.play(); }
  else if (it.source_type === 'youtube') window.open(it.source + (it.source.includes('?') ? '&' : '?') + 't=' + Math.floor(ms / 1000) + 's', '_blank');
  setTimeout(syncTranscript, 300);
}
function bindTasks(id) {
  $$('.task .box').forEach(b => b.onclick = () => {
    const task = b.closest('.task');
    task.classList.toggle('done');
    localStorage.setItem(`task:${id}:${task.dataset.i}`, task.classList.contains('done') ? '1' : '');
  });
}
async function refreshItem() {
  if (!S.item) return;
  closeSpkPop(); S.editLine = null;
  const id = S.item.id, notes = $('.notes'), tr = $('#trList'), det = $('#spkDetails');
  const notesY = notes ? notes.scrollTop : 0, trY = tr ? tr.scrollTop : 0;
  if (det) S.spkOpen = det.open;
  const it = S.item = await api('/api/items/' + id);
  if (route().name !== 'item' || route().arg.split('/')[0] !== id) return;
  const r = it.recap || {}, names = it.speaker_names || {};
  const h1 = $('.title-block h1'); if (h1) h1.textContent = r.title || it.title;
  const av = $('#itAvatars');
  if (av) {
    av.innerHTML = Object.entries(names).slice(0, 5).map(([k]) => avatar(k, spk(k))).join('');
    av.classList.toggle('hidden', !Object.keys(names).length);
  }
  const doc = $('.doc'); if (doc) doc.innerHTML = docSections(it);
  bindTasks(id);
  if (tr) {
    tr.innerHTML = transcriptHtml($('#trq')?.value || '');
    // Restore scrollTop without triggering smooth-scroll animation
    tr.style.scrollBehavior = 'auto';
    tr.scrollTop = trY;
    tr.style.scrollBehavior = '';
  }
  if (notes) notes.scrollTop = notesY;
  syncTranscript();
}
let SPK_POP = null;
function closeSpkPop() {
  if (!SPK_POP) return;
  SPK_POP.cleanup();
  SPK_POP = null;
}
function openSpkPop(label, anchor) {
  $('#menu')?.classList.add('hidden');
  if (SPK_POP && SPK_POP.anchor === anchor) { closeSpkPop(); return; }
  closeSpkPop();
  const it = S.item; if (!it) return;
  const raw = it.speaker_names?.[label] || '';
  const current = (!it.speaker_source?.[label] || raw === 'Người nói ' + label) ? '' : raw;
  const g = it.speaker_suggest?.[label];
  const pop = document.createElement('div');
  pop.className = 'spk-pop';
  pop.setAttribute('role', 'dialog');
  pop.setAttribute('aria-label', t('renameSpkTitle'));
  pop.innerHTML = `<div class="small faint">${esc(t('speakerDefault', { k: label }))}</div>
    <div class="spk-pop-row"><input class="input grow" id="spkPopIn" value="${esc(current)}" placeholder="${esc(t('speakerPh'))}" autocomplete="off">
      <button type="button" class="btn sm accent" id="spkPopSave">${esc(t('btnSave'))}</button></div>
    ${g ? `<button type="button" class="chip" id="spkPopSug" title="${esc(t('evidenceTitle', { ev: g.evidence || '' }))}">${ico('spark')}${esc(t('aiSuggestChip', { name: g.name }))}</button>` : ''}`;
  document.body.appendChild(pop);
  const rect = anchor.getBoundingClientRect(), pr = pop.getBoundingClientRect();
  let left = Math.max(8, Math.min(rect.left, window.innerWidth - pr.width - 8));
  let top = rect.bottom + 6;
  if (top + pr.height > window.innerHeight - 8) top = Math.max(8, rect.top - pr.height - 6);
  pop.style.left = left + 'px';
  pop.style.top = top + 'px';
  const tr = $('#trList'), notes = $('.notes');
  const onOut = e => { if (!pop.contains(e.target)) closeSpkPop(); };
  const onKey = e => { if (e.key === 'Escape') { e.preventDefault(); closeSpkPop(); anchor.focus?.(); } };
  const opened = Date.now(), onScroll = () => { if (Date.now() - opened > 250) closeSpkPop(); };  // ignore the scroll that was already in flight
  document.addEventListener('click', onOut);
  document.addEventListener('keydown', onKey);
  tr?.addEventListener('scroll', onScroll, { passive: true });
  notes?.addEventListener('scroll', onScroll, { passive: true });
  window.addEventListener('resize', onScroll);
  SPK_POP = {
    anchor,
    cleanup() {
      pop.remove();
      document.removeEventListener('click', onOut);
      document.removeEventListener('keydown', onKey);
      tr?.removeEventListener('scroll', onScroll);
      notes?.removeEventListener('scroll', onScroll);
      window.removeEventListener('resize', onScroll);
    },
  };
  const inp = pop.querySelector('#spkPopIn'), btn = pop.querySelector('#spkPopSave'), sug = pop.querySelector('#spkPopSug');
  const submit = async () => {
    btn.disabled = true; inp.disabled = true;
    try {
      await api('/api/items/' + it.id + '/speakers', { json: { speakers: { [label]: inp.value.trim() } } });
      closeSpkPop();
      toast(t('toastSpkSaved'));
      await refreshItem();
    } catch (e) {
      toast(e.message, 'error');
      btn.disabled = false; inp.disabled = false; inp.focus();
    }
  };
  btn.onclick = submit;
  inp.onkeydown = e => { if (e.key === 'Enter' && !e.isComposing) { e.preventDefault(); submit(); } };
  if (sug) sug.onclick = () => { inp.value = g.name; inp.focus(); inp.select(); };
  inp.focus(); inp.select();
}
function cancelLineEdit() {
  if (S.editLine === null) return;
  const i = S.editLine;
  S.editLine = null;
  const line = $(`#trList .seg-line[data-i="${i}"]`);
  const u = S.item?.utterances?.[i];
  if (line) {
    const txt = line.querySelector('.txt'), q = $('#trq')?.value || '';
    if (txt && u) txt.innerHTML = q.trim() ? highlight(u.text, q) : esc(u.text);
    line.classList.remove('editing');
  }
}
function openLineEdit(i, lineEl) {
  closeSpkPop();
  cancelLineEdit();
  const it = S.item, u = it?.utterances?.[i], txtEl = lineEl?.querySelector('.txt');
  if (!u || !txtEl) return;
  S.editLine = i;
  lineEl.classList.add('editing');
  txtEl.innerHTML = `<div class="seg-editor">
    <textarea class="input seg-ta" rows="1"></textarea>
    <div class="seg-editor-foot">
      <span class="small faint">${esc(t('editLineHint'))}</span>
      <div class="row">
        <button type="button" class="btn sm" data-act="cancel">${esc(t('btnCancel'))}</button>
        <button type="button" class="btn sm accent" data-act="save">${esc(t('btnSave'))}</button>
      </div>
    </div></div>`;
  const ta = txtEl.querySelector('textarea'), saveBtn = txtEl.querySelector('[data-act="save"]'), cancelBtn = txtEl.querySelector('[data-act="cancel"]');
  ta.value = u.text || '';
  const fit = () => { ta.style.height = 'auto'; ta.style.height = Math.max(36, ta.scrollHeight) + 'px'; };
  ta.oninput = fit; fit();
  const save = async () => {
    const raw = ta.value;
    if (raw.trim().replace(/\s+/g, ' ') === (u.text || '').trim().replace(/\s+/g, ' ')) { cancelLineEdit(); return; }
    saveBtn.disabled = true; ta.disabled = true;
    try {
      const r = await api('/api/items/' + it.id + '/utterances/' + i, { method: 'PATCH', json: { text: raw } });
      u.text = r.text;
      S.editLine = null;
      const q = $('#trq')?.value || '';
      txtEl.innerHTML = q.trim() ? highlight(r.text, q) : esc(r.text);
      lineEl.classList.remove('editing');
      toast(t('toastLineSaved'));
      if (r.change) {
        const { find, replace, others } = r.change;
        const all = await choiceBox({
          title: t('replaceAllTitle', { n: others }),
          body: t('replaceAllBody', { n: others, find: esc(find), replace: esc(replace) }),
          buttons: [
            { v: false, label: t('btnOnlyThis') },
            { v: true, label: t('btnReplaceAll'), cls: 'accent', focus: true },
          ],
        });
        if (all) {
          const x = await api('/api/items/' + it.id + '/replace', { json: { find, replace } });
          toast(t('toastReplaced', { n: x.replaced, term: replace }));
          await refreshItem();
        }
      }
    } catch (e) {
      toast(e.message, 'error', 6000);
      saveBtn.disabled = false; ta.disabled = false; ta.focus();
    }
  };
  cancelBtn.onclick = cancelLineEdit;
  saveBtn.onclick = save;
  ta.onkeydown = e => {
    if (e.key === 'Enter' && !e.shiftKey && !e.isComposing) { e.preventDefault(); save(); }
    else if (e.key === 'Escape') { e.preventDefault(); e.stopPropagation(); cancelLineEdit(); }
  };
  ta.focus();
  ta.setSelectionRange(ta.value.length, ta.value.length);
}
async function saveSpk() {
  const sp = {}; $$('[data-spk]').forEach(i => sp[i.dataset.spk] = i.value);
  try { await api(`/api/items/${S.item.id}/speakers`, { json: { speakers: sp } }); toast(t('toastSpkSaved')); await refreshItem(); }
  catch (e) { toast(e.message, 'error'); }
}
async function identifySpk() {
  const people = $('#spkPeople').value.split(/[,;\n]/).map(x => x.trim()).filter(Boolean), b = $('#spkAI');
  localStorage.setItem('participants', JSON.stringify(people));
  b.disabled = true; b.innerHTML = `<span class="spin"></span>${t('btnAnalyzing')}`;
  try {
    const r = await api(`/api/items/${S.item.id}/identify`, { json: { participants: people } });
    const ok = Object.keys(r.suggest || {}).length;
    toast(ok ? t('toastAiFound', { n: ok }) : t('toastAiNone'), '', 7000);
    S.spkOpen = true; render();
  } catch (e) { toast(e.message, 'error', 8000); b.disabled = false; b.innerHTML = `${ico('spark')}${t('btnSuggestAI')}`; }
}
async function regen() { await api(`/api/items/${S.item.id}/recap`, { method: 'POST' }); toast(t('toastRegen')); render(); }
async function retry(full) { if (full && !confirm(t('confirmRetryFull'))) return; await api(`/api/items/${S.item.id}/retry?full=${full}`, { method: 'POST' }); toast(t('toastQueued')); render(); }
async function delItem() { if (!confirm(t('confirmDelete'))) return; const c = S.item.collection; await api(`/api/items/${S.item.id}`, { method: 'DELETE' }); await refreshStatus(); toast(t('toastDeleted')); location.hash = c ? collHref(c) : '#/'; }
async function copyMd() { await navigator.clipboard.writeText(await api(`/api/items/${S.item.id}/markdown`)); toast(t('toastCopiedMd')); }
async function reveal() { try { await api(`/api/items/${S.item.id}/reveal`, { method: 'POST' }); } catch (e) { toast(e.message, 'error'); } }
// Bộ chọn Bộ sưu tập dùng chung (Ghi cuộc họp, Kéo thả tệp, Kết quả quét)
function collSelectOptions(selected = '', allowEmpty = true, suggested = '') {
  // A remembered collection that was renamed or deleted falls back to uncategorized instead of being recreated
  if (selected && selected !== suggested && !S.colls.some(c => c.name === selected)) selected = '';
  const names = [...new Set([...S.colls.map(c => c.name).filter(Boolean), ...(suggested ? [suggested] : [])])];
  const emptyOpt = allowEmpty ? `<option value="" ${!selected ? 'selected' : ''}>${esc(t('uncategorized'))}</option>` : '';
  const opts = names.map(n => `<option value="${esc(n)}" ${n === selected ? 'selected' : ''}>${esc(n)}</option>`).join('');
  return `${emptyOpt}${opts}<option value="__new__">${esc(t('collCreateOption'))}</option>`;
}
function bindCollSelect(sel, onChange) {
  if (!sel) return;
  let prev = sel.value;
  sel.onchange = () => {
    if (sel.value === '__new__') {
      sel.value = prev;
      openNewCollModal(name => {
        if (![...sel.options].some(o => o.value === name)) {
          const opt = document.createElement('option');
          opt.value = name; opt.textContent = name;
          sel.insertBefore(opt, sel.querySelector('option[value="__new__"]'));
        }
        sel.value = name; prev = name;
        onChange?.(name);
      });
      return;
    }
    prev = sel.value;
    onChange?.(sel.value);
  };
}
function openNewCollModal(onCreated) {
  const el = document.createElement('div');
  el.className = 'modal-bg';
  el.innerHTML = `<div class="modal" role="dialog" aria-modal="true">
    <h3>${t('newCollTitle')}</h3>
    <div style="margin-top:12px"><input class="input" id="ncName" placeholder="${esc(t('newCollPh'))}" autocomplete="off"></div>
    <div class="modal-foot">
      <button type="button" class="btn" id="ncCancel">${t('btnCancel')}</button>
      <button type="button" class="btn primary" id="ncCreate">${ico('plus')}${t('btnCreate')}</button>
    </div></div>`;
  const close = () => { el.remove(); document.removeEventListener('keydown', onKey); };
  const onKey = e => { if (e.key === 'Escape') close(); };
  el.onclick = e => { if (e.target === el) close(); };
  document.addEventListener('keydown', onKey);
  document.body.appendChild(el);
  const inp = el.querySelector('#ncName');
  const submit = async () => {
    const name = inp.value.trim(); if (!name) { inp.focus(); return; }
    close();
    try {
      await api('/api/collections', { json: { name } });
      await refreshStatus();
      toast(t('toastCollCreated', { name }));
      if (onCreated) onCreated(name);
      else location.hash = collHref(name);
    } catch (e) { toast(e.message, 'error'); }
  };
  el.querySelector('#ncCancel').onclick = close;
  el.querySelector('#ncCreate').onclick = submit;
  inp.onkeydown = e => { if (e.key === 'Enter') { e.preventDefault(); submit(); } };
  inp.focus();
}
function renameCollModal(oldName) {
  const el = document.createElement('div');
  el.className = 'modal-bg';
  el.innerHTML = `<div class="modal" role="dialog" aria-modal="true">
    <h3>${t('renameCollTitle')}</h3>
    <div style="margin-top:12px"><input class="input" id="rcName" value="${esc(oldName)}" autocomplete="off"></div>
    <div class="modal-foot">
      <button type="button" class="btn" id="rcCancel">${t('btnCancel')}</button>
      <button type="button" class="btn primary" id="rcSave">${t('btnSave')}</button>
    </div></div>`;
  const close = () => { el.remove(); document.removeEventListener('keydown', onKey); };
  const onKey = e => { if (e.key === 'Escape') close(); };
  el.onclick = e => { if (e.target === el) close(); };
  document.addEventListener('keydown', onKey);
  document.body.appendChild(el);
  const inp = el.querySelector('#rcName');
  const submit = async () => {
    const name = inp.value.trim(); if (!name) { inp.focus(); return; }
    close();
    if (name === oldName) return;
    if (S.colls.some(c => c.name === name) && !await confirmBox({ title: t('mergeCollTitle', { name }), body: t('mergeCollDesc', { old: esc(oldName), name: esc(name) }), ok: t('mergeCollBtn') })) return;
    try {
      await api('/api/collections/' + encodeURIComponent(oldName), { method: 'PATCH', json: { name } });
      await refreshStatus();
      toast(t('toastCollRenamed', { name }));
      location.hash = collHref(name);
    } catch (e) { toast(e.message, 'error'); }
  };
  el.querySelector('#rcCancel').onclick = close;
  el.querySelector('#rcSave').onclick = submit;
  inp.onkeydown = e => { if (e.key === 'Enter') { e.preventDefault(); submit(); } };
  inp.select();
}
async function deleteCollConfirm(name) {
  const ok = await confirmBox({ title: t('deleteCollTitle', { name }), body: t('deleteCollDesc'), ok: t('deleteCollBtn'), danger: true });
  if (!ok) return;
  try {
    await api('/api/collections/' + encodeURIComponent(name), { method: 'DELETE' });
    await refreshStatus();
    toast(t('toastCollDeleted', { name }));
    location.hash = '#/';
  } catch (e) { toast(e.message, 'error'); }
}
async function assignCollection(itemId, coll) {
  await api(`/api/items/${itemId}`, { method: 'PATCH', json: { collection: coll } });
  await refreshStatus();
  toast(coll ? t('toastCollUpdated', { name: coll }) : t('toastCollRemoved'));
  render();
}
function openCollPicker(itemId, currentColl = '', itemTitle = '') {
  const existing = S.colls.filter(c => c.name);
  const el = document.createElement('div');
  el.className = 'modal-bg';
  el.innerHTML = `<div class="modal" role="dialog" aria-modal="true">
    <h3>${t('collPickerTitle')}</h3>
    ${itemTitle ? `<div class="small muted clamp1">${esc(itemTitle)}</div>` : ''}
    <div class="coll-list">
      ${existing.map(c => `<button type="button" class="coll-opt ${c.name === currentColl ? 'on' : ''}" data-c="${esc(c.name)}">
        <span class="dot" style="background:${colorOf(c.name)}"></span>
        <span class="clamp1 grow">${esc(c.name)}</span>
        <span class="n">${c.count}</span>${c.name === currentColl ? ico('check') : ''}</button>`).join('')}
    </div>
    <div class="coll-create">
      <input class="input grow" id="newCollIn" placeholder="${esc(t('collPickerNewPh'))}" autocomplete="off">
      <button type="button" class="btn accent" id="newCollBtn">${ico('plus')}${t('btnCreateAssign')}</button>
    </div>
    <div class="modal-foot">
      ${currentColl ? `<button type="button" class="btn sm ghost-danger" id="rmCollBtn" style="margin-right:auto">${t('btnRemoveColl')}</button>` : ''}
      <button type="button" class="btn" id="collCancel">${t('btnCancel')}</button>
    </div></div>`;
  const close = () => { el.remove(); document.removeEventListener('keydown', onKey); };
  const onKey = e => { if (e.key === 'Escape') close(); };
  const pick = async name => { close(); try { await assignCollection(itemId, name); } catch (e) { toast(e.message, 'error'); } };
  el.onclick = e => {
    if (e.target === el) return close();
    const opt = e.target.closest('.coll-opt');
    if (opt) return pick(opt.dataset.c);
  };
  document.addEventListener('keydown', onKey);
  document.body.appendChild(el);
  el.querySelector('#collCancel').onclick = close;
  const rm = el.querySelector('#rmCollBtn');
  if (rm) rm.onclick = () => pick('');
  const inp = el.querySelector('#newCollIn');
  const submitNew = () => { const v = inp.value.trim(); if (!v) { inp.focus(); return; } pick(v); };
  el.querySelector('#newCollBtn').onclick = submitNew;
  inp.onkeydown = e => { if (e.key === 'Enter') { e.preventDefault(); submitNew(); } };
  inp.focus();
}
function editMeta() {
  const it = S.item; if (!it) return;
  const existing = S.colls.filter(c => c.name);
  const curTitle = it.recap?.title || it.title || '';
  const curColl = it.collection || '';
  const el = document.createElement('div');
  el.className = 'modal-bg';
  el.innerHTML = `<div class="modal" role="dialog" aria-modal="true">
    <h3>${t('editMetaTitle')}</h3>
    <div style="display:flex;flex-direction:column;gap:12px;margin-top:12px">
      <label class="field">${t('promptTitle')}<input class="input" id="emTitle" value="${esc(curTitle)}"></label>
      <label class="field">${t('promptCollection')}<input class="input" id="emColl" list="emCollList" value="${esc(curColl)}" placeholder="${esc(t('collPickerNewPh'))}">
        <datalist id="emCollList">${existing.map(c => `<option value="${esc(c.name)}">`).join('')}</datalist></label>
    </div>
    <div class="modal-foot">
      <button type="button" class="btn" id="emCancel">${t('btnCancel')}</button>
      <button type="button" class="btn primary" id="emSave">${t('btnSave')}</button>
    </div></div>`;
  const close = () => { el.remove(); document.removeEventListener('keydown', onKey); };
  const onKey = e => { if (e.key === 'Escape') close(); };
  el.onclick = e => { if (e.target === el) close(); };
  document.addEventListener('keydown', onKey);
  document.body.appendChild(el);
  el.querySelector('#emCancel').onclick = close;
  const save = async () => {
    const ti = el.querySelector('#emTitle').value.trim(), c = el.querySelector('#emColl').value.trim();
    close();
    try { await api(`/api/items/${it.id}`, { method: 'PATCH', json: { title: ti, collection: c } }); await refreshStatus(); toast(t('toastSetSaved')); render(); }
    catch (e) { toast(e.message, 'error'); }
  };
  el.querySelector('#emSave').onclick = save;
  el.querySelector('#emTitle').onkeydown = e => { if (e.key === 'Enter') save(); };
  el.querySelector('#emColl').onkeydown = e => { if (e.key === 'Enter') save(); };
  el.querySelector('#emTitle').focus();
}
function askThis() { S.chat = []; S.askItem = { id: S.item.id, title: S.item.recap?.title || S.item.title }; location.hash = '#/ask'; }
const frameUrl = (it, f) => esc(`/api/items/${encodeURIComponent(it.id)}/frames/${encodeURIComponent(f.file)}`);
function openLightbox(src) { const lb = $('#lightbox'), img = document.createElement('img'); img.src = src; lb.replaceChildren(img); lb.classList.add('on'); }
function closeLightbox() { $('#lightbox').classList.remove('on'); }

// ---------------------------------------------------------------- import (add)
const sourcesList = () => ({
  local: { icon: 'finder', name: t('srcLocalName'), hint: t('srcLocalHint'), ph: t('srcLocalPh') },
  drive: { icon: 'drive', name: t('srcDriveName'), hint: t('srcDriveHint'), ph: t('srcDrivePh') },
  yt: { icon: 'youtube', name: t('srcYtName'), hint: t('srcYtHint'), ph: t('srcYtPh') },
});
const detectSource = v => /drive\.google\.com|docs\.google\.com/.test(v) ? 'drive' : /youtu\.?be/.test(v) ? 'yt' : /^[~/]/.test(v) ? 'local' : null;

function viewAdd(m) {
  S.addMode = S.addMode || 'local';
  const SOURCES = sourcesList();
  m.innerHTML = `<div class="page narrow add-page">
    <div class="head"><div class="grow"><h1>${t('addTitle')}</h1>
      <div class="sub">${t('addSub')}</div></div></div>
    <div class="card import">
      <div class="srcs" role="tablist">${Object.entries(SOURCES).map(([k, x]) => `
        <button class="srcopt" role="tab" data-k="${k}"><span class="si ${k}">${ico(x.icon)}</span>
          <span class="st"><b>${x.name}</b><small>${x.hint}</small></span></button>`).join('')}</div>
      <div class="scan-row"><label class="inwrap"><span class="lead" id="srcIco"></span>
        <input class="input lg" id="src" autocomplete="off" spellcheck="false"></label>
        <button class="btn lg accent" id="scanBtn">${ico('search')}${t('btnScan')}</button></div>
      <div id="gAcc"></div>
    </div>
    <div id="scanRes"></div>
    <div class="coll-bar">
      <label for="addColl">${ico('folder')}${t('saveToColl')}</label>
      <div class="coll-bar-right">
        <label class="inline-sw" title="${esc(t('setExtractImgTitle'))}"><span class="small muted">${t('extractImgShort')}</span><span class="switch"><input type="checkbox" id="addExtractImg" checked><i></i></span></label>
        <select class="input" id="addColl">${collSelectOptions(localStorage.getItem('addColl') || '', true)}</select>
      </div>
    </div>
    <div class="drop" id="drop">
      <div class="drop-ico">${ico('upload')}</div>
      <div class="drop-title">${t('dropTitle')}</div>
      <div class="drop-sub">${t('dropSubPrefix')} <button class="linkbtn" id="pickFiles" type="button">${t('dropPickFiles')}</button>${t('dropSubSuffix')}</div>
      <div class="types">${['MP4', 'MOV', 'MKV', 'WEBM', 'MP3', 'M4A', 'WAV', 'PDF', 'JPG', 'PNG', 'HEIC'].map(ty => `<span>${ty}</span>`).join('')}</div>
      <input type="file" id="fi" multiple accept="audio/*,video/*,image/*,.heic,.pdf" class="hidden"></div></div>`;
  bindCollSelect($('#addColl'), v => localStorage.setItem('addColl', v));
  const ei = $('#addExtractImg');
  api('/api/settings').then(d => { if (ei) ei.checked = !!d.settings.extract_images; }).catch(() => { });
  if (ei) ei.onchange = async () => { try { await api('/api/settings', { json: { extract_images: ei.checked } }); toast(t('toastSetSaved')); } catch (e) { toast(e.message, 'error'); } };
  const src = $('#src');
  src.onkeydown = e => { if (e.key === 'Enter') doScan(); };
  src.oninput = () => { const k = detectSource(src.value.trim()); if (k && k !== S.addMode) setSource(k, false); };
  $$('.srcopt').forEach(b => b.onclick = () => { setSource(b.dataset.k, true); if (b.dataset.k === 'local') pickFolder(); });
  $('#scanBtn').onclick = doScan;
  const d = $('#drop'), fi = $('#fi');
  d.onclick = e => { if (e.target === d || e.target.closest('#pickFiles') || !e.target.closest('button')) fi.click(); };
  d.ondragover = e => { e.preventDefault(); d.classList.add('over'); };
  d.ondragleave = e => { if (!d.contains(e.relatedTarget)) d.classList.remove('over'); };
  d.ondrop = e => { e.preventDefault(); d.classList.remove('over'); upload([...e.dataTransfer.files]); };
  fi.onchange = () => { const list = [...fi.files]; fi.value = ''; upload(list); };
  setSource(S.addMode, false);
  src.focus();
  if (S.scan) drawScan();
  api('/api/google/status').then(g => { setGoogle(g); drawAccount(); }).catch(() => { });
}
function setSource(k, focus) {
  S.addMode = k;
  const SOURCES = sourcesList();
  $$('.srcopt').forEach(b => { const on = b.dataset.k === k; b.classList.toggle('on', on); b.setAttribute('aria-selected', on); });
  $('#src').placeholder = SOURCES[k].ph;
  $('#srcIco').innerHTML = ico(SOURCES[k].icon); $('#srcIco').className = 'lead ' + k;
  drawAccount();
  if (focus) $('#src').focus();
}
function setGoogle(g) { S.gBrowsers = g.browsers; S.gBrowser = g.browser; S.gCon = g.connection; S.gPending = g.pending_drive; }

// Tài khoản Google (cho Google Drive riêng tư và YouTube hội viên/riêng tư)
function drawAccount(opts = {}) {
  const box = $('#gAcc'); if (!box) return;
  if (S.addMode !== 'drive' && S.addMode !== 'yt') { box.innerHTML = ''; return; }
  const isYt = S.addMode === 'yt', c = S.gCon, form = opts.form || S.gForm;
  if (form) {
    box.innerHTML = `<div class="acc acc-form">
      <div class="acc-head"><b>${esc(opts.title || (c ? t('accSwitchTitle') : t('accConnectTitle')))}</b>
        <span class="muted small">${esc(opts.desc || t('accConnectDesc'))}</span></div>
      <div class="acc-fields"><label class="field">${t('accBrowser')}<select class="input" id="gBrowser">${(S.gBrowsers || ['chrome']).map(x => `<option value="${x}" ${x === (c?.browser || 'chrome') ? 'selected' : ''}>${cap(x)}</option>`).join('')}</select></label>
        <label class="field grow" id="gProfileWrap">${t('accAccount')}<select class="input" id="gProfile"></select></label></div>
      <div class="acc-foot"><span class="small faint grow">${t('accKeychainHint')}</span>
        <button class="btn" id="gCancel">${t('btnCancel')}</button><button class="btn accent" id="gConnect">${ico('link')}${t('btnConnect')}</button></div></div>`;
    $('#gConnect').onclick = connectGoogle; $('#gBrowser').onchange = loadProfiles;
    $('#gCancel').onclick = () => { S.gForm = false; drawAccount(); };
    loadProfiles();
    return;
  }
  const offHint = isYt ? t('accOffHintYt') : t('accOffHintDrive');
  box.innerHTML = c
    ? `<div class="acc"><span class="acc-av">${esc((c.label || '?').charAt(0).toUpperCase())}<i></i></span>
        <span class="grow"><span class="small faint">${c.disconnect_pending ? t('accDiscPending', { n: S.gPending || '' }) : t('accConnectedVia', { browser: esc(cap(c.browser)) })}</span><b class="clamp1">${esc(c.label)}</b></span>
        ${c.disconnect_pending ? `<button class="btn sm" onclick="cancelDisconnect()">${t('btnKeepConnected')}</button>`
          : `<button class="btn sm" id="gSwitch">${ico('refresh')}${t('btnSwitchAcc')}</button><button class="btn sm ghost-danger" id="gOff">${t('btnDisconnect')}</button>`}</div>`
    : `<div class="acc"><span class="acc-av off">${ico(isYt ? 'youtube' : 'drive')}</span>
        <span class="grow"><b>${t('accNotConnected')}</b><span class="small faint">${offHint}</span></span>
        <button class="btn sm" id="gOn">${ico('link')}${t('btnConnect')}</button></div>`;
  if (c && !c.disconnect_pending) { $('#gSwitch').onclick = () => { S.gForm = true; drawAccount(); }; $('#gOff').onclick = disconnectGoogle; }
  else if (!c) $('#gOn').onclick = () => { S.gForm = true; drawAccount(); };
}
async function pickFolder() {
  const nat = window.webkit?.messageHandlers?.notetaker;  // bản ứng dụng: hộp thoại chọn thư mục gốc của macOS
  if (!nat) toast(t('toastPickFolder'));
  try {
    const r = nat ? { path: await nat.postMessage({ action: 'pickFolder' }) } : await api('/api/pick-folder', { method: 'POST' });
    if (r.path) { $('#src').value = r.path; doScan(); }
  }
  catch (e) { toast(e.message, 'error'); }
}
async function doScan() {
  const source = $('#src').value.trim();
  if (!source) { toast(t('toastEnterSource')); $('#src').focus(); return; }
  const k = detectSource(source); if (k && k !== S.addMode) setSource(k, false);
  const b = $('#scanBtn'); b.disabled = true; b.innerHTML = `<span class="spin"></span>${t('btnScanning')}`; $('#scanRes').innerHTML = '';
  try { S.scan = await api('/api/scan', { json: { source } }); S.scan.con = S.gCon; drawScan(); }
  catch (e) { $('#scanRes').innerHTML = `<div class="notice error">${ico('alert')}<div>${esc(e.message)}</div></div>`; }
  finally { b.disabled = false; b.innerHTML = `${ico('search')}${t('btnScan')}`; }
}
const cap = x => x ? x.charAt(0).toUpperCase() + x.slice(1) : '';
// Thư mục Drive riêng tư hoặc video YouTube hội viên/riêng tư: mở sẵn biểu mẫu kết nối
function needLogin(r) {
  const isYt = S.addMode === 'yt' || /youtu\.?be/.test($('#src')?.value || '');
  S.gForm = true; setSource(isYt ? 'yt' : 'drive', false);
  drawAccount({
    title: r.con ? (isYt ? t('needLoginNoPermYt', { label: r.con.label }) : t('needLoginNoPermDrive', { label: r.con.label }))
      : isYt ? t('needLoginYt') : t('needLoginDrive'),
    desc: r.con ? t('needLoginDescOther') : (isYt ? t('needLoginDescYt') : t('needLoginDescDrive')),
  });
  $('#gAcc')?.scrollIntoView({ block: 'nearest', behavior: 'smooth' });
}
async function loadProfiles() {
  const sel = $('#gProfile'); if (!sel) return;
  const br = $('#gBrowser').value, cur = S.gCon?.browser === br ? S.gCon.profile : null;
  let ps = []; try { ps = (await api('/api/google/profiles?browser=' + br)).profiles; } catch (e) { }
  $('#gProfileWrap').classList.toggle('hidden', !ps.length);
  const pick = ps.find(p => p.id !== cur && p.email)?.id;  // ưu tiên tài khoản chưa thử
  sel.innerHTML = ps.map(p => `<option value="${esc(p.id)}" ${p.id === pick ? 'selected' : ''}>${esc(p.email || t('notSignedInGoogle'))} · ${esc(p.name)}${p.id === cur ? t('inUseTag') : ''}</option>`).join('');
}
async function connectGoogle() {
  const b = $('#gBrowser').value, btn = $('#gConnect'), hasProfiles = !$('#gProfileWrap').classList.contains('hidden');
  btn.disabled = true; btn.innerHTML = `<span class="spin"></span>${t('btnConnecting')}`;
  try {
    const r = await api('/api/google/connect', { json: { browser: b, profile: hasProfiles ? $('#gProfile').value : null } });
    S.gForm = false; setGoogle(await api('/api/google/status')); drawAccount();
    toast(r.retried ? t('toastConnectedRetried', { label: r.connection.label, n: r.retried }) : t('toastConnected', { label: r.connection.label }), '', 6000);
    refreshStatus();
    if ($('#src').value.trim() && (S.addMode === 'drive' || S.addMode === 'yt')) doScan();
  } catch (e) { toast(e.message, 'error', 9000); btn.disabled = false; btn.innerHTML = `${ico('link')}${t('btnConnect')}`; }
}
async function disconnectGoogle() {
  const g = await api('/api/google/status'); setGoogle(g);
  const who = `<b>${esc(S.gCon?.label || '')}</b>`, n = g.pending_drive || 0;
  const v = n
    ? await choiceBox({ title: t('discTitle'), body: t('discBodyPending', { n, who }),
        buttons: [{ v: null, label: t('btnCancel') }, { v: 'now', label: t('btnDiscNow'), cls: 'ghost-danger' }, { v: 'later', label: t('btnDiscLater'), cls: 'accent', focus: true }] })
    : (await confirmBox({ title: t('discTitle'), ok: t('btnDisconnect'), danger: true,
        body: t('discBodyNow', { who }) })) && 'now';
  if (!v) return;
  const r = await api('/api/google/disconnect', { json: { now: v === 'now' } });
  setGoogle(await api('/api/google/status')); S.gForm = false; drawAccount();
  toast(r.disconnected ? t('toastDisconnected') : t('toastDiscScheduled', { n: r.pending }));
}
async function cancelDisconnect() {
  await api('/api/google/disconnect/cancel', { method: 'POST' });
  setGoogle(await api('/api/google/status')); drawAccount(); toast(t('toastDiscCancelled'));
}
// Hộp thoại thay cho confirm() mặc định. buttons: [{v, label, cls, focus}] -> Promise(v), null nếu đóng
function choiceBox({ title, body = '', buttons }) {
  return new Promise(res => {
    const el = document.createElement('div'); el.className = 'modal-bg';
    el.innerHTML = `<div class="modal" role="dialog" aria-modal="true"><h3>${esc(title)}</h3><div class="muted">${body}</div>
      <div class="modal-foot">${buttons.map((b, i) => `<button class="btn ${b.cls || ''}" data-i="${i}">${esc(b.label)}</button>`).join('')}</div></div>`;
    const done = v => { el.remove(); document.removeEventListener('keydown', key); res(v); };
    const key = e => { if (e.key === 'Escape') done(null); };
    el.onclick = e => { if (e.target === el) done(null); const b = e.target.closest('[data-i]'); if (b) done(buttons[+b.dataset.i].v); };
    document.addEventListener('keydown', key); document.body.appendChild(el);
    el.querySelector(`[data-i="${Math.max(0, buttons.findIndex(b => b.focus))}"]`).focus();
  });
}
const confirmBox = async ({ title, body = '', ok = t('btnOk'), cancel = t('btnCancel'), danger = false }) =>
  (await choiceBox({ title, body, buttons: [{ v: false, label: cancel, focus: danger }, { v: true, label: ok, cls: danger ? 'danger' : 'accent', focus: !danger }] })) === true;
function drawScan() {
  const r = S.scan, box = $('#scanRes'); if (!box) return;
  if (r.needs_login) { box.innerHTML = ''; needLogin(r); return; }
  const errs = r.errors.length ? `<div class="notice error">${ico('alert')}<div>${r.errors.map(e => { const [h, ...rest] = e.split('\n'); return `<b>${esc(h)}</b>${rest.length ? '<br>' + esc(rest.join('\n')) : ''}`; }).join('<br><br>')}</div></div>` : '';
  if (!r.items.length) { box.innerHTML = errs || `<div class="notice info">${ico('help')}<div>${t('scanNone')}</div></div>`; return; }
  const done = r.items.filter(e => e.status === 'done').length;
  box.innerHTML = errs + `<div class="card results"><div class="results-head"><input type="checkbox" id="selAll" checked><b class="grow">${t('scanFound', { n: r.items.length })}</b>${done ? `<span class="small faint">${t('scanAlreadyDone', { n: done })}</span>` : ''}</div>
    <div class="results-body">${r.items.map(e => `<label class="rrow"><input type="checkbox" class="sel" data-id="${e.item_id}" ${e.status === 'done' ? '' : 'checked'}>
      <div style="min-width:0"><div class="t clamp1">${esc(e.title)}</div>${e.folder ? `<div class="f clamp1">${ico('folder')}${esc(e.folder)}</div>` : ''}</div>
      <span class="c">${e.duration ? fmtDurShort(e.duration) : ''}</span><span class="c">${e.size ? fmtSize(e.size) : ''}</span><span style="text-align:right">${e.status ? badge(e.status) : ''}</span></label>`).join('')}</div>
    <div class="results-foot"><span class="small muted">${t('colCollection')}</span><select class="input" id="coll" style="max-width:240px">${collSelectOptions(r.collection || localStorage.getItem('addColl') || '', true, r.collection || '')}</select>
      <span class="grow"></span><span class="small muted" id="sum"></span><button class="btn accent" id="runBtn">${t('btnProcess')}</button></div></div>`;
  bindCollSelect($('#coll'), v => localStorage.setItem('addColl', v));
  $$('.sel').forEach(c => c.onchange = scanSum); $('#selAll').onchange = e => { $$('.sel').forEach(c => c.checked = e.target.checked); scanSum(); };
  $('#runBtn').onclick = runScan; scanSum();
}
function scanSum() {
  const ids = new Set($$('.sel:checked').map(c => c.dataset.id)), sel = S.scan.items.filter(e => ids.has(e.item_id)), sec = sel.reduce((a, e) => a + (e.duration || 0), 0);
  $('#sum').textContent = sec ? `${fmtDur(sec)} · ~$${(sec / 3600 * 0.25).toFixed(2)}` : ''; $('#runBtn').textContent = sel.length ? t('btnProcessN', { n: sel.length }) : t('btnProcess'); $('#runBtn').disabled = !sel.length;
}
async function runScan() {
  try {
    const r = await api('/api/run', { json: { scan_id: S.scan.scan_id, item_ids: $$('.sel:checked').map(c => c.dataset.id), collection: $('#coll').value } });
    toast(r.added ? t('toastRunAdded', { n: r.added }) : t('toastRunAlready'));
    const c = $('#coll').value.trim(); S.scan = null; await refreshStatus(); location.hash = c ? collHref(c) : '#/';
  } catch (e) { toast(e.message, 'error', 8000); }
}
const MEDIA_EXTS = new Set(['mp4', 'mkv', 'mov', 'webm', 'avi', 'm4v', 'flv', 'wmv', 'ts', 'mp3', 'm4a', 'wav', 'aac', 'flac', 'ogg', 'opus', 'wma', 'amr', '3gp']);
const isMediaFile = f => { const p = (f.name || '').split('.'); return p.length > 1 && MEDIA_EXTS.has(p.pop().toLowerCase()); };
const stemOf = name => String(name || '').replace(/\.[^.]+$/, '');
function mergeModal(avFiles) {
  return new Promise(res => {
    const order = [...avFiles].sort((a, b) => (a.name || '').localeCompare(b.name || '', undefined, { numeric: true, sensitivity: 'base' }));
    let mode = 'separate', titleTouched = false;
    const el = document.createElement('div');
    el.className = 'modal-bg';
    el.innerHTML = `<div class="modal merge-modal" role="dialog" aria-modal="true">
      <h3>${esc(t('mergeTitle', { n: order.length }))}</h3>
      <div class="merge-body">
        <label class="merge-opt on" data-mode="separate"><input type="radio" name="mergeMode" value="separate" checked>
          <div class="grow"><b>${esc(t('mergeSeparate'))}</b><div class="small muted">${esc(t('mergeSeparateDesc'))}</div></div></label>
        <label class="merge-opt" data-mode="merge"><input type="radio" name="mergeMode" value="merge">
          <div class="grow"><b>${esc(t('mergeOne'))}</b><div class="small muted">${esc(t('mergeOneDesc'))}</div></div></label>
        <div class="merge-panel hidden" id="mergePanel">
          <div class="merge-list" id="mergeList"></div>
          <label class="field">${esc(t('mergeTitleLabel'))}<input class="input" id="mergeTitleIn" value="${esc(stemOf(order[0].name))}" autocomplete="off"></label>
        </div>
      </div>
      <div class="modal-foot">
        <button type="button" class="btn" id="mgCancel">${esc(t('btnCancel'))}</button>
        <button type="button" class="btn accent" id="mgOk">${esc(t('btnContinue'))}</button>
      </div></div>`;
    const listEl = el.querySelector('#mergeList'), panel = el.querySelector('#mergePanel'), titleIn = el.querySelector('#mergeTitleIn');
    const drawOrder = (focusIdx, focusDir) => {
      listEl.innerHTML = order.map((f, i) => `<div class="merge-row">
        <span class="merge-idx">${i + 1}</span>
        <span class="clamp1 grow" title="${esc(f.name)}">${esc(f.name)}</span>
        <span class="small faint mono">${fmtSize(f.size)}</span>
        <button type="button" class="btn icon ghost sm merge-mv" data-i="${i}" data-d="-1" ${i === 0 ? 'disabled' : ''} title="${esc(t('moveUp'))}" aria-label="${esc(t('moveUp'))}">${ico('chevUp')}</button>
        <button type="button" class="btn icon ghost sm merge-mv" data-i="${i}" data-d="1" ${i === order.length - 1 ? 'disabled' : ''} title="${esc(t('moveDown'))}" aria-label="${esc(t('moveDown'))}">${ico('chevDown')}</button>
      </div>`).join('');
      if (focusIdx != null) {
        const nextBtn = listEl.querySelector(`.merge-mv[data-i="${focusIdx}"][data-d="${focusDir}"]`);
        if (nextBtn && !nextBtn.disabled) nextBtn.focus();
      }
    };
    const syncMode = () => {
      el.querySelectorAll('.merge-opt').forEach(o => o.classList.toggle('on', o.dataset.mode === mode));
      panel.classList.toggle('hidden', mode !== 'merge');
      if (mode === 'merge') drawOrder();
    };
    const done = v => { el.remove(); document.removeEventListener('keydown', onKey); res(v); };
    const onKey = e => { if (e.key === 'Escape') done(null); };
    const submit = () => done(mode === 'merge' ? { merge: true, order, title: titleIn.value.trim() || stemOf(order[0].name) } : { merge: false });
    el.onclick = e => {
      if (e.target === el) return done(null);
      const mv = e.target.closest('.merge-mv');
      if (mv && !mv.disabled) {
        const i = +mv.dataset.i, d = +mv.dataset.d, j = i + d;
        if (j >= 0 && j < order.length) {
          [order[i], order[j]] = [order[j], order[i]];
          if (!titleTouched) titleIn.value = stemOf(order[0].name);
          drawOrder(j, d);
        }
      }
    };
    el.querySelectorAll('input[name="mergeMode"]').forEach(r => r.onchange = () => { mode = r.value; syncMode(); });
    titleIn.oninput = () => { titleTouched = true; };
    titleIn.onkeydown = e => { if (e.key === 'Enter' && !e.isComposing) { e.preventDefault(); submit(); } };
    el.querySelector('#mgCancel').onclick = () => done(null);
    el.querySelector('#mgOk').onclick = submit;
    document.addEventListener('keydown', onKey);
    document.body.appendChild(el);
    el.querySelector('#mgOk').focus();
  });
}
async function upload(files) {
  const list = [...files]; if (!list.length) return;
  const av = list.filter(isMediaFile), other = list.filter(f => !isMediaFile(f));
  let plan = { merge: false };
  if (av.length >= 2) {
    plan = await mergeModal(av);
    if (!plan) return;
  }
  const coll = ($('#addColl')?.value || '').trim();
  const fd = new FormData();
  if (plan.merge) {
    for (const f of plan.order) fd.append('files', f);
    for (const f of other) fd.append('files', f);
    fd.append('merge', 'true');
    fd.append('title', plan.title);
  } else {
    for (const f of list) fd.append('files', f);
  }
  fd.append('collection', coll);
  toast(t('toastUploading', { n: list.length }), '', 60000);
  try {
    const r = await api('/api/upload', { method: 'POST', body: fd });
    toast(plan.merge ? t('toastMerged', { n: plan.order.length }) : t('toastUploaded', { n: r.added }));
    await refreshStatus();
    location.hash = coll ? collHref(coll) : '#/';
  } catch (e) { toast(e.message, 'error', 8000); }
}

// ---------------------------------------------------------------- record
const REC_DEFAULT_COLL = 'Cuộc họp';  // same name as the CLI default; collection names are data, so not translated
function viewRecord(m) {
  const rec = S.status?.recorder || {};
  if (rec.active) return drawLive(m, rec);
  const savedRecColl = localStorage.getItem('recColl');
  const defaultRecColl = savedRecColl !== null ? savedRecColl : REC_DEFAULT_COLL;
  m.innerHTML = `<div class="page narrow"><div class="head"><div class="grow"><h1>${t('recTitle')}</h1><div class="sub">${t('recSub')}</div></div></div>
    <div class="modes">
      <button class="mode ${S.recMode === 'online' ? 'on' : ''}" data-m="online"><span class="mi">${ico('monitor')}</span><b>${t('recOnlineTitle')}</b><span>${t('recOnlineDesc')}</span></button>
      <button class="mode ${S.recMode === 'inperson' ? 'on' : ''}" data-m="inperson"><span class="mi">${ico('users')}</span><b>${t('recInpersonTitle')}</b><span>${t('recInpersonDesc')}</span></button></div>
    <div class="coll-bar">
      <label for="rColl">${ico('folder')}${t('saveToColl')}</label>
      <select class="input" id="rColl">${collSelectOptions(defaultRecColl, true, REC_DEFAULT_COLL)}</select>
    </div>
    <div class="rec-screen${S.recMode === 'online' ? '' : ' hidden'}" id="recScreenWrap">
      <label class="inline-sw"><span class="switch"><input type="checkbox" id="recScreen" aria-describedby="recScreenHint"><i></i></span><span>${t('recScreenLabel')}</span></label>
      <span class="hint" id="recScreenHint">${t('recScreenHint')}</span>
    </div>
    <button class="btn lg primary" id="rStart" style="width:100%;height:48px;font-size:15px">${ico('mic')}${t('btnStartRec')}</button>
    <div class="small faint" style="text-align:center;margin-top:8px">${t('recNoInputHint')}</div>
    <details class="opts"><summary>${t('recOptsSummary')}</summary>
      <div class="form-grid"><label class="field">${t('recFieldTitle')}<input class="input" id="rTitle" placeholder="${esc(t('recFieldTitlePh'))}"></label>
      <label class="field">${t('recFieldSpk')}<input class="input" id="rSpk" type="number" min="1" max="20" placeholder="${esc(t('recFieldSpkPh'))}"></label></div></details>
    ${rec.error ? `<div class="notice error">${ico('alert')}<div>${esc(rec.error)}</div></div>` : ''}<div class="tips" id="tips"></div></div>`;
  bindCollSelect($('#rColl'), v => localStorage.setItem('recColl', v));
  const rs = $('#recScreen');
  let screenDirty = false, screenSave = Promise.resolve();
  api('/api/settings').then(d => { if (rs && !screenDirty) rs.checked = !!d.settings.record_screen; }).catch(() => { });
  if (rs) rs.onchange = () => {
    screenDirty = true;
    const val = rs.checked;
    screenSave = screenSave.then(() => api('/api/settings', { json: { record_screen: val } })
      .then(() => toast(t('toastSetSaved')))
      .catch(e => toast(e.message, 'error')));
  };
  const syncMode = () => {
    $('#tips').innerHTML = S.recMode === 'online' ? t('tipsOnline') : t('tipsInperson');
    $('#recScreenWrap')?.classList.toggle('hidden', S.recMode !== 'online');
  };
  syncMode();
  $$('.mode').forEach(b => b.onclick = () => { S.recMode = b.dataset.m; localStorage.setItem('recMode', S.recMode); $$('.mode').forEach(x => x.classList.toggle('on', x === b)); syncMode(); });
  $('#rStart').onclick = async () => {
    const b = $('#rStart'); b.disabled = true; b.innerHTML = `<span class="spin"></span>${t('btnStarting')}`;
    localStorage.setItem('recColl', $('#rColl').value);
    await screenSave;
    try { await api('/api/record/start', { json: { title: $('#rTitle').value, collection: $('#rColl').value, mode: S.recMode, speakers: +$('#rSpk').value || null, screen: rs.checked } }); await refreshStatus(); render(); }
    catch (e) { toast(e.message, 'error', 10000); await refreshStatus(); render(); }
  };
}
function drawLive(m, rec) {
  const online = rec.mode !== 'inperson';
  m.innerHTML = `<div class="page narrow"><div class="card live-card"><span class="live-badge"><i></i>${t('liveBadge', { mode: online ? t('recOnlineTitle') : t('recInpersonTitle') })}</span>
    <div class="timer" id="lvTimer">${fmtTs(rec.elapsed * 1000)}</div><div class="muted live-title">${esc(rec.title)}</div>
    <div class="meters"><div class="meter"><span>${ico('mic')}${t('meterMic')}</span><div class="bar"><i id="lvMic"></i></div></div>
      ${online ? `<div class="meter"><span>${ico('monitor')}${t('meterSys')}</span><div class="bar"><i id="lvSys"></i></div></div>` : ''}</div>
    <button class="btn lg danger" id="lvStop">${ico('stop')}${t('btnStopRec')}</button>
    <div class="small faint" style="margin-top:14px">${t('liveHint')}</div></div>
    <div class="card live-tx" id="liveTx"><div class="live-tx-head"><b>${ico('text')}${t('liveTxTitle')}</b><span class="small faint" id="liveTxNote">${t('liveTxConnecting')}</span></div>
      <div class="live-tx-body" id="liveTxBody"><div class="faint small live-empty">${t('liveTxEmpty')}</div></div></div></div>`;
  $('#lvStop').onclick = async () => {
    const b = $('#lvStop'); b.disabled = true; b.innerHTML = `<span class="spin"></span>${t('btnSaving')}`;
    try { const r = await api('/api/record/stop', { method: 'POST' }); await refreshStatus(); toast(t('toastRecSaved')); location.hash = r.item ? '#/item/' + r.item.id : '#/'; }
    catch (e) { toast(e.message, 'error', 10000); b.disabled = false; b.innerHTML = `${ico('stop')}${t('btnStopRec')}`; }
  };
  startMeters(); startLiveTx();
}
// Chép lời trực tiếp: lấy các lượt nói mới ~2,5 lần/giây; câu đang nói dở hiện mờ, tự cuộn xuống cuối
const LTX = { n: 0, rev: -1, timer: 0 };
function startLiveTx() {
  clearTimeout(LTX.timer); LTX.n = 0; LTX.rev = -1;
  const tick = async () => {
    const body = $('#liveTxBody'); if (route().name !== 'record' || !body) return;
    try {
      const r = await api(`/api/record/live?since=${LTX.n}&rev=${LTX.rev}`);
      const note = $('#liveTxNote');
      if (!r.active && !r.n) { $('#liveTx').classList.add('off'); note.textContent = t('liveTxOff'); }
      else note.textContent = r.error ? r.error : t('liveTxStreamingNote');
      const nearBottom = body.scrollHeight - body.scrollTop - body.clientHeight < 60;
      if (r.reset) { body.innerHTML = ''; LTX.n = 0; }
      if (r.rev !== undefined) LTX.rev = r.rev;
      if (r.turns.length) { body.querySelector('.live-empty')?.remove(); body.querySelector('.live-partial-wrap')?.remove();
        body.insertAdjacentHTML('beforeend', r.turns.map(tr => `<div class="ltx ${tr.track}"><span class="who">${esc(r.labels[tr.track] || tr.track)}<span class="ts">${fmtTs(tr.t * 1000)}</span></span>${esc(tr.text)}</div>`).join('')); LTX.n = r.n; }
      body.querySelector('.live-partial-wrap')?.remove();
      const parts = Object.entries(r.partial || {}).filter(([, v]) => v);
      if (parts.length) { body.querySelector('.live-empty')?.remove(); body.insertAdjacentHTML('beforeend', `<div class="live-partial-wrap">${parts.map(([k, v]) => `<div class="ltx ${k} partial"><span class="who">${esc(r.labels[k] || k)}</span>${esc(v)}</div>`).join('')}</div>`); }
      if (!body.children.length) body.innerHTML = `<div class="faint small live-empty">${t('liveTxEmpty')}</div>`;
      if (nearBottom) body.scrollTop = body.scrollHeight;
    } catch (e) { }
    LTX.timer = setTimeout(tick, 400);
  };
  tick();
}
// Thanh âm lượng: lấy mức âm ~12 lần/giây, vẽ 60 khung hình/giây với quán tính kiểu đồng hồ VU
// (lên nhanh, xuống từ từ) nên chuyển động liền mạch thay vì nhảy bậc.
const METER = { target: { mic: 0, sys: 0 }, shown: { mic: 0, sys: 0 }, raf: 0, timer: 0 };
function startMeters() {
  stopMeters();
  const fetchLv = async () => {
    if (route().name !== 'record' || !$('#lvMic')) return stopMeters();
    try { const r = await api('/api/record/levels'); if (r.active) Object.assign(METER.target, r.levels); } catch (e) { }
    METER.timer = setTimeout(fetchLv, 80);
  };
  const frame = () => {
    for (const k of ['mic', 'sys']) {
      const t = Math.min(1, Math.sqrt(METER.target[k] || 0)), s = METER.shown[k];  // căn bậc hai: giọng nhỏ vẫn thấy rõ
      METER.shown[k] = s + (t - s) * (t > s ? 0.35 : 0.08);
      const el = $(k === 'mic' ? '#lvMic' : '#lvSys');
      if (el) el.style.clipPath = `inset(0 ${(100 - METER.shown[k] * 100).toFixed(2)}% 0 0 round 99px)`;  // giữ nguyên dải màu, chỉ hé dần
    }
    METER.raf = requestAnimationFrame(frame);
  };
  fetchLv(); METER.raf = requestAnimationFrame(frame);
}
function stopMeters() { cancelAnimationFrame(METER.raf); clearTimeout(METER.timer); }
async function pollRecorder() {
  if (!S.status?.recorder?.active) return;
  try {
    const r = await api('/api/record/status'); S.status.recorder = r;
    if (!r.active) { if (route().name === 'record') render(); else renderNav(route()); return; }
    renderNav(route());
    if (route().name !== 'record') return;
    const t = $('#lvTimer'); if (t) t.textContent = fmtTs(r.elapsed * 1000);
  } catch (e) { }
}

// ---------------------------------------------------------------- settings
function keyBanner() {
  if (!S.status || S.status.api_key) return '';
  return `<div class="banner" style="margin-bottom:16px">${ico('alert')}<div class="grow">${t('keyBannerMsg')}</div>
    <div class="banner-acts"><a class="btn sm accent" href="#/settings">${ico('gear')}${t('btnOpenSettings')}</a></div></div>`;
}
async function viewSettings(m) {
  const [d, about] = await Promise.all([api('/api/settings'), S.about ? Promise.resolve(S.about) : api('/api/about').catch(() => null)]);
  if (about) S.about = about;
  const st = d.settings, k = d.api_key;
  const sw = (key, title, desc, extra = '') => `<label class="set-row"><div class="grow"><b>${title}</b><div class="small muted">${desc}</div>${extra}</div>
    <span class="switch"><input type="checkbox" data-k="${key}" ${st[key] ? 'checked' : ''}><i></i></span></label>`;
  const piiLabel = pk => { const v = t('pii_' + pk); return v === 'pii_' + pk ? (d.pii_policies[pk] || pk) : v; };
  const pii = `<div class="pii-pols ${st.redact_pii ? '' : 'hidden'}" id="piiPols">${Object.keys(d.pii_policies).map(pk =>
    `<label class="pii-pol"><input type="checkbox" data-pol="${pk}" ${st.pii_policies.includes(pk) ? 'checked' : ''}>${esc(piiLabel(pk))}</label>`).join('')}
    <div class="small faint" style="flex-basis:100%">${t('setPiiNote')}</div></div>`;
  const aboutLinks = about ? [
    { title: 'GitHub repository', desc: 'Source code, releases and roadmap', href: about.repo, icon: 'github' },
    { title: 'Report a bug', desc: 'Open an issue with steps to reproduce', href: about.bug_url || about.issues_url, icon: 'bug' },
    { title: 'Request a feature', desc: 'Suggest an improvement or a new capability', href: about.feature_url || about.issues_url, icon: 'bulb' },
    { title: 'Release notes', desc: 'What changed in each version', href: about.changelog_url || about.releases_url || about.repo, icon: 'history' },
    { title: `${about.license} License`, desc: 'Free to use, modify and distribute', href: about.license_url, icon: 'scale' },
    { title: 'Third-party notices', desc: 'Open-source components and their licenses', href: about.notices_url, icon: 'package' },
  ].filter(x => x.href) : [];
  const aboutHtml = about ? `<div class="set-group" id="aboutGroup"><div class="set-title">${t('setAboutGroup')}</div><div class="card">
      <div class="set-row about-row">
        <div class="grow">
          <div class="about-title-row"><b>Meeting Notetaker</b><span class="ver-pill">v${esc(about.version)}</span></div>
          ${about.can_check ? `<div class="upd-status" id="updStatus" aria-live="polite"></div>` : ''}
        </div>
        ${about.can_check ? `<button type="button" class="btn sm" id="updCheck">${ico('refresh')}${t('btnCheckUpdate')}</button>` : ''}
      </div>
      ${sw('check_updates', t('setAutoUpdTitle'), t('setAutoUpdDesc'))}
      <div class="set-row about-row about-meta">
        ${aboutLinks.length ? `<div class="about-grid">${aboutLinks.map(x => `<a class="about-link" href="${esc(x.href)}" target="_blank" rel="noopener">
          <span class="about-link-ico" aria-hidden="true">${ico(x.icon)}</span>
          <span class="about-link-txt grow"><span class="about-link-title">${esc(x.title)}</span><span class="about-link-desc clamp1">${esc(x.desc)}</span></span>
          <span class="about-link-ext" aria-hidden="true">${ico('ext')}</span></a>`).join('')}</div>` : ''}
        <div class="about-foot small faint">${esc(about.copyright)} · Open-source software released under the ${esc(about.license)} License.</div>
      </div>
    </div></div>` : '';
  m.innerHTML = `<div class="page narrow"><div class="head"><div class="grow"><h1>${t('setTitle')}</h1>
      <div class="sub">${t('setSub')}</div></div></div>
    <div class="set-group"><div class="set-title">${t('setLangGroup')}</div><div class="card">
      <div class="set-row"><div class="grow"><b>${t('setUiLangTitle')}</b><div class="small muted">${t('setUiLangDesc')}</div></div>
        <select class="input" id="uiLangSel" style="width:auto;min-width:140px">
          <option value="vi" ${LANG === 'vi' ? 'selected' : ''}>Tiếng Việt</option>
          <option value="en" ${LANG === 'en' ? 'selected' : ''}>English</option>
        </select></div>
      <div class="set-row"><div class="grow"><b>${t('setNoteLangTitle')}</b><div class="small muted">${t('setNoteLangDesc')}</div></div>
        <select class="input" id="noteLangSel" style="width:auto;min-width:180px">
          <option value="auto" ${(st.note_lang || 'auto') === 'auto' ? 'selected' : ''}>${t('noteLangAuto')}</option>
          <option value="vi" ${st.note_lang === 'vi' ? 'selected' : ''}>${t('noteLangVi')}</option>
          <option value="en" ${st.note_lang === 'en' ? 'selected' : ''}>${t('noteLangEn')}</option>
          <option value="match" ${st.note_lang === 'match' ? 'selected' : ''}>${t('noteLangMatch')}</option>
        </select></div>
    </div></div>
    <div class="set-group"><div class="set-title">${t('setKeyGroup')}</div><div class="card key-card ${k.set ? '' : 'missing'}">
      <div class="small muted">${k.set ? t('setKeyHas', { masked: esc(k.masked) }) : t('setKeyMissing')}
        <a href="https://www.assemblyai.com/app/api-keys" target="_blank" rel="noopener" style="color:var(--accent-text)">${t('setGetKey')}</a></div>
      <div class="key-row"><input class="input" id="aaiKey" type="password" placeholder="${esc(k.set ? t('setKeyPhNew') : t('setKeyPhFirst'))}" autocomplete="off" spellcheck="false">
        <button class="btn primary" id="aaiKeySave">${k.set ? t('btnReplaceKey') : t('btnSaveKey')}</button></div>
      <div class="small faint">${t('setKeySavedIn', { path: esc(k.env_file) })}</div>
    </div></div>
    <div class="set-group"><div class="set-title">${t('setVideoGroup')}</div><div class="card">
      ${sw('extract_images', t('setExtractImgTitle'), t('setExtractImgDesc'))}
      ${sw('record_screen', t('setRecScreenTitle'), t('setRecScreenDesc'))}
    </div></div>
    <div class="set-group"><div class="set-title">${t('setRecGroup')}</div><div class="card">
      ${sw('live_transcript', t('setLiveTitle'), t('setLiveDesc'))}
    </div></div>
    <div class="set-group"><div class="set-title">${t('setAnalysisGroup')}</div><div class="card">
      ${sw('aai_speaker_id', t('setSpkIdTitle'), t('setSpkIdDesc'))}
      ${sw('entity_detection', t('setEntTitle'), t('setEntDesc'))}
      ${sw('redact_pii', t('setPiiTitle'), t('setPiiDesc'), pii)}
      ${sw('sentiment_analysis', t('setSentiTitle'), t('setSentiDesc'))}
    </div></div>
    <div class="set-group"><div class="set-title">${t('setTermsGroup')}</div><div class="card terms-card">
      <div class="small muted">${t('setTermsDesc')}</div>
      <div class="terms-list" id="termsList"></div>
      <div class="terms-row">
        <input class="input grow" id="termIn" placeholder="${esc(t('setTermsPh'))}" autocomplete="off">
        <button type="button" class="btn" id="termAdd">${ico('plus')}${t('btnAdd')}</button>
      </div>
    </div></div>
    <div class="set-group"><div class="set-title">${t('setModelsGroup')}</div><div class="card models">
      <div class="model-row"><span>${t('modStt')}</span><b>${esc(d.speech_models.join(' → '))}</b><span class="small faint">${t('modSttDesc')}</span></div>
      <div class="model-row"><span>${t('modSmart')}</span><b>${esc(d.models.smart)}</b><span class="small faint">${t('modSmartDesc')}</span></div>
      <div class="model-row"><span>${t('modFast')}</span><b>${esc(d.models.fast)}</b><span class="small faint">${t('modFastDesc')}</span></div>
      <div class="model-row"><span>${t('modFallback')}</span><b>${esc(d.fallbacks.join(', '))}</b><span class="small faint">${t('modFallbackDesc')}</span></div>
      <div class="small faint" style="padding:10px 16px 14px">${t('modFooter', { path: esc(d.api_key.env_file), file: esc(d.api_key.env_file.split('/').pop()) })}</div>
    </div></div>
    ${aboutHtml}</div>`;
  const save = async (patch, silent = false) => { try { const r = await api('/api/settings', { json: patch }); if (!silent) toast(t('toastSetSaved')); return r; } catch (e) { toast(e.message, 'error'); return null; } };
  $('#uiLangSel').onchange = e => setLang(e.target.value);
  $('#noteLangSel').onchange = e => save({ note_lang: e.target.value });
  $$('.switch input').forEach(i => i.onchange = async () => {
    if (i.dataset.k === 'redact_pii') $('#piiPols').classList.toggle('hidden', !i.checked);
    const r = await save({ [i.dataset.k]: i.checked });
    if (r && i.dataset.k === 'check_updates' && i.checked) {
      const u = await checkUpdate(false);
      if (u?.available) renderUpdStatus(u);
    }
  });
  $$('[data-pol]').forEach(i => i.onchange = () => save({ pii_policies: $$('[data-pol]:checked').map(x => x.dataset.pol) }));
  if (about?.can_check) {
    $('#updCheck').onclick = runUpdateCheck;
    if (S.update?.available) renderUpdStatus(S.update);
  }
  let terms = [...(st.keyterms || [])];
  const termsList = $('#termsList'), termIn = $('#termIn'), termAdd = $('#termAdd');
  const drawTerms = () => {
    termsList.innerHTML = terms.length
      ? terms.map((w, i) => `<span class="chip term-chip"><span>${esc(w)}</span><button type="button" class="term-x" data-ti="${i}" title="${esc(t('btnRemove'))}" aria-label="${esc(t('btnRemove'))} ${esc(w)}">&times;</button></span>`).join('')
      : `<span class="small faint">${t('setTermsEmpty')}</span>`;
  };
  const addTerms = async () => {
    const incoming = termIn.value.split(',').map(x => x.trim().replace(/\s+/g, ' ')).filter(Boolean);
    if (!incoming.length) { termIn.focus(); return; }
    termAdd.disabled = true;
    const r = await save({ keyterms: [...terms, ...incoming] }, true);
    termAdd.disabled = false;
    if (!r) return;
    terms = r.settings.keyterms || [];
    termIn.value = '';
    drawTerms();
    const saved = new Set(terms.map(x => x.toLowerCase()));
    toast(incoming.some(x => !saved.has(x.toLowerCase())) ? t('toastTermRejected') : t('toastSetSaved'));
  };
  termsList.onclick = async e => {
    const x = e.target.closest('.term-x'); if (!x) return;
    const r = await save({ keyterms: terms.filter((_, i) => i !== +x.dataset.ti) });
    if (r) { terms = r.settings.keyterms || []; drawTerms(); }
  };
  termAdd.onclick = addTerms;
  termIn.onkeydown = e => { if (e.key === 'Enter' && !e.isComposing) { e.preventDefault(); addTerms(); } };
  drawTerms();
  const saveKey = async () => {
    const inp = $('#aaiKey'), btn = $('#aaiKeySave'), key = inp.value.trim();
    if (!key) { inp.focus(); return; }
    btn.disabled = true;
    try { await api('/api/settings/api-key', { json: { key } }); toast(t('toastKeySaved')); await refreshStatus(); viewSettings(m); }
    catch (e) { toast(e.message, 'error'); btn.disabled = false; }
  };
  $('#aaiKeySave').onclick = saveKey; $('#aaiKey').onkeydown = e => { if (e.key === 'Enter') saveKey(); };
}

// ---------------------------------------------------------------- ask
function viewAsk(m) {
  const scope = S.askItem ? t('askScopeItem', { title: S.askItem.title }) : t('askScopeAll');
  m.innerHTML = `<div class="page narrow" style="display:flex;flex-direction:column;min-height:100%">
    <div class="head"><div class="grow"><h1>${t('askTitle')}</h1><div class="sub">${t('askSub', { scope: esc(scope) })}${S.askItem ? ` <a href="#" style="color:var(--accent-text)" onclick="S.askItem=null;S.chat=[];render();return false">${t('askSwitchAll')}</a>` : ''}</div></div>
      ${S.chat.length ? `<button class="btn" onclick="S.chat=[];render()">${ico('plus')}${t('btnNewChat')}</button>` : ''}</div>
    <div class="chat grow" id="chat"></div>
    <div class="composer"><div class="box"><input id="qin" placeholder="${esc(t('askPh'))}" autocomplete="off"><button class="btn primary" id="send">${ico('send')}${t('btnSend')}</button></div></div></div>`;
  drawChat(); const q = $('#qin'); q.focus(); q.onkeydown = e => { if (e.key === 'Enter') askQ(); }; $('#send').onclick = askQ;
}
function drawChat() {
  const el = $('#chat'); if (!el) return;
  if (!S.chat.length) {
    const sug = S.askItem ? t('askSugItem') : t('askSugAll');
    el.innerHTML = `<div class="empty"><div class="ico">${ico('chat')}</div><h3>${t('askEmptyTitle')}</h3><p>${t('askEmptyDesc')}</p>
      <div class="hints" style="justify-content:center">${sug.map(s => `<button class="chip" onclick="$('#qin').value=this.textContent;askQ()">${esc(s)}</button>`).join('')}</div></div>`; return;
  }
  el.innerHTML = S.chat.map(c => c.role === 'user' ? `<div class="msg-q">${esc(c.content)}</div>` : `<div class="msg-a"><div class="body">${c.pending ? '<div class="typing"><i></i><i></i><i></i></div>' : `<div class="prose">${md(c.content)}</div>`}</div>
    ${(c.sources || []).length ? `<div class="sources">${c.sources.map(s => `<span class="source" onclick="location.hash='#/item/${s.item_id}'" title="${esc(s.text)}"><b>${s.n}</b><span class="clamp1">${esc(s.title)}</span><span class="faint mono">${esc(s.ts)}</span></span>`).join('')}</div>` : ''}</div>`).join('');
  el.lastElementChild?.scrollIntoView({ block: 'end' });
}
async function askQ() {
  const q = $('#qin').value.trim(); if (!q) return;
  const history = S.chat.filter(c => !c.pending).map(c => ({ role: c.role, content: c.content }));
  S.chat.push({ role: 'user', content: q }, { role: 'assistant', pending: true, content: '' }); $('#qin').value = ''; drawChat();
  try { const r = await api('/api/ask', { json: { question: q, item_id: S.askItem?.id || null, history } }); S.chat[S.chat.length - 1] = { role: 'assistant', content: r.answer, sources: r.sources }; }
  catch (e) { S.chat[S.chat.length - 1] = { role: 'assistant', content: t('errPrefix') + e.message }; }
  if (route().name === 'ask') viewAsk($('#main'));
}

// ---------------------------------------------------------------- search
function viewSearch(m) {
  m.innerHTML = `<div class="page narrow"><div class="head"><div class="grow"><h1>${t('searchTitle')}</h1><div class="sub">${t('searchSub')}</div></div></div>
    <div class="big-input"><input class="input lg grow" id="sq" placeholder="${esc(t('searchPh'))}" autocomplete="off"><button class="btn lg primary" id="sBtn">${t('btnSearch')}</button></div><div id="sres" style="margin-top:18px"></div></div>`;
  const q = $('#sq'); q.focus(); q.onkeydown = e => { if (e.key === 'Enter') doSearch(); }; $('#sBtn').onclick = doSearch;
  if (S.lastQ) { q.value = S.lastQ; doSearch(); }
}
async function doSearch() {
  const q = $('#sq').value.trim(); if (!q) return; S.lastQ = q;
  const rs = await api('/api/search?q=' + encodeURIComponent(q));
  $('#sres').innerHTML = rs.length ? `<div class="small faint" style="margin-bottom:8px">${t('searchCount', { n: rs.length })}</div><div class="card">${rs.map(r => `<div class="hit" onclick="location.hash='#/item/${r.item_id}'">
    <div class="row"><b class="grow clamp1">${esc(r.title)}</b><span class="ts">${ico('play')}${esc(r.ts)}</span></div><div class="txt">${highlight(snippet(r.text.split('\n').slice(1).join(' '), q), q)}</div></div>`).join('')}</div>`
    : `<div class="card empty"><p>${t('searchNone', { q: esc(q) })}</p></div>`;
}

// ---------------------------------------------------------------- storage
async function viewStorage(m) {
  const s = await api('/api/storage');
  const rel = p => String(p).replace(s.root, 'meeting-notetaker');
  const row = (key, icon, title, desc, path, nums) => `<div class="store"><span class="si">${ico(icon)}</span><div style="min-width:0"><b>${title}</b><p>${desc}</p><code title="${esc(path)}">${esc(rel(path))}</code><div class="nums">${nums}</div></div>
    <button class="btn sm" onclick="openStore('${key}')">${ico('folder')}${t('btnOpenFinder')}</button></div>`;
  m.innerHTML = `<div class="page narrow">
    <div class="head"><div class="grow"><h1>${t('storeTitle')}</h1><div class="sub">${t('storeSub')}</div></div></div>
    <div class="card">
      ${row('kb', 'file', t('stKbTitle'), t('stKbDesc'), s.kb.path, t('stKbNums', { notes: s.kb.files, imgs: s.kb.assets.files, size: fmtSize(s.kb.bytes + s.kb.assets.bytes) }))}
      ${row('db', 'db', t('stDbTitle'), t('stDbDesc'), s.db.path, t('stDbNums', { items: s.db.items, chunks: s.db.chunks, size: fmtSize(s.db.bytes) }))}
      ${row('transcripts', 'text', t('stTrTitle'), t('stTrDesc'), s.transcripts.path, t('stTrNums', { files: s.transcripts.files, size: fmtSize(s.transcripts.bytes) }))}
      ${row('frames', 'image', t('stFrTitle'), t('stFrDesc'), s.frames.path, t('stFrNums', { files: s.frames.files, size: fmtSize(s.frames.bytes) }))}
      ${row('audio', 'music', t('stAuTitle'), t('stAuDesc'), s.audio.path, t('stAuNums', { files: s.audio.files, size: fmtSize(s.audio.bytes) }))}
    </div>
    <div class="head" style="margin:28px 0 12px"><div class="grow"><h1 style="font-size:16px">${t('stLinkTitle')}</h1></div></div>
    <div class="flow">
      <div class="node">${t('stNode1')}</div>
      <div class="arrow">${ico('arrow')}</div>
      <div class="node">${t('stNode2')}</div>
      <div class="arrow">${ico('arrow')}</div>
      <div class="node">${t('stNode3')}</div>
    </div>
    <pre class="tree" style="margin-top:14px"><b>meeting-notetaker/</b>
├─ <b>kb/</b>                              <i># Knowledge Base (.md notes, Obsidian-ready)</i>
│  └─ collection/
│     ├─ 2026-02-12-meeting-…-zT5Vck.md   <i># ![slide](assets/…/f_000542000.jpg)</i>
│     └─ assets/2026-02-12-meeting-…-zT5Vck/
│        └─ f_000542000.jpg            <i># frame @ 9:02</i>
└─ <b>data/</b>
   ├─ notetaker.sqlite                 <i># FTS search &amp; Ask AI index</i>
   ├─ transcripts/yt_AbCdEfGhIjK.json         <i># utterances: {s, e, spk, text}</i>
   ├─ transcripts/yt_AbCdEfGhIjK.frames.json  <i># slides: {t, file, ocr, title, summary}</i>
   ├─ frames/yt_AbCdEfGhIjK/f_000542000.jpg
   └─ media/audio/yt_AbCdEfGhIjK.ogg</pre>
    <div class="card pad" style="margin-top:16px"><div class="small" style="display:grid;grid-template-columns:140px 1fr;gap:8px 12px">
      <span class="faint">${t('stMetaRoot')}</span><code title="${esc(s.root)}">${esc(s.root)}</code>
      <span class="faint">${t('stMetaEnv')}</span><span><code title="${esc(s.env)}">${esc(s.env.split('/').pop())}</code> <span class="muted">${t('stMetaEnvHint')}</span></span>
      <span class="faint">${t('stMetaStt')}</span><span>AssemblyAI · ${esc(s.models.stt.join(' → '))}</span>
      <span class="faint">${t('stMetaLlm')}</span><span>LLM Gateway · ${esc(s.models.llm)} / ${esc(s.models.fast)}</span></div></div></div>`;
}
async function openStore(key) { try { await api('/api/open', { json: { key } }); } catch (e) { toast(e.message, 'error'); } }

// ---------------------------------------------------------------- ⌘K palette
function openPalette() { $('#paletteBg').classList.add('on'); const q = $('#palQ'); q.value = ''; drawPalette(''); q.focus(); }
function closePalette() { $('#paletteBg').classList.remove('on'); }
async function drawPalette(q) {
  if (!S.items.length) { try { S.items = await api('/api/items'); } catch (e) { } }
  const cmds = [['#/record', 'mic', t('navRecord')], ['#/add', 'download', t('navAdd')], ['#/ask', 'chat', t('navAsk')], ['#/search', 'search', t('palSearchCmd')], ['#/settings', 'gear', t('navSettings')], ['#/storage', 'hdd', t('navStorage')]];
  const f = fold(q.trim());
  const its = S.items.filter(i => !f || fold(`${i.recap_title || ''} ${i.title}`).includes(f)).slice(0, 8);
  const cs = cmds.filter(c => !f || fold(c[2]).includes(f));
  $('#palRes').innerHTML = its.map((i, k) => `<div class="opt ${k === 0 ? 'on' : ''}" data-h="#/item/${i.id}">${ico(srcInfo(i.source_type)[0])}<span class="clamp1">${esc(i.recap_title || i.title)}</span><span class="k">${fmtDate(i.recorded_at)}</span></div>`).join('')
    + cs.map((c, k) => `<div class="opt ${!its.length && k === 0 ? 'on' : ''}" data-h="${c[0]}">${ico(c[1])}<span>${c[2]}</span><span class="k">${t('cmdLabel')}</span></div>`).join('')
    + (f ? `<div class="opt" data-h="#/search" data-q="${esc(q)}">${ico('search')}<span>${t('searchAllFor', { q: esc(q) })}</span></div>` : '');
  $$('#palRes .opt').forEach(o => o.onclick = () => go(o));
}
function go(o) { if (o.dataset.q) S.lastQ = o.dataset.q; closePalette(); location.hash = o.dataset.h; if (o.dataset.h === '#/search' && route().name === 'search') render(); }
$('#palQ').addEventListener('input', e => drawPalette(e.target.value));
$('#palQ').addEventListener('keydown', e => {
  const opts = $$('#palRes .opt'), i = opts.findIndex(o => o.classList.contains('on'));
  if (e.key === 'ArrowDown' || e.key === 'ArrowUp') { e.preventDefault(); const n = (i + (e.key === 'ArrowDown' ? 1 : -1) + opts.length) % opts.length; opts.forEach((o, k) => o.classList.toggle('on', k === n)); opts[n]?.scrollIntoView({ block: 'nearest' }); }
  if (e.key === 'Enter' && opts[i]) go(opts[i]);
});
document.addEventListener('keydown', e => {
  if ((e.metaKey || e.ctrlKey) && e.key.toLowerCase() === 'k') { e.preventDefault(); $('#paletteBg').classList.contains('on') ? closePalette() : openPalette(); }
  if (e.key === 'Escape') { closePalette(); closeLightbox(); }
});

// ---------------------------------------------------------------- loop
async function tick() {
  try {
    const changed = await refreshStatus(), r = route();
    if (changed && (r.name === 'library' || r.name === 'bo-suu-tap')) { const y = $('#main').scrollTop; await viewLibrary($('#main'), r.name === 'bo-suu-tap' ? collFromSlug(r.arg) : null); $('#main').scrollTop = y; }
    if (r.name === 'record' && !!S.status.recorder?.active !== !!$('#lvTimer')) render();
  } catch (e) { }
}
(async () => {
  try { await refreshStatus(); } catch (e) { }
  api('/api/about').then(a => { S.about = a; renderNav(route()); }).catch(() => { });
  render();
  checkUpdate(false);
  setInterval(tick, 4000);
  setInterval(pollRecorder, 500);
  setInterval(() => checkUpdate(false), 3600 * 1000);
})();
