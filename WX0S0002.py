# PGM-ID:WX0S0002
# PGM-NAME:[WX]高層天気図取得
# 更新日:

from datetime import datetime, timedelta, timezone
import os

import WX0S0010

URL_101_AUPQ78 = [
    "https://weather.kakutyoutakaki.com/tenkizu/{yyyymmdd}/aupq78_{hh}.pdf",
    "101_高層天気図過去１",
]
URL_102_AUPQ78 = [
    "https://weather.kakutyoutakaki.com/tenkizu/{yyyymmdd}/aupq78_{hh}.pdf",
    "102_高層天気図過去２",
]
URL_103_AUPQ78 = [
    "https://www.jma.go.jp/bosai/numericmap/data/nwpmap/aupq78_{hh}.pdf",
    "103_高層天気図最新",
]
URL_111_AUPQ35 = [
    "https://weather.kakutyoutakaki.com/tenkizu/{yyyymmdd}/aupq35_{hh}.pdf",
    "111_高層天気図過去１",
]
URL_112_AUPQ35 = [
    "https://weather.kakutyoutakaki.com/tenkizu/{yyyymmdd}/aupq35_{hh}.pdf",
    "112_高層天気図過去２",
]
URL_113_AUPQ35 = [
    "https://www.jma.go.jp/bosai/numericmap/data/nwpmap/aupq35_{hh}.pdf",
    "113_高層天気図最新",
]
URL_121_AUXN = [
    "https://www.hbc.co.jp/tecweather/archive/pdf/AUXN50_{yyyymmdd}21.pdf",
    "121_500hPa過去１",
]
URL_122_AUXN = [
    "https://www.hbc.co.jp/tecweather/archive/pdf/AUXN50_{yyyymmdd}21.pdf",
    "122_500hPa過去２",
]
URL_123_AUXN = [
    "https://www.jma.go.jp/bosai/numericmap/data/nwpmap/auxn50_12.pdf",
    "123_500hPa最新",
]
JST = timezone(timedelta(hours=9), "JST")


def get_koso(outdir, shoriKbn, timeKbn, temp_file):
    os.makedirs(outdir, exist_ok=True)
    tempfile = []
    tempfile = get_aupq(outdir, shoriKbn, timeKbn, tempfile)
    if shoriKbn == 1:
        tempfile = get_auxn(outdir, shoriKbn, timeKbn, tempfile)
    temp_file.append(WX0S0010.pdf_merge(tempfile, outdir, 2))
    return temp_file


def get_aupq(outdir, shoriKbn, timeKbn, tempfile):
    if shoriKbn == 1:
        for ix1 in range(2):
            url1, name1, url2, name2 = get_url_ptrn1(timeKbn, ix1 + 1, shoriKbn)
            path = WX0S0010.make_path(outdir, name1)
            ret_cd = WX0S0010.download_tenkizu(url1, path)
            if ret_cd != "":
                WX0S0010.make_error_pdf(path, name1, ret_cd)
            tempfile.append(name1)
            path = WX0S0010.make_path(outdir, name2)
            ret_cd = WX0S0010.download_tenkizu(url2, path)
            if ret_cd != "":
                WX0S0010.make_error_pdf(path, name2, ret_cd)
            tempfile.append(name2)

    url1, name1, url2, name2 = get_url_ptrn1(timeKbn, 0, shoriKbn)

    path = WX0S0010.make_path(outdir, name1)
    ret_cd = WX0S0010.download_tenkizu(url1, path)
    if ret_cd != "":
        WX0S0010.make_error_pdf(path, name1, ret_cd)
    tempfile.append(name1)

    path = WX0S0010.make_path(outdir, name2)
    ret_cd = WX0S0010.download_tenkizu(url2, path)
    if ret_cd != "":
        WX0S0010.make_error_pdf(path, name2, ret_cd)
    tempfile.append(name2)

    return tempfile


def get_auxn(outdir, shoriKbn, timeKbn, tempfile):
    now = datetime.now(JST)
    if now.hour >= 4:
        days1, days2 = 3, 2  # 4:00以降
    else:
        days1, days2 = 4, 3  # 4:00より前
    targets = [
        (
            URL_121_AUXN[0].format(yyyymmdd=f"{now - timedelta(days=days1):%Y%m%d}"),
            URL_121_AUXN[1],
        ),
        (
            URL_122_AUXN[0].format(yyyymmdd=f"{now - timedelta(days=days2):%Y%m%d}"),
            URL_122_AUXN[1],
        ),
        URL_123_AUXN,  # 最新
    ]
    for url, name in targets:
        path = WX0S0010.make_path(outdir, name)
        ret_cd = WX0S0010.download_tenkizu(url, path)
        if ret_cd != "":
            WX0S0010.make_error_pdf(path, name, ret_cd)
        tempfile.append(name)

    return tempfile


def get_url_ptrn1(timeKbn, ix, shoriKbn):
    if ix != 0:
        timeKbn_table = {
            1: (21, 3),
            2: (21, 3),
            3: (9, 2),
            4: (9, 2),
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
        ymd = dt.strftime("%Y%m%d")
        hh = dt.strftime("%H")
        if ix == 1:
            return (
                URL_101_AUPQ78[0].format(hh=hh, yyyymmdd=ymd),
                URL_101_AUPQ78[1],
                URL_111_AUPQ35[0].format(hh=hh, yyyymmdd=ymd),
                URL_111_AUPQ35[1],
            )
        elif ix == 2:
            return (
                URL_102_AUPQ78[0].format(hh=hh, yyyymmdd=ymd),
                URL_102_AUPQ78[1],
                URL_112_AUPQ35[0].format(hh=hh, yyyymmdd=ymd),
                URL_112_AUPQ35[1],
            )
    elif ix == 0:
        if timeKbn in [1, 5, 6, 7]:
            hh = "00"
        elif timeKbn in [2, 3, 4]:
            hh = "12"
        return (
            URL_103_AUPQ78[0].format(hh=hh),
            URL_103_AUPQ78[1],
            URL_113_AUPQ35[0].format(hh=hh),
            URL_113_AUPQ35[1],
        )
