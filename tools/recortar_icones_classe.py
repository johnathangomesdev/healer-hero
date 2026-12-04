"""Recorta ícones de classe de uma folha com fundo "sujo" (névoa branca, manchas coloridas e preto).

Uso: python tools/recortar_icones_classe.py <folha.png> <pasta_saida> [tamanho]

Cada ícone tem uma caixa aproximada (CAIXAS, em proporção da folha). Dentro da caixa, o GrabCut (OpenCV) separa
o objeto do fundo a partir de um retângulo; a máscara é suavizada e o resultado vira PNG quadrado transparente.
Os raios de brilho finos que o GrabCut deixa de fora não fazem falta (o ícone fica mais limpo em tamanho pequeno).
"""
import sys
import os
import numpy as np
import cv2
from PIL import Image

# nome do arquivo -> caixa (x0, y0, x1, y1) em fração da largura/altura da folha
CAIXAS = {
    'merc-archer': (0.015, 0.005, 0.325, 0.485),
    'merc-paladin': (0.330, 0.005, 0.670, 0.495),
    'merc-vanguard': (0.675, 0.020, 0.990, 0.475),
    'merc-barbarian': (0.140, 0.450, 0.500, 0.990),
    'merc-mage': (0.540, 0.440, 0.860, 0.945),
}


# áreas que são com certeza fundo (fração da caixa recortada), para manchas que o GrabCut confunde com o ícone
FUNDO_CERTO = {
    'merc-mage': [(0.42, 0.74, 1.0, 1.0)],
    'merc-barbarian': [(0.0, 0.93, 1.0, 1.0)],
}


def recortar(img, caixa, tam, fundo=()):
    H, W = img.shape[:2]
    x0, y0, x1, y1 = int(caixa[0] * W), int(caixa[1] * H), int(caixa[2] * W), int(caixa[3] * H)
    crop = img[y0:y1, x0:x1].copy()
    h, w = crop.shape[:2]
    mask = np.zeros((h, w), np.uint8)
    m = int(min(w, h) * 0.03)
    rect = (m, m, w - 2 * m, h - 2 * m)
    bgd, fgd = np.zeros((1, 65), np.float64), np.zeros((1, 65), np.float64)
    cv2.grabCut(crop, mask, rect, bgd, fgd, 8, cv2.GC_INIT_WITH_RECT)
    if fundo:
        for fx0, fy0, fx1, fy1 in fundo:
            mask[int(fy0 * h):int(fy1 * h), int(fx0 * w):int(fx1 * w)] = cv2.GC_BGD
        cv2.grabCut(crop, mask, None, bgd, fgd, 5, cv2.GC_INIT_WITH_MASK)
    fg = np.where((mask == cv2.GC_FGD) | (mask == cv2.GC_PR_FGD), 255, 0).astype(np.uint8)
    # só o maior pedaço (tira manchas soltas do fundo) + buracos preenchidos
    n, lab, stats, _ = cv2.connectedComponentsWithStats(fg)
    if n > 1:
        big = 1 + int(np.argmax(stats[1:, cv2.CC_STAT_AREA]))
        fg = np.where(lab == big, 255, 0).astype(np.uint8)
    cnts, _ = cv2.findContours(fg, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
    fg = np.zeros_like(fg)
    cv2.drawContours(fg, cnts, -1, 255, -1)
    fg = cv2.morphologyEx(fg, cv2.MORPH_OPEN, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 5)))
    alpha = cv2.GaussianBlur(fg, (0, 0), 1.2)
    rgba = np.dstack([cv2.cvtColor(crop, cv2.COLOR_BGR2RGB), alpha])
    ys, xs = np.where(alpha > 20)
    bx0, bx1, by0, by1 = xs.min(), xs.max(), ys.min(), ys.max()
    side = max(bx1 - bx0, by1 - by0) + 10
    cx, cy = (bx0 + bx1) // 2, (by0 + by1) // 2
    out = Image.new('RGBA', (side, side), (0, 0, 0, 0))
    piece = Image.fromarray(rgba, 'RGBA').crop((bx0, by0, bx1 + 1, by1 + 1))
    out.paste(piece, (side // 2 - (cx - bx0), side // 2 - (cy - by0)))
    return out.resize((tam, tam), Image.LANCZOS)


def main():
    src, dst = sys.argv[1], sys.argv[2]
    tam = int(sys.argv[3]) if len(sys.argv) > 3 else 160
    img = cv2.imread(src, cv2.IMREAD_COLOR)
    os.makedirs(dst, exist_ok=True)
    for nome, caixa in CAIXAS.items():
        p = os.path.join(dst, nome + '.png')
        recortar(img, caixa, tam, FUNDO_CERTO.get(nome, ())).save(p, optimize=True)
        print(p)


if __name__ == '__main__':
    main()
