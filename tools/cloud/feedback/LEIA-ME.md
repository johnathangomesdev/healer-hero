# Feedback (avaliação, sugestão, comentário e bug): lado do servidor

O jogo (`index.html`, módulo `FEEDBACK`) já envia tudo para `POST /api/feedback` no Worker `healerhero`.
Enquanto a rota não existir, as mensagens ficam guardadas no navegador de cada jogador (`hh_fb_queue`, até 20)
e são reenviadas quando o jogo é aberto de novo. Nada se perde, e o `fid` impede duplicar.

## Para ligar no servidor (no PC que tem a pasta `Desktop\HealerHero-cloud`)

1. **Banco:** copie `migrate_2026-12-02_feedback.sql` para `HealerHero-cloud` e rode
   `npx wrangler d1 execute healerhero-arena --remote --file=migrate_2026-12-02_feedback.sql`.
2. **Worker:** leve as funções de `feedback_worker.js` para `src/worker.js` e ligue as 3 rotas, conforme o comentário
   no topo do arquivo. Confira:
   - o nome do binding do D1 (o código usa `env.DB`; troque pelo que o `wrangler.jsonc` usa);
   - as respostas precisam passar pelo **mesmo CORS** de `/api/t` (o jogo só tira a mensagem da fila se ler `r.ok`);
   - troque `isAdmin` pela verificação de senha que `/api/admin/stats` já usa (ADMIN_KEY).
3. **Painel** (`src/painel.html`): acrescente uma aba "Feedback" que lê `GET /api/admin/feedback?limit=200`
   (opcional `&kind=rate|bug`). Ela recebe `{summary: {n, avg, s1..s5, bugs, bugsOpen}, rows: [...]}`. Cada linha
   traz `kind, stars, cat, text, trig, ver, host, lang, mob, ua, scr, st{stage, act, cyc, lvl, stance, tut, playTime},
   errs[], done, created`. `POST /api/admin/feedback/done {fid, done}` marca como resolvido.
4. Publique com `deploy.ps1`.

## Quando o jogo pede a avaliação

- 1º chefe vencido no **Normal** (Ato II em diante, fora do tutorial): uma vez por aparelho (`hh_fb_boss`).
  O avanço automático espera a resposta.
- Ao clicar em **Sair** (no menu inicial e no menu do jogo): uma vez por sessão e só se o jogador ainda não deu
  estrelas (`hh_fb_rated`). "Sair sem avaliar" segue com a saída.
- **Reportar bug:** botão "Bug" no menu inicial (ao lado do Ranking) e "🐞 Reportar bug" no menu do jogo (engrenagem).
  Vão junto: versão, fase/ato/ciclo, nível, classe, tempo de jogo, aparelho/navegador, tamanho da tela e os
  últimos erros de JavaScript.
