#PGM-ID:WX0S0001
#PGM-NAME:[WX]地上天気図取得
#更新日:

from datetime import datetime, timedelta, timezone
import os

import WX0S0010

URL_001_ASAS = ["https://www.data.jma.go.jp/yoho/data/wxchart/quick/{ym}/ASAS_COLOR_{ymdhm}.pdf",
                "001_地上天気図過去１"]
URL_002_ASAS = [URL_001_ASAS[0], "002_地上天気図過去２"]
URL_003_ASAS = ["https://www.data.jma.go.jp/yoho/data/wxchart/quick/ASAS_COLOR.pdf",
                "003_地上天気図最新"]
URL_011_FSAS = ["https://www.data.jma.go.jp/yoho/data/wxchart/quick/FSAS24_COLOR_ASIA.pdf",
                "011_予報天気図１"]
URL_012_FSAS = ["https://www.data.jma.go.jp/yoho/data/wxchart/quick/FSAS48_COLOR_ASIA.pdf",
                "012_予報天気図２"]
URL_021_FEFE = ["https://www.jma.go.jp/bosai/numericmap/data/nwpmap/fefe19.png", "021_週間天気図"]
JST = timezone(timedelta(hours=9), "JST")

def get_tijo(outdir, shoriKbn, timeKbn, temp_file):
    os.makedirs(outdir, exist_ok=True)
    tempfile = []

    #003_地上天気図最新
    url, name = URL_003_ASAS
    path = WX0S0010.make_path(outdir, name)
    ret_cd = WX0S0010.download_tenkizu(url, path)
    if ret_cd != "":
        WX0S0010.make_error_pdf(path, name, ret_cd)
    tempfile.append(name)

    #011_予報天気図１
    url, name = URL_011_FSAS
    path = WX0S0010.make_path(outdir, name)
    ret_cd = WX0S0010.download_tenkizu(url, path)
    if ret_cd != "":
        WX0S0010.make_error_pdf(path, name, ret_cd)
    tempfile.append(name)

    #012_予報天気図２
    url, name = URL_012_FSAS
    path = WX0S0010.make_path(outdir, name)
    ret_cd = WX0S0010.download_tenkizu(url, path)
    if ret_cd != "":
        WX0S0010.make_error_pdf(path, name, ret_cd)
    tempfile.append(name)

    #001_地上天気図過去１、002_地上天気図過去２
    if shoriKbn == 1:
        for ix1 in range(2):
            url, name = get_url_ptrn(timeKbn, ix1 + 1, shoriKbn)
            path = WX0S0010.make_path(outdir, name)
            ret_cd = WX0S0010.download_tenkizu(url, path)
            if ret_cd != "":
                WX0S0010.make_error_pdf(path, name, ret_cd)
            tempfile.append(name)  
        #fefe
        url, name = URL_021_FEFE
        path = WX0S0010.make_path(outdir, name, ".png")
        ret_cd = WX0S0010.download_tenkizu(url, path)
        if ret_cd != "":
            WX0S0010.make_error_pdf(WX0S0010.make_path(outdir, name), name, ret_cd)
            tempfile.append(name)
        else:
            outname = WX0S0010.make_path(outdir, name)
            WX0S0010.convert_png_to_pdf(path, outname,1)    
            tempfile.append(name)
    elif shoriKbn == 0:
        url, name = get_url_ptrn(timeKbn,2,shoriKbn)
        path = WX0S0010.make_path(outdir, name)
        ret_cd = WX0S0010.download_tenkizu(url, path)
        if ret_cd != "":
            WX0S0010.make_error_pdf(path, name, ret_cd)
        tempfile.append(name)         
    temp_file.append(WX0S0010.pdf_merge(tempfile, outdir,1))
    return temp_file

def get_url_ptrn(timeKbn,ix,shoriKbn):
    if shoriKbn == 0:
        timeKbn_table = {
            1: (9, 1),
            2: (9, 1),
            3: (21, 1),
            4: (21, 1),
            5: (21, 1),
            6: (21, 1),
            7: (9, 0),            
        }
        temp_hour, temp_days = timeKbn_table[timeKbn]
    elif shoriKbn == 1:
        timeKbn_table = {
            1: (21, 3),
            2: (21, 3),
            3: (9, 2),
            4: (21, 2),
            5: (9, 2),
            6: (21, 2),
            7: (21, 2),
        }
        temp_hour, base_days = timeKbn_table[timeKbn]
        temp_days = base_days - (ix - 1)
    dt = (datetime.now(JST) - timedelta(days=temp_days)).replace(
    hour=temp_hour, minute=0, second=0, microsecond=0
    )
    dt = dt.astimezone(timezone.utc)
    ymdhm = dt.strftime("%Y%m%d%H%M")
    ym = dt.strftime("%Y%m")
    if ix == 1:
        return URL_001_ASAS[0].format(ym=ym, ymdhm=ymdhm),URL_001_ASAS[1]
    elif ix == 2:
        return URL_002_ASAS[0].format(ym=ym, ymdhm=ymdhm),URL_002_ASAS[1]
