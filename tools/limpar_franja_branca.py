"""Limpa restos de fundo branco em volta de uma peça de sprite com contorno escuro.

Uso: python tools/limpar_franja_branca.py <entrada.png> <saida.png>
- Remove pixels brancos/cinza-claros LIGADOS AO LADO DE FORA (os brilhos brancos dentro do contorno ficam).
- Depois come, de fora para dentro, a meia-sombra cinza do serrilhado (até o contorno escuro).
- Remove pedaços soltos (sobras de outras peças) e mantém só o maior.
"""
import sys
import numpy as np
from PIL import Image
from scipy import ndimage as ndi

im = np.asarray(Image.open(sys.argv[1]).convert('RGBA')).astype(np.float64)
rgb, a = im[..., :3], im[..., 3]
mn, mx = rgb.min(axis=2), rgb.max(axis=2)
grayish = (mx - mn) < 55
opaque = a > 20

for thr, rounds in ((150, 1), (95, 3)):
    for _ in range(rounds):
        light = opaque & grayish & (mn > thr)
        outside = ~opaque
        lab, _ = ndi.label(light | outside)
        ext = np.unique(lab[outside]); ext = ext[ext > 0]
        kill = light & np.isin(lab, ext)
        if thr < 150:  # meia-sombra: só a camada encostada no lado de fora
            kill &= ndi.binary_dilation(outside)
        a[kill] = 0
        opaque = a > 20

# só a maior peça
lab, n = ndi.label(opaque)
if n > 1:
    sizes = ndi.sum(opaque, lab, range(1, n + 1))
    keep = 1 + int(np.argmax(sizes))
    a[(lab != keep) & opaque] = 0

out = np.dstack([rgb, a]).astype(np.uint8)
Image.fromarray(out, 'RGBA').save(sys.argv[2], optimize=True)
print('ok', sys.argv[2])
