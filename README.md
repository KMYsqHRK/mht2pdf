# mht2pdf

MHT (MHTML) 内の画像を取り出し、1画像 = 1ページのPDFにするツールです。
画像が縦に並んだMHTを印刷すると途中で見切れる、という問題を避けられます。

## 準備 (Windows)

```
python -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt
```

## 使い方

`.mht` ファイルを `convert.bat` にドラッグ＆ドロップします。コマンドでも実行できます。

```
.venv\Scripts\python mht2pdf.py ファイル.mht
```

PDFは元のファイルと同じ場所にできます(同名のPDFは上書きされます)。

## 制限

- PDFに入るのは画像だけです。本文の文字は入りません。
- ページの大きさは画像ごとに変わります。
- 縦か横が50px未満の画像は除外します。
