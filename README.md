# tiny-mnist-exe：1KBで手書き数字を読むソフト

数字を1つ描くと、その場で読み取って答えを出します。重みも、計算も、画面の表示も、1つの小さなファイルに入っています。

**すぐ試す（スマートフォンもOK）：https://ynishi2014.github.io/tiny-mnist-exe/tiny.html**

![0〜9を描いたところ](digits.png)

紹介動画：https://www.youtube.com/shorts/_dDmVreJKEs （動画に映っているのは、重みの54バイトだけが違う版で、正解率は95.42%です）

| ファイル | 動くところ | サイズ | 正解率（MNISTのテスト画像1万枚） |
|---|---|---|---|
| `tiny.exe` | Windows | **995バイト** | 94.62% |
| `tiny1k.exe` | Windows | **1024バイト** | 96.06% |
| `tiny-linux` | Linuxの端末 | **967バイト** | 96.06% |
| `tiny.pl` | Macの「ターミナル」、Linuxの端末 | 1398バイト | 96.06% |
| `tiny.html` | ブラウザ（スマートフォンも） | 1368バイト | 96.06% |

`tiny.exe` は重みが54バイト、ほかは83バイトです。`tiny.pl` と `tiny.html` のサイズには、Perlやブラウザは含みません。

## 使い方
[Releases](../../releases) からダウンロードします。

- **Windows:** `tiny.exe` を起動し、左側の黒い部分に**左ボタン**で大きく描きます。**右クリック**で消去、**Esc**で終了です。
- **Linux:** 端末で `chmod +x tiny-linux && ./tiny-linux`。左ボタンで描き、右クリックで消し、何かキーを押すと終わります。
- **Mac:** ターミナルで `perl tiny.pl`。操作はLinux版と同じです。
- **スマートフォンなど:** [ブラウザ版](https://ynishi2014.github.io/tiny-mnist-exe/tiny.html)を開き、指やマウスで描きます。`tiny.html` をダウンロードすれば、オフラインでも動きます。

確認した環境は、Windows 11、WSL2のUbuntu（tmux）、Chromium（スマートフォンはその画面サイズとタッチ操作の再現）です。**Macの実機と、スマートフォンの実機では確認していません。**

- Windows版には、BMI2命令のあるCPU（Intelは2013年以降、AMDは2015年以降の多くの製品）が必要です。
- Linux版は32ビットのプログラムです。64ビットのLinuxでも普通は動きますが、32ビット対応を切ってある環境では動きません。ARMのLinuxでは `tiny.pl` を使ってください。
- Macの実行ファイル（Mach-O）は作っていません。Appleシリコンでは署名のない実行ファイルが動かないうえ、手元にMacがなく、確かめられないためです。

## Windowsで警告が出たとき
署名のない新しいexeなので、「WindowsによってPCが保護されました」と表示されたり、対策ソフトやスマート アプリ コントロールに止められたりすることがあります。**心配な場合は、実行しないでください。保護機能を切ってまで動かす必要はありません。** ブラウザ版なら、exeを動かさずに試せます。

中身は次の方法で確かめられます。
- ソースは `tiny.s`、`classifier.s`、`weights54.s`（`weights83.s`）です。Linux（WSL）で `bash build.sh` を実行すると、配布しているものと同じバイト列ができます。
- 使っているWindowsの機能は、ウィンドウの作成、描画、マウスとキーの受け取りだけです（user32とgdi32の6つ）。ファイルや通信は使いません。

SHA-256（PowerShellなら `Get-FileHash tiny.exe`）：
```
d973c33d1cc14ca0c363c25c5c8900f834a6a9f1b2e5cff4a62f9635947ad230  tiny.exe
abf3cebf2436b0ae5a6a4e2e877ae34c7e73aa5af6ca0d4ae316192bebe341e9  tiny1k.exe
6665b46d20d998ac0cd2cf053a1e1097cbc26ae6ef39a3be9acb0b683c71fb97  tiny-linux
1b31ee1e83b8877524248c0d2a9b726f613a681f5c3ff3a4e061087244719037  tiny.pl
0ab897d44cb8096b1f9c9e57ed4ed99c11e06f78c7ceb279a5430d6558361b9c  tiny.html
```

## 成績
| | `tiny.exe` | ほかの4つ |
|---|---|---|
| MNISTのテスト画像 10,000枚 | 94.62% | 96.06% |
| MNISTの学習用画像 60,000枚 | 94.19% | 95.67% |
| テスト画像を上下左右に3ピクセルずらしたとき（平均） | 94.01% | 95.71% |
| テスト画像を、マウスで描いたような線に描き直したとき | 92.36% | 94.22% |

配布するファイルを書き換えずに動かして測っています（`python3 test.py`）。テスト画像1万枚では、「ほかの4つ」の答えはすべて一致しました。重みは学習用画像と、それを同じように描き直した画像で選びました。最後の行はプログラムで描き直した画像での成績で、人がマウスや指で描いた字では測っていません。

## しくみ
1. 数字の重心を計算して、位置のずれを打ち消します。
2. 明るさの変化の変化（二次差分）に元の画像を掛けて、線の端や曲がり角を目立たせます。
3. 低い周波数のcosを掛けて足し、54個（または83個）の数にまとめます。
4. 重みを掛けて足し、いちばん小さくなった数字を答えにします。54個の特徴×10個の数字で540個の重みが必要ですが、入っているのは54バイトだけです。1バイトの値を11〜20回かけ合わせ、64ビットからあふれて残った数を、0〜9の重みとして使います。

ファイルの先頭にあるヘッダーのうち、OSが読まない欄にも、関数名や定数を入れています。

## 元になったもの
計算の方法は、Miles Cranmer氏の[154バイトのNumPy版](https://x.com/MilesCranmer/status/2137236204248764563)によるものです。@SolsticeEm73365氏の[147バイト版](https://x.com/SolsticeEm73365/status/2137307196853739661)も参考にしました。お二人のコードと重みは、このリポジトリには入っていません。プログラムは新しく書いたもので、重みはランダムな値から探し直しました（`search/`）。

プログラムと重みの探索は、Claude Opus 5.6（Claude Code）で作りました。

## In English
Handwritten-digit readers of about one kilobyte, code and weights included: `tiny.exe` (Windows, 995 bytes, 94.62% on the MNIST test set), `tiny1k.exe` (Windows, 1024 bytes, 96.06%), `tiny-linux` (x86 Linux terminal with mouse, 967 bytes), `tiny.pl` (Mac or Linux terminal; not yet tried on a real Mac) and `tiny.html` (any browser, [try it](https://ynishi2014.github.io/tiny-mnist-exe/tiny.html)). The method is Miles Cranmer's 154-byte NumPy classifier; these are new implementations with centring added, and the weight bytes were searched from random starts on the training images only, as they are and redrawn with thin lines (`search/`). Build with `bash build.sh` (GNU binutils), test with `python3 test.py`.
