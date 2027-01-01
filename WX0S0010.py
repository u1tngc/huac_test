#PGM-ID:WX0S0010
#PGM-NAME:[WX]PDF操作
#更新日:

from contextvars import ContextVar
import os
from PIL import Image
from pypdf import PdfWriter
from reportlab.lib.pagesizes import A4, landscape
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.cidfonts import UnicodeCIDFont
from reportlab.pdfgen import canvas
import requests

FONT_NAME = "HeiseiKakuGo-W5"  # reportlab 標準の日本語フォント
BASE_WIDTH_PT = 1191.0  # FSAS24_COLOR_ASIA.pdf の横幅（A3横 420mm）
# ファイル名の末尾に付ける文字列（オンライン時は _学籍番号）。スレッドごとに別の値になる
SUFFIX = ContextVar("SUFFIX", default="")
pdfmetrics.registerFont(UnicodeCIDFont(FONT_NAME))

def pdf_merge(outfile1, outdir, outKbn):
    """outfile1 のPDFをファイル名の昇順で結合して統合前のファイルを削除し、出力ファイル名（拡張子なし）を返す"""
    if outKbn == 1:
        outfile = make_path(outdir, "001地上天気図")
    elif outKbn == 2:
        outfile = make_path(outdir, "100高層天気図")
    elif outKbn == 3:
        outfile = make_path(outdir, "300METARTAF")
    elif outKbn == 4:
        outfile = make_path(outdir, "500短期予報解説")
        os.replace(make_path(outdir, outfile1[0]), outfile)
        return "500短期予報解説"
    elif outKbn == 5:
        outfile = make_path(outdir, "500参考資料")
    if not outfile1:
        raise ValueError("結合するPDFがありません")
    with PdfWriter() as writer:
        for name in sorted(outfile1):
            writer.append(make_path(outdir, name))
        writer.write(outfile)
    for name in set(outfile1):
        path = make_path(outdir, name)
        if path != outfile: 
            os.remove(path)
    return os.path.splitext(os.path.basename(outfile))[0].removesuffix(SUFFIX.get())

def make_path(outdir, name, ext=".pdf"):
    """出力先のフルパス（SUFFIX と拡張子を付ける）"""
    return os.path.join(outdir, name + SUFFIX.get() + ext)

def make_error_pdf(path, file_name, ret_cd):
    """取得失敗を知らせるPDF（A4横・中央寄せ）を作成する"""
    width, height = landscape(A4)
    margin, font_size, leading = 50, 16, 26
    text = (
        "下記のファイルは取得できませんでした。\n"
        "\n"
        "＜ファイル名＞\n"
        f"{file_name}\n"
        "\n"
        "＜エラー内容＞\n"
        f"{ret_cd}"
    )
    lines = wrap_text(text, font_size, width - margin * 2)
    per_page = int((height - margin * 2) // leading)
    pdf = canvas.Canvas(path, pagesize=(width, height))
    # 1ページに収まらない場合は次のページへ続ける
    for i in range(0, len(lines), per_page):
        page = lines[i:i + per_page]
        pdf.setFont(FONT_NAME, font_size)
        y = (height + leading * len(page)) / 2 - font_size  # 上下も中央
        for line in page:
            pdf.drawCentredString(width / 2, y, line)
            y -= leading
        pdf.showPage()
    pdf.save()

def wrap_text(text, font_size, max_width):
    """横幅に収まるように1文字単位で改行する（URLなど空白のない文字列にも対応）"""
    lines = []
    for paragraph in text.split("\n"):
        line = ""
        for ch in paragraph:
            if line and pdfmetrics.stringWidth(line + ch, FONT_NAME, font_size) > max_width:
                lines.append(line)
                line = ""
            line += ch
        lines.append(line)
    return lines

def convert_png_to_pdf(input_path, output_path,tenkizu):
    with Image.open(input_path) as image1:
        im_pdf = image1.convert("RGB")
    # 横幅を基準に解像度を決める（縦も同じ縮尺）
    if tenkizu == 1: #fefe
        resolution = im_pdf.width * 72 / BASE_WIDTH_PT
    else:
        resolution = im_pdf.width * 72 / BASE_WIDTH_PT
    im_pdf.save(output_path, resolution=resolution)
    # pngファイルの削除
    os.remove(input_path)

def download_tenkizu(url, path):
    """成功なら ""、失敗ならエラー内容を返す"""
    try:
        with requests.get(url, timeout=10, stream=True) as response:
            response.raise_for_status()  # 404 なども失敗として扱う
            with open(path, "wb") as file:
                for chunk in response.iter_content(200000):
                    file.write(chunk)
    except (requests.exceptions.RequestException, OSError) as e:
        return f"{type(e).__name__}: {e}"
    return ""

def pdf_merge_final(outdir, temp_file, outfile2, shoriKbn,mmddhh):
    ret_file = []
    if shoriKbn == 0:
        fileName = f"{mmddhh}_【自】天気図"
    elif shoriKbn == 1:
        fileName = f"{mmddhh}_【教】天気図"
    with PdfWriter() as writer:
        for name in sorted(temp_file):
            writer.append(make_path(outdir, name))
        writer.write(make_path(outdir, fileName))
    for name in set(temp_file):
        path = make_path(outdir, name)
        if name != fileName: 
            os.remove(path)  
    ret_file.append(make_path(outdir, fileName))
    if shoriKbn == 1:
        fileName2 = f"{mmddhh}_【教】参考資料"
        with PdfWriter() as writer:
            for name in sorted(outfile2):
                writer.append(make_path(outdir, name))
            writer.write(make_path(outdir, fileName2))
        for name in set(outfile2):
            path = make_path(outdir, name)
            if name != fileName2: 
                os.remove(path) 
        ret_file.append(make_path(outdir, fileName2))
    return ret_file
