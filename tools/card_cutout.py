"""カードの絵を、ゲームで使える形(256×256・背景透明のPNG)に整える道具。

Nano Banana などで「単色の背景」で作った絵から背景を抜き、
絵のまわりの余白をそろえて assets/cards/<id>.png に保存します。

使い方(Pillow が必要: pip install pillow)
  python3 tools/card_cutout.py 元の絵.png --id ground
  python3 tools/card_cutout.py geminicards/*.jpeg          # ファイル名(拡張子なし)をidとして使う

何枚かをマス目に並べた絵(シート)も切り分けられます。
  ファイル名を、左上から右へ順に id を + でつないだ名前にします。空けたマスは _ にします。
  例: pierce+caliber+boom+bounce.jpeg   → 2×2 の4枚
      armor+heal+bombup.jpeg            → 2×2 の3枚(右下は空き)
  マスの数は id の数から決めます(4つまで 2×2、9つまで 3×3)。--grid 3x2 のように指定もできます。

しくみ
  画像のふちから、背景の色に近い部分を塗りつぶすように広げて透明にします。
  絵に太い輪郭線があれば、輪郭の内側の白などは消えません。
"""
import argparse
import math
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


def remove_background(src, tol, soft):
    """背景を透明にした絵(元の大きさを WORK まで縮めたもの)と、背景の色を返す"""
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
    return im, bg


def square_icon(im):
    """絵のまわりの余白をそろえて、SIZE×SIZE の正方形にする"""
    box = im.getbbox()
    if not box:
        raise ValueError("全部が背景として消えました。--tol を小さくしてください")
    im = im.crop(box)
    side = round(max(im.size) / (1 - MARGIN * 2))
    canvas = Image.new("RGBA", (side, side), (0, 0, 0, 0))
    canvas.paste(im, ((side - im.width) // 2, (side - im.height) // 2))
    return canvas.resize((SIZE, SIZE), Image.LANCZOS)


def split_sheet(im, cols, rows, min_area=40, main_ratio=0.05):
    """マス目に並んだ絵を、マスごとの絵に分ける。
    大きな かたまり は中心があるマスへ、火花などの小さな かたまり は一番近い大きな かたまり と同じマスへ振り分ける
    (マスの線をはみ出した絵も、隣の絵から飛んだ火花も、正しいマスに入る)"""
    w, h = im.size
    alpha = im.getchannel("A").tobytes()
    seen = bytearray(w * h)
    blobs = []   # (画素の一覧, 中心x, 中心y, 外枠)
    for start in range(w * h):
        if alpha[start] == 0 or seen[start]:
            continue
        blob, q = [], deque([start])
        seen[start] = 1
        while q:
            i = q.popleft()
            blob.append(i)
            x, y = i % w, i // w
            for j in ((i - 1) if x > 0 else -1, (i + 1) if x < w - 1 else -1, (i - w) if y > 0 else -1, (i + w) if y < h - 1 else -1):
                if j >= 0 and alpha[j] and not seen[j]:
                    seen[j] = 1
                    q.append(j)
        if len(blob) < min_area:   # ごく小さなゴミは捨てる
            continue
        xs = [i % w for i in blob]; ys = [i // w for i in blob]
        blobs.append((blob, sum(xs) / len(xs), sum(ys) / len(ys), (min(xs), min(ys), max(xs), max(ys))))
    if not blobs:
        return [None] * (cols * rows)
    biggest = max(len(b[0]) for b in blobs)
    mains = [b for b in blobs if len(b[0]) >= biggest * main_ratio]

    def cell_of(cx, cy):
        return min(rows - 1, int(cy * rows / h)) * cols + min(cols - 1, int(cx * cols / w))

    def gap(cx, cy, box):   # 点から外枠までの距離
        dx = max(box[0] - cx, 0, cx - box[2]); dy = max(box[1] - cy, 0, cy - box[3])
        return (dx * dx + dy * dy) ** 0.5

    cells = [bytearray(w * h) for _ in range(cols * rows)]
    for blob, cx, cy, box in blobs:
        if len(blob) >= biggest * main_ratio:
            cell = cell_of(cx, cy)
        else:
            near = min(mains, key=lambda m: gap(cx, cy, m[3]))
            cell = cell_of(near[1], near[2])
        mask = cells[cell]
        for i in blob:
            mask[i] = 255
    out = []
    for mask in cells:
        part = Image.new("RGBA", (w, h), (0, 0, 0, 0))
        part.paste(im, (0, 0), Image.frombytes("L", (w, h), bytes(mask)))
        out.append(part if part.getbbox() else None)
    return out


def main():
    ap = argparse.ArgumentParser(description="カードの絵の背景を抜いて 256×256 のPNGにする")
    ap.add_argument("files", nargs="+", help="元の絵")
    ap.add_argument("--id", help="カードのid(1枚だけ渡すとき。省略するとファイル名)")
    ap.add_argument("--grid", help="マス目の数を 列x行 で指定(例: 3x2)。省略すると id の数から決める")
    ap.add_argument("--tol", type=float, default=40, help="背景とみなす色の近さ(大きいほどよく消える。初期値40)")
    ap.add_argument("--soft", type=float, default=50, help="ふちを半透明にする幅(初期値50)")
    ap.add_argument("--out-dir", default=OUT_DIR, help="保存先(初期値 assets/cards)")
    args = ap.parse_args()
    if args.id and len(args.files) > 1:
        sys.exit("--id は1枚だけ渡すときに使います")
    os.makedirs(args.out_dir, exist_ok=True)

    def save(icon, cid, f):
        dst = os.path.normpath(os.path.join(args.out_dir, cid + ".png"))
        square_icon(icon).save(dst)
        print(f"{f} → {dst}")

    for f in args.files:
        name = args.id or os.path.splitext(os.path.basename(f))[0]
        ids = name.split("+")
        im, bg = remove_background(f, args.tol, args.soft)
        if len(ids) == 1:
            save(im, ids[0], f)
            continue
        if args.grid:
            cols, rows = (int(v) for v in args.grid.lower().split("x"))
        else:
            cols = math.ceil(math.sqrt(len(ids)))
            rows = math.ceil(len(ids) / cols)
        if len(ids) > cols * rows:
            sys.exit(f"{f}: id が {len(ids)} 個ありますが、マスは {cols}×{rows} しかありません")
        parts = split_sheet(im, cols, rows)
        for n, cid in enumerate(ids):
            if cid in ("", "_"):
                continue
            if parts[n] is None:
                print(f"{f}: {n + 1}番目のマス({cid})に絵が見つかりませんでした", file=sys.stderr)
                continue
            save(parts[n], cid, f"{f} の {n + 1}番目")
        for n in range(len(ids), cols * rows):   # id のない残りのマスに絵があれば知らせる
            if parts[n] is not None:
                print(f"{f}: {n + 1}番目のマスにも絵がありますが、id がないので保存しませんでした", file=sys.stderr)


if __name__ == "__main__":
    main()
