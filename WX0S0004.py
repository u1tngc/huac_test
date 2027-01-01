#PGM-ID:WX0S0004
#PGM-NAME:[WX]天気図METAR/TAF取得
#更新日:

import os
from pypdf import PdfWriter
import requests
from tempfile import TemporaryDirectory

import WX0S0010
import WX0S0200

API_URL = 'https://aviationweather.gov/api/data/metar'
API_TIMEOUT = 7
HEADERS = {'User-Agent': 'metartaf-client/1.0'}

def metartaf_main(outdir, location, temp_file):
    tempfile = []
    for ix1 in range(len(location)):
        if location[ix1] == "RJTY":
            name = "301_METARTAF_RJTY"
        else:
            name = f"302_METARTAF_{location[ix1]}"
        # WX0S0200 は Metar.pdf などの固定名を使うため、処理ごとの作業フォルダで実行する
        with TemporaryDirectory(dir=outdir, ignore_cleanup_errors=True) as work:
            if not get_metartaf(work, location[ix1], temp_file):
                WX0S0010.make_error_pdf(WX0S0010.make_path(outdir, name), name,"METAR/TAFの取得に失敗しました")
            else:
                try:
                    WX0S0200.translate_MetarTaf(f"{location[ix1]}_x", os.path.join(work, ""))
                    for src_name in (f"MetarTaf_{location[ix1]}_x.pdf", "Metar.pdf", "Taf.pdf"):
                        src = os.path.join(work, src_name)
                        if os.path.exists(src):
                            os.replace(src, WX0S0010.make_path(outdir, name))
                            break
                    else:
                        raise FileNotFoundError(f"{location[ix1]} の PDF がありません")
                except Exception as e:
                    WX0S0010.make_error_pdf(WX0S0010.make_path(outdir, name), name, e)
        tempfile.append(name)
    temp_file.append(WX0S0010.pdf_merge(tempfile, outdir,3))
    return temp_file

def get_metartaf(outdir, location, temp_file):
    url = f'https://aviationweather.gov/api/data/metar?ids={location}&format=raw&taf=true'
    try:
        response = requests.get(url, headers=HEADERS, timeout=API_TIMEOUT)
        response.raise_for_status()
    except requests.RequestException as e:
        print(f"Error occurred while fetching METAR/TAF: {e}")
        return ""

    if not response.content.strip():  # includes 204 No Content
        return ""

    file_path = os.path.join(outdir, f"MetarTaf_{location}_x.txt")
    with open(file_path, "wb") as file:
        file.write(response.content)
    return file_path
