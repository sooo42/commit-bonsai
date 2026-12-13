# 🌱 Commit Bonsai

**好きな言葉から、その言葉だけの盆栽を育てる。**

同じ言葉からは、いつも同じ木が生まれます。
違う言葉からは、まったく違う木が生まれます。

## ブラウザで遊ぶ

**https://sooo42.github.io/commit-bonsai/**

インストール不要。言葉を入れるだけで盆栽が育ちます。
生成ロジックはCLI版と同一なので、同じ言葉・同じ季節ではまったく同じ木になります。

URLに言葉と季節が入るので、自分の木をそのまま共有できます：
`https://sooo42.github.io/commit-bonsai/?seed=ramen&season=spring`

木はゆっくり揺れて、タップすると葉が舞います。育てた木は「樹形図鑑」と「森ギャラリー」に記録されていきます（ブラウザ内保存）。

```bash
python3 bonsai.py hello-world
```

```
                         *  * *  *   *
                      *   *  + . +  *   *
                        *  +  \ | /  +
                           \  \|/  /
                             \ | /
                               #
                               #
                            ===========
                             \_______/
                              \_____/

🌱 hello-world · spring · 吹き流し (windswept) · 柳葉 · 1344 branches · 861 leaves
```

## 使い方

必要なのは Python 3.10 以上だけ。ライブラリのインストールは不要です。

```bash
# 基本：言葉を入れて育てる
python3 bonsai.py hello-world

# 季節を変える（spring / summer / autumn / winter）
python3 bonsai.py sakura --season autumn

# SVG画像として保存する（SNSやREADMEに貼れる）
python3 bonsai.py my-name --svg my-tree.svg

# 育っていく様子をアニメーションで見る
python3 bonsai.py orbit --animate

# 色なし出力（パイプやログ向け）
python3 bonsai.py ramen --no-color
```

## サンプル

| 春 | 夏 | 秋 | 冬 |
|---|---|---|---|
| ![spring](examples/spring.svg) | ![summer](examples/summer.svg) | ![autumn](examples/autumn.svg) | ![winter](examples/winter.svg) |

4枚とも種は同じ `hello-world`。木の形は言葉で決まり、季節で変わるのは葉の色と量だけです。

## 樹形タイプ

言葉ごとに、10の樹形タイプのどれかが決まります。傾き・高さ・樹冠の広さ・葉の大きさと形・鉢の形まで変わるので、言葉が違えば一目で違う木になります。

| タイプ | 特徴 |
|---|---|
| 直幹 (upright) | まっすぐ伸びる王道の盆栽 |
| 吹き流し (windswept) | 風に流されたように大きく傾く |
| 丸樹冠 (round) | 低い幹に丸く広がる大きな葉 |
| 高木 (tall) | 細く高く、小さな葉 |
| 懸崖 (cascade) | 横へ張り出して垂れ下がる |
| 箒立ち (broom) | 小さく、枝が箒のように広がる |
| 松 (pine) | 横に張る枝と平たい葉の層 |
| 枝垂れ (weeping) | 枝が垂れ下がる柳のような姿 |
| 双幹 (twin) | 2本の幹が寄り添って育つ |
| 文人 (literati) | 細くうねる長い幹に、まばらな葉 |

葉の形も言葉ごとに決まります：楕円葉・丸葉・針葉・柳葉・星葉（紅葉のような形）・平葉の6種類。

## 仕組み

1. 言葉を SHA-256 でハッシュ化し、疑似乱数の種にする
2. 樹形タイプ、枝分かれの角度・曲がり方・長さ、鉢の形をその乱数で決める（季節は葉だけに影響します）
3. 乱数は決定的なので、**同じ言葉はいつ・どこで実行しても同じ木**になる

つまり、あなたの名前で育てた木は、世界中の誰が実行しても同じ形です。
「自分の木」をURLや言葉ひとつで共有できます。

## 遊び方のアイデア

- 自分の名前、推しの名前、好きな曲名で育てて見比べる
- `--svg` で保存して、GitHubプロフィールのREADMEに貼る
- 毎日その日の日付（`2026-12-13`）で育てて、1年分の森を作る
- 言葉を少しだけ変えて、木がどれくらい変わるか観察する

## テスト

```bash
python3 -m unittest -v
```

## ライセンス

MIT
