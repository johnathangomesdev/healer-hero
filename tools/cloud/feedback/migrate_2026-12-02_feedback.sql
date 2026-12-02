-- Avaliações, sugestões, comentários e relatórios de bug enviados pelo jogo (POST /api/feedback).
-- Aplicar no D1 (a partir da pasta HealerHero-cloud):
--   npx wrangler d1 execute healerhero-arena --remote --file=migrate_2026-12-02_feedback.sql
CREATE TABLE IF NOT EXISTS feedback (
  fid      TEXT PRIMARY KEY,      -- id gerado no navegador (reenvio da fila não duplica)
  created  INTEGER NOT NULL,      -- ms, hora do servidor
  t        INTEGER,               -- ms, hora do aparelho quando o jogador enviou
  kind     TEXT NOT NULL,         -- 'rate' | 'bug'
  stars    INTEGER,               -- 0..5 (0 = sem nota)
  cat      TEXT,                  -- 'sugestao' | 'comentario' | 'bug'
  text     TEXT,                  -- até 1000 caracteres
  trig     TEXT,                  -- de onde veio: 'boss' | 'quit' | 'menu' | 'jogo'
  ver      TEXT, host TEXT, lang TEXT, mob INTEGER, vid TEXT,
  ua       TEXT, scr TEXT,
  st       TEXT,                  -- JSON: fase, ato, ciclo, nível, classe, tempo de jogo...
  errs     TEXT,                  -- JSON: últimos erros de JavaScript (só bug)
  ip_hash  TEXT,                  -- HMAC do IP (limite de envios), nunca o IP
  done     INTEGER DEFAULT 0      -- marcado como resolvido/lido no painel
);
CREATE INDEX IF NOT EXISTS feedback_created ON feedback(created);
CREATE INDEX IF NOT EXISTS feedback_ip ON feedback(ip_hash, created);
