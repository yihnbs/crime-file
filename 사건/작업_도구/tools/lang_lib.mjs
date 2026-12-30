// 언어 검사 도우미: 언어를 정해 놓고 켜고, 화면에 남은 한글과 넘침을 찾는다
import { launch } from './drive.mjs';
export const G = process.env.GAME ?? 'http://localhost:8894/';
export async function open(lang, { size = '', ...o } = {}) {
  const x = await launch(o);
  await x.page.addInitScript(([l, z]) => { if (sessionStorage.getItem('set')) return; sessionStorage.setItem('set', 1); const k = Object.keys(localStorage).find((n) => n.includes('settings')) ?? 'whiteout.settings'; const s = JSON.parse(localStorage.getItem(k) ?? '{}'); s.lang = l; if (z) s.textSize = z; localStorage.setItem(k, JSON.stringify(s)); }, [lang, size]);
  return x;
}
/** 보이는 글 가운데 한글, 칸 밖으로 넘친 글 */
export const scan = (page) => page.evaluate(() => {
  const out = { hangul: [], over: [] };
  const vis = (e) => { for (let n = e; n && n.nodeType === 1; n = n.parentElement) { const c = getComputedStyle(n); if (c.display === 'none' || c.visibility === 'hidden' || +c.opacity === 0) return false; } return e.getClientRects().length > 0; };
  const w = document.createTreeWalker(document.getElementById('stage') ?? document.body, NodeFilter.SHOW_TEXT); const st = (document.getElementById('stage') ?? document.body).getBoundingClientRect();
  while (w.nextNode()) { const n = w.currentNode; const s = n.data.trim(); const e = n.parentElement; if (!s || !vis(e)) continue;
    if (/[가-힣ㄱ-ㅎ]/.test(s)) out.hangul.push(s.slice(0, 60));
    const r = document.createRange(); r.selectNodeContents(n); const b = r.getBoundingClientRect(); if (!b.width) continue;
    if (b.right > st.right + 1 || b.left < st.left - 1 || b.bottom > st.bottom + 1 || b.top < st.top - 1) { if (!e.closest('.ticker,[class*=scroll]')) out.over.push('화면 밖: ' + s.slice(0, 40)); }
    for (let p = e; p && p.id !== 'stage'; p = p.parentElement) { const c = getComputedStyle(p); if (c.overflowX === 'hidden' || c.overflowX === 'clip') { const q = p.getBoundingClientRect(); if ((b.right > q.right + 1.5 || (b.bottom > q.bottom + 1.5 && c.overflowY !== 'auto' && c.overflowY !== 'scroll')) && !p.closest('.ticker')) out.over.push(`${p.id || p.className}: ${s.slice(0, 40)}`); break; } if (c.overflowY === 'auto' || c.overflowY === 'scroll') break; }
  }
  for (const e of document.querySelectorAll('#stage [aria-label], #stage [title], #stage [placeholder]')) for (const a of ['aria-label', 'title', 'placeholder']) { const v = e.getAttribute(a); if (v && /[가-힣]/.test(v)) out.hangul.push(`${a}=${v}`); }
  out.over = [...new Set(out.over)]; out.hangul = [...new Set(out.hangul)]; return out;
});
