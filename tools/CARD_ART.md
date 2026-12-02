# カードの絵の作り方(Nano Banana)

カード選択画面の名前の上に出る絵を作る手順です。絵がないカードは、種類の色の丸に名前の1文字目を書いた仮のマークになるので、**1枚ずつ差し替えていけます**。

## 全体の流れ

1. Gemini(Nano Banana)で、**白い背景**の絵を1枚ずつ作る
2. 気に入った絵を、カードのidの名前で保存する(例: `ground.png`)
3. 背景を抜く道具にかける → `assets/cards/ground.png` ができる
4. ゲームを再読み込みすると、カードに絵が出る

```bash
python3 tools/card_cutout.py ~/Downloads/ground.png
```

まとめて変換する場合は、ファイル名をidにしておいてから次のようにします。

```bash
python3 tools/card_cutout.py ~/Downloads/cards/*.png
```

- JPEG で出力されても、そのまま渡してかまいません(道具が透明なPNGにします)。
- 道具には Pillow が必要です(`pip3 install pillow`)。
- 背景の白が残るときは `--tol 60`、絵の明るい部分まで消えるときは `--tol 25` のように調整します。
- 右下の角に小さく入る Gemini のマークは自動で消します。絵の本体が右下の角にかからないように作ってください。

## 絵柄をそろえるコツ

- **お手本の画像を毎回添付する**:`assets/turret_flak.png` と `assets/enemy_spitter.png` を添えて「この絵柄に合わせて」と頼みます。
- 1枚目に気に入った絵ができたら、**それもお手本に加えます**。カード同士の絵柄がそろいやすくなります。
- 進化カードは、元の武装の絵を添付して「これがパワーアップした姿」と頼むと、つながりが分かりやすくなります。
- 斜めから見た立体的な絵になったら、「flat 2D side view, no perspective」を強めに言い直すか、お手本の `turret_flak.png` のように **真横か真正面** から描くよう頼みます。
- 文字は入れません(Nano Banana は文字が崩れやすく、カードには名前が別に出るため)。

## 共通の指示文

下の `【絵の内容】` を、次の表の英文に置き換えて使います。英語のほうが指示が通りやすいです。

```text
Game item icon for a toy-themed tower defense shooter.
Subject: 【絵の内容】
Style: match the attached reference images exactly — chunky cartoon toy look,
thick dark navy outline around the whole silhouette, flat colors with simple glossy highlights,
small rivets, rounded friendly shapes.
Flat 2D drawing seen straight from the side or the front, like a sticker or a game icon:
no perspective, no 3/4 angle, no isometric view, no depth, minimal shading.
One single object centered in the frame, filling about 75% of it, with empty space around it.
Plain solid pure white background (#FFFFFF). No ground shadow, no gradient, no frame,
no text, no letters, no numbers. Square 1:1 image.
```

進化カードには、最後に次の1行を足します。

```text
This is the evolved, more powerful version: add gold trim and small gold sparkles.
```

## 4枚まとめて作る(使用回数の節約)

Gemini の画像生成には使用回数の上限があるので、**1回で4枚を 2×2 のマス目に描いてもらう** と節約できます。道具がマス目を切り分けて、1枚ずつのPNGにします。

### 指示文

`【1】`〜`【4】` に、下の表の英文(Subject)を入れます。

```text
Create a sheet of 4 game item icons for a toy-themed tower defense shooter,
arranged in a 2x2 grid (2 columns, 2 rows).
Each icon sits alone in the center of its own quarter of the image, with wide empty white space around it.
Icons must not touch or overlap each other or the edges of the image.
No grid lines, no borders, no dividing lines, no labels.

Top-left: 【1】
Top-right: 【2】
Bottom-left: 【3】
Bottom-right: 【4】

Style (same for all 4 icons): match the attached reference images exactly — chunky cartoon toy look,
thick dark navy outline around the whole silhouette, flat colors with simple glossy highlights,
small rivets, rounded friendly shapes.
Flat 2D drawing seen straight from the side or the front, like a sticker or a game icon:
no perspective, no 3/4 angle, no isometric view, no depth, minimal shading.
Each icon fills about 70% of its quarter.
Plain solid pure white background (#FFFFFF). No ground shadow, no gradient, no frame,
no text, no letters, no numbers. Square 1:1 image.
```

- 空けるマスは `Bottom-right: leave this quarter completely empty.` のように書きます。右下には Gemini のマークが入るので、空けるなら右下がおすすめです。
- 進化カードのときは、最後に `These are evolved, more powerful versions: add gold trim and small gold sparkles.` を足し、元になる武装のカード画像(`assets/cards/` の4枚)をお手本に添付します。

### ファイル名と変換

**左上 → 右上 → 左下 → 右下 の順に id を `+` でつないだ名前** で保存します。空けたマスは `_` にするか、最後なら省略します。

