"""Extrai ou substitui UMA imagem base64 de RIG_SRC/MON_SRC no index.html sem abrir as linhas gigantes.

  python tools/rig_img.py get <chave> <saida.png> [arquivo.html]
  python tools/rig_img.py put <chave> <entrada.png> [arquivo.html]
"""
import sys, re, base64, io

mode, key, path = sys.argv[1], sys.argv[2], sys.argv[3]
html = sys.argv[4] if len(sys.argv) > 4 else 'index.html'
src = open(html, encoding='utf-8').read()
pat = re.compile(r'(["\']?' + re.escape(key) + r'["\']?\s*:\s*["\'])data:image/(png|webp);base64,([A-Za-z0-9+/=]+)(["\'])')
ms = list(pat.finditer(src))
if len(ms) != 1:
    sys.exit(f'chave {key}: {len(ms)} ocorrências (esperado 1)')
m = ms[0]
if mode == 'get':
    open(path, 'wb').write(base64.b64decode(m.group(3)))
    print('salvo', path, m.group(2), len(m.group(3)), 'chars base64')
elif mode == 'put':
    data = base64.b64encode(open(path, 'rb').read()).decode()
    new = m.group(1) + 'data:image/png;base64,' + data + m.group(4)
    src = src[:m.start()] + new + src[m.end():]
    open(html, 'w', encoding='utf-8', newline='').write(src)
    print('trocado', key, len(m.group(3)), '->', len(data), 'chars base64')
