# 🌱 Commit Bonsai

**好きな言葉から、その言葉だけの盆栽を育てる。**

同じ言葉からは、いつも同じ木が生まれます。
違う言葉からは、まったく違う木が生まれます。

## ブラウザで遊ぶ

**https://sooo42.github.io/commit-bonsai/**

インストール不要。言葉を入れるだけで盆栽が育ちます。
生成ロジックはCLI版と同一なので、同じ言葉・同じ季節ではまったく同じ木になります。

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

🌱 hello-world · spring · 668 branches · 421 leaves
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

4枚とも種は同じ `hello-world`。季節で葉の色と量が変わります。

## 仕組み

1. 言葉（＋季節）を SHA-256 でハッシュ化し、疑似乱数の種にする
2. 枝分かれの角度・曲がり方・長さ・葉の位置を、すべてその乱数で決める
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
