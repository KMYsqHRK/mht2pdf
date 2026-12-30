"""MHT内の画像を取り出し、1画像 = 1ページのPDFにする。

使い方: python mht2pdf.py ファイル.mht [ファイル2.mht ...]
"""
import base64
import email
import io
import re
import sys
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import unquote, unquote_to_bytes, urljoin

from PIL import Image

MIN_SIZE = 50  # これより小さい画像(アイコンや余白)は除く
Image.MAX_IMAGE_PIXELS = None  # 非常に縦長の画像も読めるようにする


class ImgCollector(HTMLParser):
    def __init__(self):
        super().__init__()
        self.sources = []

    def handle_starttag(self, tag, attrs):
        src = dict(attrs).get("src")
        if tag == "img" and src:
            self.sources.append(src)


def image_data(path):
    """MHT内の画像データを、本文に表示される順で返す。"""
    with open(path, "rb") as f:
        msg = email.message_from_binary_file(f)

    images, lookup, pages = [], {}, []
    for part in msg.walk():
        if part.is_multipart():
            continue
        data = part.get_payload(decode=True)
        location = str(part.get("Content-Location", "")).strip()
        if part.get_content_type() == "text/html":
            charset = part.get_content_charset() or "utf-8"
            try:
                html = data.decode(charset, errors="replace")
            except LookupError:
                html = data.decode("utf-8", errors="replace")
            pages.append((location, html))
        elif part.get_content_maintype() in ("image", "application"):
            index = len(images)
            images.append(data)
            cid = str(part.get("Content-ID", "")).strip(" <>")
            if cid:
                lookup["cid:" + cid] = index
            if location:
                lookup[location] = index
                lookup[unquote(location).replace("\\", "/").split("/")[-1]] = index

    ordered, used = [], set()
    for base, html in pages:
        collector = ImgCollector()
        collector.feed(html)
        for src in collector.sources:
            if src.startswith("data:"):
                header, _, body = src.partition(",")
                if header.endswith(";base64"):
                    ordered.append(base64.b64decode(re.sub(r"\s", "", body)))
                else:
                    ordered.append(unquote_to_bytes(body))
                continue
            name = unquote(src).replace("\\", "/").split("/")[-1]
            for key in (src, urljoin(base, src), name):
                if key in lookup:
                    ordered.append(images[lookup[key]])
                    used.add(lookup[key])
                    break

    # 本文から参照をたどれなかった画像は、ファイル内の順で後ろに足す
    ordered += [data for i, data in enumerate(images) if i not in used]
    return ordered


def to_page(data):
    """画像データをPDF用のRGB画像にする。対象外ならNone。"""
    try:
        img = Image.open(io.BytesIO(data))
        img.load()
    except (OSError, SyntaxError):
        return None
    if img.width < MIN_SIZE or img.height < MIN_SIZE:
        return None
    rgba = img.convert("RGBA")
    page = Image.new("RGB", rgba.size, "white")
    page.paste(rgba, mask=rgba.getchannel("A"))
    return page


def convert(path):
    pages = [p for p in map(to_page, image_data(path)) if p]
    if not pages:
        print(f"{path.name}: 画像が見つかりませんでした")
        return False
    # PDFの1ページの上限(200インチ)を超えないように解像度を決める
    longest = max(max(p.size) for p in pages)
    dpi = max(96, longest / 199)
    out = path.with_suffix(".pdf")
    pages[0].save(out, save_all=True, append_images=pages[1:],
                  resolution=dpi, quality=95)
    print(f"{path.name}: {len(pages)}ページ -> {out.name}")
    return True


if __name__ == "__main__":
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    results = [convert(Path(a)) for a in sys.argv[1:]]
    sys.exit(0 if all(results) else 1)
