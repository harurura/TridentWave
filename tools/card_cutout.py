"""カードの絵を、ゲームで使える形(256×256・背景透明のPNG)に整える道具。

Nano Banana などで「単色の背景」で作った絵から背景を抜き、
絵のまわりの余白をそろえて assets/cards/<id>.png に保存します。

使い方(Pillow が必要: pip install pillow)
  python3 tools/card_cutout.py 元の絵.png --id ground
  python3 tools/card_cutout.py art_src/cards/*.png        # ファイル名(拡張子なし)をidとして使う

しくみ
  画像のふちから、背景の色に近い部分を塗りつぶすように広げて透明にします。
  絵に太い輪郭線があれば、輪郭の内側の白などは消えません。
"""
import argparse
import os
import sys
from collections import deque

from PIL import Image

OUT_DIR = os.path.join(os.path.dirname(__file__), "..", "assets", "cards")
SIZE = 256        # 出来上がりの大きさ(px)
MARGIN = 0.06     # 絵のまわりの余白(大きさに対する割合)
WORK = 1024       # 背景を抜く前に、この大きさまで縮める(px)


def border_color(px, w, h):
    """画像のふちで一番多い色を背景の色とみなす"""
    count = {}
    for x in range(w):
        for y in (0, h - 1):
            c = tuple(v // 8 * 8 for v in px[x, y][:3]); count[c] = count.get(c, 0) + 1
    for y in range(h):
        for x in (0, w - 1):
            c = tuple(v // 8 * 8 for v in px[x, y][:3]); count[c] = count.get(c, 0) + 1
    c = max(count, key=count.get)
    return tuple(v + 4 for v in c)


def drop_corner_marks(im, corner=0.15):
    """右下の角だけに収まっている小さなかたまり(Gemini の透かしマークなど)を消す"""
    w, h = im.size
    px = im.load()
    x0, y0 = w * (1 - corner), h * (1 - corner)
    seen = bytearray(w * h)
    for sy in range(int(y0), h):
        for sx in range(int(x0), w):
            if seen[sy * w + sx] or px[sx, sy][3] == 0:
                continue
            blob, q, inside = [], deque([(sx, sy)]), True
            seen[sy * w + sx] = 1
            while q:
                x, y = q.popleft()
                blob.append((x, y))
                if x < x0 or y < y0:
                    inside = False
                for nx, ny in ((x - 1, y), (x + 1, y), (x, y - 1), (x, y + 1)):
                    if 0 <= nx < w and 0 <= ny < h and not seen[ny * w + nx] and px[nx, ny][3] > 0:
                        seen[ny * w + nx] = 1
                        q.append((nx, ny))
            if inside:
                for x, y in blob:
                    px[x, y] = (0, 0, 0, 0)


def cutout(src, tol, soft):
    im = Image.open(src).convert("RGBA")
    if max(im.size) > WORK:   # 大きい絵は先に縮めて速くする(仕上がりは256pxなので十分)
        k = WORK / max(im.size)
        im = im.resize((round(im.width * k), round(im.height * k)), Image.LANCZOS)
    w, h = im.size
    px = im.load()
    bg = border_color(px, w, h)
    hard, edge = tol * tol, (tol + soft) ** 2

    def dist2(c):
        return (c[0] - bg[0]) ** 2 + (c[1] - bg[1]) ** 2 + (c[2] - bg[2]) ** 2

    seen = bytearray(w * h)
    q = deque()
    for x in range(w):
        q.append((x, 0)); q.append((x, h - 1))
    for y in range(h):
        q.append((0, y)); q.append((w - 1, y))
    while q:
        x, y = q.popleft()
        i = y * w + x
        if seen[i]:
            continue
        seen[i] = 1
        c = px[x, y]
        d = dist2(c)
        if d < hard:   # 背景: 透明にして、さらに広げる
            px[x, y] = (0, 0, 0, 0)
            if x > 0: q.append((x - 1, y))
            if x < w - 1: q.append((x + 1, y))
            if y > 0: q.append((x, y - 1))
            if y < h - 1: q.append((x, y + 1))
        elif d < edge:   # 絵のふち: 半透明にして、背景の色をにじませない
            a = max(0.01, (d ** 0.5 - tol) / soft)
            rgb = [max(0, min(255, round((c[k] - bg[k] * (1 - a)) / a))) for k in range(3)]
            px[x, y] = (*rgb, round(c[3] * a))

    drop_corner_marks(im)
    box = im.getbbox()
    if not box:
        raise ValueError("全部が背景として消えました。--tol を小さくしてください")
    im = im.crop(box)
    side = round(max(im.size) / (1 - MARGIN * 2))
    canvas = Image.new("RGBA", (side, side), (0, 0, 0, 0))
    canvas.paste(im, ((side - im.width) // 2, (side - im.height) // 2))
    return canvas.resize((SIZE, SIZE), Image.LANCZOS), bg


def main():
    ap = argparse.ArgumentParser(description="カードの絵の背景を抜いて 256×256 のPNGにする")
    ap.add_argument("files", nargs="+", help="元の絵")
    ap.add_argument("--id", help="カードのid(1枚だけ渡すとき。省略するとファイル名)")
    ap.add_argument("--tol", type=float, default=40, help="背景とみなす色の近さ(大きいほどよく消える。初期値40)")
    ap.add_argument("--soft", type=float, default=50, help="ふちを半透明にする幅(初期値50)")
    ap.add_argument("--out-dir", default=OUT_DIR, help="保存先(初期値 assets/cards)")
    args = ap.parse_args()
    if args.id and len(args.files) > 1:
        sys.exit("--id は1枚だけ渡すときに使います")
    os.makedirs(args.out_dir, exist_ok=True)
    for f in args.files:
        cid = args.id or os.path.splitext(os.path.basename(f))[0]
        out, bg = cutout(f, args.tol, args.soft)
        dst = os.path.normpath(os.path.join(args.out_dir, cid + ".png"))
        out.save(dst)
        print(f"{f} → {dst}(背景の色 {bg})")


if __name__ == "__main__":
    main()
