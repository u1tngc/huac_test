#PGM-ID:WX0S0003
#PGM-NAME:[WX]その他天気図取得
#更新日:

import os

import WX0S0010

URL_201_BLIP = ["http://blipmap.glider.jp/BLIPMAP/KANTO_JAPAN/FCST/sounding3.curr.1400lst.w2.png","200エマグラム"]

URL_501_TANKI = ["https://www.data.jma.go.jp/yoho/data/jishin/kaisetsu_tanki_latest.pdf","501_短期予報解説"]
URL_502_SHUKAN = ["https://www.data.jma.go.jp/yoho/data/jishin/kaisetsu_shukan_latest.pdf","502_週間予報解説"]

URL_MAP = [["https://www.jma.go.jp/bosai/numericmap/data/nwpmap/fxfe5782_{hh}.pdf","611_FXFE5782"],
           ["https://www.jma.go.jp/bosai/numericmap/data/nwpmap/fxfe5784_{hh}.pdf","612_FXFE5784"],
           ["https://www.jma.go.jp/bosai/numericmap/data/nwpmap/fxfe577_{hh}.pdf","613_FXFE577"],
           ["https://www.jma.go.jp/bosai/numericmap/data/nwpmap/fxfe502_{hh}.pdf","621_FXFE502"],
           ["https://www.jma.go.jp/bosai/numericmap/data/nwpmap/fxfe504_{hh}.pdf","622_FXFE504"],
           ["https://www.jma.go.jp/bosai/numericmap/data/nwpmap/fxfe507_{hh}.pdf","623_FXFE507"],
           ["https://www.jma.go.jp/bosai/numericmap/data/nwpmap/fxjp854_{hh}.pdf","631_FXJP854"],
           ["https://www.jma.go.jp/bosai/numericmap/data/nwpmap/aupa20_{hh}.pdf","641_AUPQ20"]]

def get_blip(outdir,shoriKbn,timeKbn,temp_file):
    url, name = URL_201_BLIP
    path = WX0S0010.make_path(outdir, name, ".png")
    ret_cd = WX0S0010.download_tenkizu(url, path)
    if ret_cd != "":
        WX0S0010.make_error_pdf(WX0S0010.make_path(outdir, name), name, ret_cd)
    else:
        outname = WX0S0010.make_path(outdir, name)
        WX0S0010.convert_png_to_pdf(path, outname,1)    
    temp_file.append("200エマグラム")
    return temp_file

def get_sanko(outdir,shoriKbn,timeKbn2,temp_file):
    tempfile = []
    # 501_短期予報解説
    url, name = URL_501_TANKI
    path = WX0S0010.make_path(outdir, name)
    ret_cd = WX0S0010.download_tenkizu(url, path)
    if ret_cd != "":
        WX0S0010.make_error_pdf(path, name, ret_cd)
    tempfile.append(name)
    if shoriKbn == 1:
        # 502_週間予報解説
        url, name = URL_502_SHUKAN
        path = WX0S0010.make_path(outdir, name)
        ret_cd = WX0S0010.download_tenkizu(url, path)
        if ret_cd != "":
            WX0S0010.make_error_pdf(path, name, ret_cd)
        tempfile.append(name)
        if timeKbn2 in [1,3]:
            hh = "00"
        else:
            hh = "12"
        for ix1 in range(len(URL_MAP)):
            url, name = URL_MAP[ix1]
            url = url.format(hh=hh)
            path = WX0S0010.make_path(outdir, name)
            ret_cd = WX0S0010.download_tenkizu(url, path)
            if ret_cd != "":
                WX0S0010.make_error_pdf(path, name, ret_cd)
            tempfile.append(name)
        temp_file.append(WX0S0010.pdf_merge(tempfile, outdir,5))
    else:
        temp_file.append(WX0S0010.pdf_merge(tempfile, outdir,4))
    return temp_file
