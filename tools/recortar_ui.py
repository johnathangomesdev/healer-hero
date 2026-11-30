"""Recorta as peças da folha de interface (moldura dourada + placa de madeira, fundo preto) em PNGs transparentes.

Uso: python tools/recortar_ui.py <folha.png> <pasta_saida>
Gera: ui-panel.png (moldura quadrada com fundo marrom), ui-plaque.png (placa horizontal de madeira),
      ui-corner.png (canto solto, superior esquerdo) e um preview das peças encontradas.
"""
import sys, os
import numpy as np
from PIL import Image
from scipy import ndimage as ndi

src, out = sys.argv[1], sys.argv[2]
os.makedirs(out, exist_ok=True)
im = Image.open(src).convert('RGB')
rgb = np.asarray(im).astype(np.float64)
mx = rgb.max(axis=2)
# fundo = preto ligado à borda da folha
dark = mx < 26
lab, _ = ndi.label(dark)
border = set(np.unique(np.concatenate([lab[0], lab[-1], lab[:, 0], lab[:, -1]]))) - {0}
bg = np.isin(lab, list(border))
alpha = np.where(bg, np.clip((mx - 8) / 18.0, 0, 1), 1.0)
rgba = np.dstack([rgb, alpha * 255]).astype(np.uint8)
full = Image.fromarray(rgba, 'RGBA')

# peças = componentes não-fundo (preenchidas), da maior para a menor
obj = ndi.binary_fill_holes(~bg)
olab, n = ndi.label(obj)
boxes = ndi.find_objects(olab)
pieces = sorted([(int(((olab[b] == i + 1)).sum()), b, i + 1) for i, b in enumerate(boxes)], reverse=True)
for area, b, i in pieces[:12]:
    print('peça', i, 'área', area, 'x', b[1].start, b[1].stop, 'y', b[0].start, b[0].stop)


def save(b, idx, name, pad=2):
    y0, y1 = max(0, b[0].start - pad), min(rgba.shape[0], b[0].stop + pad)
    x0, x1 = max(0, b[1].start - pad), min(rgba.shape[1], b[1].stop + pad)
    a = rgba[y0:y1, x0:x1].copy()
    a[..., 3] = np.where(olab[y0:y1, x0:x1] == idx, a[..., 3], 0)  # só a peça (sem vizinhas)
    Image.fromarray(a, 'RGBA').save(os.path.join(out, name), optimize=True)
    print(name, a.shape[1], 'x', a.shape[0])


save(pieces[0][1], pieces[0][2], 'ui-panel.png')
save(pieces[1][1], pieces[1][2], 'ui-plaque.png')
# canto solto: o menor dos 4 maiores cantos no lado esquerdo-superior
corners = [p for p in pieces[2:] if p[1][1].start < 300 and p[1][0].start < 300]
if corners:
    save(corners[0][1], corners[0][2], 'ui-corner.png')
