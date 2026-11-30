"""Tira o fundo BRANCO de uma arte de título (letras com contorno escuro + brilho/faíscas) e recorta.

Uso: python tools/titulo_fundo_branco.py <entrada.png> <saida.png> [largura]
- Letras (pixels bem coloridos ou escuros) ficam opacas.
- O resto vira "un-screen" sobre branco: o brilho/faíscas ficam semitransparentes (bonitos em fundo escuro)
  e o branco puro some.
"""
import sys
import numpy as np
from PIL import Image
from scipy import ndimage as ndi

src, dst = sys.argv[1], sys.argv[2]
width = int(sys.argv[3]) if len(sys.argv) > 3 else 1200
rgb = np.asarray(Image.open(src).convert('RGB')).astype(np.float64)
mn = rgb.min(axis=2)
strength = (255 - mn) / 255.0                      # 0 = branco puro
solid = strength > 0.55                              # miolo das letras (cor forte) e contornos escuros
lab, n = ndi.label(solid)
sizes = ndi.sum(solid, lab, range(1, n + 1))
solid = np.isin(lab, [i + 1 for i, s in enumerate(sizes) if s > 60])   # sem pontinhos soltos
solid = ndi.binary_dilation(solid, iterations=2)
# un-screen: cor = (c - 255·(1-a)) / a
a = np.where(solid, 1.0, np.clip(strength * 1.15, 0, 1) ** 1.2)
out = np.where(solid[..., None], rgb, np.clip((rgb - 255 * (1 - a[..., None])) / np.maximum(a[..., None], 1e-3), 0, 255))
rgba = np.dstack([out, a * 255]).astype(np.uint8)
ys, xs = np.where(a > 0.04)
pad = 6
img = Image.fromarray(rgba, 'RGBA').crop((max(0, xs.min() - pad), max(0, ys.min() - pad), xs.max() + pad, ys.max() + pad))
h = round(img.height * width / img.width)
img = img.resize((width, h), Image.LANCZOS)
img.save(dst, optimize=True)
print(dst, img.size)
