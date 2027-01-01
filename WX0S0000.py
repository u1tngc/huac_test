#PGM-ID:WX0S0000
#PGM-NAME:[WX]天気図取得メイン
#更新日:

from datetime import datetime, time, timedelta, timezone

import WX0S0001
import WX0S0002
import WX0S0003
import WX0S0004
import WX0S0010

# 日本時間（UTC+9）
JST = timezone(timedelta(hours=9), "JST")

def main(shoriKbn,outdir,shoriKetai,location,id):
    WX0S0010.SUFFIX.set(f"_{id}" if shoriKetai == 1 else "")
    temp_file = []
    outfile2 = []
    timeKbn = get_timeKbn(1)
    loc_array = ["RJTY"]
    if location:
        loc_array.append(location)
    if timeKbn == 8:
        return []
    temp_file = WX0S0001.get_tijo(outdir,shoriKbn,timeKbn,temp_file)
    temp_file = WX0S0002.get_koso(outdir,shoriKbn,timeKbn,temp_file)
    temp_file = WX0S0003.get_blip(outdir,shoriKbn,timeKbn,temp_file)
    temp_file = WX0S0004.metartaf_main(outdir,loc_array,temp_file)
    timeKbn2 = get_timeKbn(2)
    if shoriKbn == 1:
        outfile2 = WX0S0003.get_sanko(outdir,shoriKbn,timeKbn2,[])
    else:
        temp_file = WX0S0003.get_sanko(outdir,shoriKbn,timeKbn2,temp_file)
    now = datetime.now(JST)
    mmddhh = f"{now.month:02d}月{now.day:02d}日{now.hour:02d}時"
    outfile = WX0S0010.pdf_merge_final(outdir, temp_file, outfile2, shoriKbn, mmddhh)
    return outfile

def get_timeKbn(shoriKbn):
    now = datetime.now(JST).time()
    if shoriKbn == 1:
        if now < time(1, 30):
            return 1  #  0:00 <  1:30
        if now < time(5, 30):
            return 2  #  1:30 <  5:30
        if now < time(11, 30):
            return 3  #  5:30 < 11:30
        if now < time(13, 30):
            return 4  # 11:30 < 13:30
        if now < time(17, 30):
            return 5  # 13:30 < 17:30
        if now < time(21, 0):
            return 6  # 17:30 < 21:00
        if now < time(23, 0):
            return 7  # 21:00 < 23:00
        return 8      # 23:00 < 24:00
    elif shoriKbn == 2:
        if now < time(2, 0):
            return 1
        if now < time(14, 0):
            return 2
        return 3
