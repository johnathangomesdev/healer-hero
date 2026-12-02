// Rotas de feedback para o Worker `healerhero` (HealerHero-cloud/src/worker.js).
// Copie as funções para o worker.js (ou importe este arquivo) e ligue as rotas no roteador:
//
//   if (url.pathname === '/api/feedback' && request.method === 'POST') return withCors(await feedbackPost(request, env));
//   if (url.pathname === '/api/admin/feedback' && request.method === 'GET') return withCors(await feedbackList(request, env, url));
//   if (url.pathname === '/api/admin/feedback/done' && request.method === 'POST') return withCors(await feedbackDone(request, env));
//
// `withCors` = o mesmo tratamento de CORS (ALLOWED_ORIGINS) que /api/t e /api/save já usam. O jogo só considera
// o envio confirmado quando consegue LER a resposta (r.ok), então a resposta PRECISA ter os cabeçalhos de CORS
// (Access-Control-Allow-Origin) — sem isso a mensagem fica na fila do navegador e é reenviada (o fid evita duplicar).
// O POST vem como text/plain (sem preflight), igual ao /api/t.
//
// Admin: use a MESMA verificação de senha (ADMIN_KEY) que /api/admin/stats já usa; `isAdmin` abaixo é só um padrão.

const FB_MAX_PER_HOUR = 15; // por IP

function fbJson(obj, status = 200) {
  return new Response(JSON.stringify(obj), { status, headers: { 'content-type': 'application/json; charset=utf-8' } });
}
const fbStr = (v, n) => (typeof v === 'string' ? v : v == null ? '' : String(v)).slice(0, n);
const fbInt = (v, lo, hi) => { const x = Math.round(Number(v) || 0); return Math.max(lo, Math.min(hi, x)); };

async function fbIpHash(request, env) {
  const ip = request.headers.get('CF-Connecting-IP') || '';
  const key = await crypto.subtle.importKey('raw', new TextEncoder().encode(env.SESSION_SECRET || 'hh'), { name: 'HMAC', hash: 'SHA-256' }, false, ['sign']);
  const sig = await crypto.subtle.sign('HMAC', key, new TextEncoder().encode('fb|' + ip));
  return [...new Uint8Array(sig)].slice(0, 12).map(b => b.toString(16).padStart(2, '0')).join('');
}

export async function feedbackPost(request, env) {
  let b;
  try { b = JSON.parse(await request.text()); } catch (e) { return fbJson({ error: 'json' }, 400); }
  if (!b || typeof b !== 'object') return fbJson({ error: 'json' }, 400);
  const fid = fbStr(b.fid, 40);
  const kind = b.kind === 'bug' ? 'bug' : 'rate';
  const text = fbStr(b.text, 1000).trim();
  const stars = kind === 'rate' ? fbInt(b.stars, 0, 5) : 0;
  if (!/^[a-z0-9]{6,40}$/.test(fid)) return fbJson({ error: 'fid' }, 400);
  if (kind === 'bug' && text.length < 3) return fbJson({ error: 'text' }, 400);
  if (kind === 'rate' && !stars && !text) return fbJson({ error: 'empty' }, 400);

  const ipHash = await fbIpHash(request, env);
  const now = Date.now();
  const recent = await env.DB.prepare('SELECT COUNT(*) AS n FROM feedback WHERE ip_hash = ? AND created > ?').bind(ipHash, now - 3600e3).first();
  if (recent && recent.n >= FB_MAX_PER_HOUR) return fbJson({ error: 'limit' }, 429);

  const cat = ['sugestao', 'comentario', 'bug'].includes(b.cat) ? b.cat : (kind === 'bug' ? 'bug' : 'comentario');
  await env.DB.prepare(`INSERT OR IGNORE INTO feedback (fid, created, t, kind, stars, cat, text, trig, ver, host, lang, mob, vid, ua, scr, st, errs, ip_hash)
      VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)`).bind(
    fid, now, fbInt(b.t, 0, 9e15), kind, stars, cat, text, fbStr(b.trigger, 12),
    fbStr(b.ver, 40), fbStr(b.host, 30), fbStr(b.lang, 4), b.mob ? 1 : 0, fbStr(b.vid, 40),
    fbStr(b.ua, 250), fbStr(b.scr, 30), fbStr(JSON.stringify(b.st || {}), 600), kind === 'bug' ? fbStr(JSON.stringify(b.errs || []), 2000) : '', ipHash
  ).run();
  return fbJson({ ok: true });
}

// padrão: senha no cabeçalho x-admin-key ou "Authorization: Bearer <senha>" — troque pela verificação que o painel já usa
function isAdmin(request, env) {
  const h = request.headers.get('x-admin-key') || (request.headers.get('authorization') || '').replace(/^Bearer\s+/i, '');
  return !!env.ADMIN_KEY && h === env.ADMIN_KEY;
}

export async function feedbackList(request, env, url) {
  if (!isAdmin(request, env)) return fbJson({ error: 'auth' }, 401);
  const limit = fbInt(url.searchParams.get('limit') || 200, 1, 1000);
  const kind = url.searchParams.get('kind'); // 'rate' | 'bug' | null
  const q = kind === 'rate' || kind === 'bug'
    ? env.DB.prepare('SELECT * FROM feedback WHERE kind = ? ORDER BY created DESC LIMIT ?').bind(kind, limit)
    : env.DB.prepare('SELECT * FROM feedback ORDER BY created DESC LIMIT ?').bind(limit);
  const rows = (await q.all()).results || [];
  const sum = await env.DB.prepare(`SELECT COUNT(*) AS n, AVG(NULLIF(stars, 0)) AS avg,
      SUM(stars = 1) AS s1, SUM(stars = 2) AS s2, SUM(stars = 3) AS s3, SUM(stars = 4) AS s4, SUM(stars = 5) AS s5,
      SUM(kind = 'bug') AS bugs, SUM(kind = 'bug' AND done = 0) AS bugsOpen FROM feedback`).first();
  for (const r of rows) { try { r.st = JSON.parse(r.st || '{}'); } catch (e) { } try { r.errs = JSON.parse(r.errs || '[]'); } catch (e) { } delete r.ip_hash; }
  return fbJson({ summary: sum, rows });
}

export async function feedbackDone(request, env) {
  if (!isAdmin(request, env)) return fbJson({ error: 'auth' }, 401);
  let b; try { b = JSON.parse(await request.text()); } catch (e) { return fbJson({ error: 'json' }, 400); }
  await env.DB.prepare('UPDATE feedback SET done = ? WHERE fid = ?').bind(b.done ? 1 : 0, fbStr(b.fid, 40)).run();
  return fbJson({ ok: true });
}