```bash
python3 tools/card_cutout.py geminicards/pierce+caliber+boom+bounce.jpeg
```

```bash
python3 tools/card_cutout.py geminicards/armor+heal+bombup.jpeg
```

- マスの数は id の数から決めます(4つまで 2×2、9つまで 3×3)。違う並びのときは `--grid 3x2`(列x行)で指定します。
- 絵がマスの線を少しはみ出していても、つながった絵の中心があるマスに振り分けるので切れません。
- 絵が見つからないマスや、id のないマスに絵があったときは知らせます。

### 残りの組み分け(案)

| 回 | 左上 | 右上 | 左下 | 右下 |
|---|---|---|---|---|
| 1 | `pierce` | `caliber` | `boom` | `bounce` |
| 2 | `armor` | `heal` | `bombup` | (空ける) |
| 3 | `cluster` | `aaBattery` | `heavy` | `leapMine` |
| 4 | `storm` | `counter` | `gravity` | `bounty` |

## カードごとの絵の内容

### 武装(オレンジのタグ)

| id(ファイル名) | カード | 絵の内容(Subject) |
|---|---|---|
| `ground` | 地上砲台 | a small blue toy cannon turret seen from the side, barrel pointing right, a round shell just leaving the muzzle (close to the barrel) |
| `flak` | 対空砲台 | a blue twin-barrel anti-air turret aiming up, with a small orange burst explosion above it |
| `mine` | 地雷 | a round flat toy landmine with a red blinking button on top, half buried in a patch of floor |
| `missile` | 誘導ミサイル | a red and white toy homing missile flying in a curve, with a dotted trail behind it |
| `thunder` | 雷撃 | a yellow zigzag lightning bolt striking down from a small gray cloud |
| `nova` | 衝撃波 | light blue concentric shockwave rings expanding outward from a glowing center |
| `slow` | 減速フィールド | a translucent purple bubble dome with a small hourglass floating inside |
| `marker` | 標的レーザー | a red crosshair target reticle with a thin red laser beam hitting its center |

### 強化(青のタグ)

| id(ファイル名) | カード | 絵の内容(Subject) |
|---|---|---|
| `power` | 火力強化 | a glowing red power crystal with an upward arrow |
| `rate` | 過給機 | a metal turbocharger with a spinning turbine fan and speed lines |
| `spread` | 拡散砲身 | a short cannon barrel shooting three bullets that fan out |
| `pierce` | 貫通弾芯 | a sharp drill-tipped bullet piercing straight through a wooden plank |
| `caliber` | 大口径弾 | one huge fat brass cannon shell standing next to a tiny normal bullet |
| `boom` | 爆裂弾頭 | a bullet whose tip is bursting into a cartoon explosion |
| `bounce` | 跳弾 | a bullet ricocheting off a wall, with a zigzag motion trail |
| `armor` | 装甲板 | a thick riveted steel armor plate shaped like a shield |

### 補充(緑のタグ)

| id(ファイル名) | カード | 絵の内容(Subject) |
|---|---|---|
| `heal` | 緊急修理 | a red heart with a silver wrench crossed behind it |
| `bombup` | ボム補充 | a round black cartoon bomb with a lit fuse and a small green plus sign |

`bombup` は今はカードの候補に出ないので、後回しでかまいません。

### 進化(金のタグ)

| id(ファイル名) | カード | 元の武装 | 絵の内容(Subject) |
|---|---|---|---|
| `cluster` | クラスターミサイル | 誘導ミサイル | a toy missile splitting open and scattering several small bomblets |
| `aaBattery` | 高射砲陣地 | 対空砲台 | a heavy triple-barrel anti-air battery aiming up, with several bursts above it |
| `heavy` | 重砲台 | 地上砲台 | a massive heavy cannon turret with a thick barrel and a big explosion at the muzzle |
| `leapMine` | 跳躍地雷 | 地雷 | a landmine bouncing up on a coiled spring, about to explode in mid-air |
| `storm` | 雷嵐 | 雷撃 | a dark storm cloud shooting three lightning bolts in different directions |
| `counter` | 反撃衝撃波 | 衝撃波 | a round shield with spiky shockwave rings bursting outward from it |
| `gravity` | 重力場 | 減速フィールド | a swirling dark purple gravity vortex pressing down, with small debris spiraling in |
| `bounty` | 賞金稼ぎ | 標的レーザー | a shiny gold coin with a red crosshair engraved on it, next to a small money bag |

`aaBattery` と `leapMine` は、大文字・小文字もこのとおりのファイル名にしてください(`aabattery.png` では読み込まれません)。

## 大きさの設定

カードに描く絵の大きさは `config.js` の `CARD_ART.size`(初期値 88px)で変えられます。道具は絵を 256×256 にそろえて保存します。
