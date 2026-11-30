"""Tira o fundo preto de ícones gerados (troféu/pódio) e salva PNG transparente quadrado.

Uso: python tools/icone_fundo_preto.py <entrada.png> <saida.png> <modo> [tamanho]
  modo "moldura": ícone com moldura arredondada (estilo icons/menu-*.png) — o preto FORA da moldura vira transparente.
  modo "solto":   objeto solto no preto com contorno preto e brilho — o objeto (com o contorno) fica opaco e o
                  brilho/raios viram semitransparentes (o preto "some" proporcionalmente ao brilho).
"""
import sys
import numpy as np
from PIL import Image
from scipy import ndimage as ndi


def disk(r):
    y, x = np.ogrid[-r:r + 1, -r:r + 1]
    return x * x + y * y <= r * r


def unmultiply(rgb, alpha):
    a = np.clip(alpha, 1e-3, 1.0)[..., None]
    return np.clip(rgb / a, 0, 255)


def fundo_moldura(rgb):
    mx = rgb.max(axis=2)
    dark = mx < 40
    lab, _ = ndi.label(dark)
    border = set(np.unique(np.concatenate([lab[0], lab[-1], lab[:, 0], lab[:, -1]]))) - {0}
    bg = np.isin(lab, list(border))
    # borda suave: no fundo, a opacidade acompanha o brilho (brilho da moldura vira halo)
    alpha = np.where(bg, np.clip(mx / 40.0, 0, 1) ** 2, 1.0)
    return alpha


def fundo_solto(rgb, contorno):
    mx = rgb.max(axis=2)
    # abertura morfológica: tira raios e faíscas finos, sobra só o corpo do objeto (pódio, estrela)
    bright = ndi.binary_opening(mx > 140, structure=disk(10))
    lab, n = ndi.label(bright)
    sizes = ndi.sum(bright, lab, range(1, n + 1))
    keep = np.isin(lab, [i + 1 for i, s in enumerate(sizes) if s > 2500])  # só objetos grandes (sem faíscas)
    # fecha as frestas pretas entre as partes (contornos internos, números) e preenche os buracos
    keep = np.pad(keep, 40)
    solid = ndi.binary_fill_holes(ndi.binary_closing(keep, structure=disk(25)))[40:-40, 40:-40]
    ring = ndi.binary_dilation(solid, structure=disk(contorno)) & ~solid
    glow = mx / 255.0
    # no anel do contorno: preto (contorno) fica opaco; brilho segue a regra do brilho
    alpha = np.where(solid, 1.0, np.where(ring, np.maximum(glow, (mx < 70).astype(float)), glow ** 1.3))
    return alpha


def main():
    src, dst, modo = sys.argv[1], sys.argv[2], sys.argv[3]
    size = int(sys.argv[4]) if len(sys.argv) > 4 else 256
    im = Image.open(src).convert('RGB')
    rgb = np.asarray(im).astype(np.float64)
    alpha = fundo_moldura(rgb) if modo == 'moldura' else fundo_solto(rgb, contorno=int(sys.argv[5]) if len(sys.argv) > 5 else 16)
    out = unmultiply(rgb, alpha) if modo == 'solto' else rgb
    rgba = np.dstack([out, alpha * 255]).astype(np.uint8)
    img = Image.fromarray(rgba, 'RGBA')
    # recorta no conteúdo visível e deixa quadrado
    ys, xs = np.where(alpha > 0.06)
    x0, x1, y0, y1 = xs.min(), xs.max(), ys.min(), ys.max()
    side = max(x1 - x0, y1 - y0) + 8
    cx, cy = (x0 + x1) // 2, (y0 + y1) // 2
    box = (cx - side // 2, cy - side // 2, cx - side // 2 + side, cy - side // 2 + side)
    img = img.crop(box).resize((size, size), Image.LANCZOS)
    img.save(dst, optimize=True)
    print(dst, img.size)


if __name__ == '__main__':
    main()
