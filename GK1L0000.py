#PGM-ID:GK1L0000
#PGM-NAME:GK自家用オンラインメイン
#最終更新日:2027/01/02

import csv
from datetime import timedelta
from datetime import datetime
from flask import (Flask, render_template, request, redirect, url_for, session, flash, Response, send_file, after_this_request, send_from_directory)
import io
import os
import re
import tempfile
from zoneinfo import ZoneInfo
import zipfile

import GK1S0001
import GK1S0040
import GK1S0041
import GK1S0042
import GK1S0043
import GK1S0044
import GK1S0051
import GK1S0201

import WX0S0000
import WL1M0200
import WL1M0100

app = Flask(__name__)
app.secret_key = "your_fixed_secret_key_here"  # 固定のキーを使用
app.config['SESSION_PERMANENT'] = True
app.config['PERMANENT_SESSION_LIFETIME'] = timedelta(minutes=10)  # セッション有効期限30分

# ログインページ
@app.route('/', methods=['GET', 'POST'])
def GK_login():
    if request.method == 'POST':
        now = datetime.now(ZoneInfo("Asia/Tokyo"))
        in_user = request.form['user']
        in_password = request.form['password']
        if now.hour == 0 and now.minute < 30:
            if in_user != "16A3184":
                flash("午前0時から午前0時30分まではメンテナンス時間です。")
                return redirect(url_for('GK_login'))
        login_ret, info = GK1S0040.login_check(in_user, in_password)
        # if in_user not in ["16A3184"]:
        #     if now.hour in [10,11]:
        #         flash("緊急メンテナンス中")
        #         return redirect(url_for('GK_login'))
        if login_ret == 0:
            session.permanent = True
            session['logged_in'] = True
            session['user_id'] = in_user
            session['authority'] = info
            return redirect(url_for('GK_menu01'))
        else:
            return 'ログイン失敗。ユーザー名またはパスワードが違います。'
    return render_template('GK_login.html')

# メニュー画面
@app.route('/GK_menu01', methods=['GET', 'POST'])
def GK_menu01():
    if not session.get('logged_in'):
        return redirect(url_for('GK_login'))  
    user_id = session.get('user_id')  # ユーザーIDを取得
    #session.pop('_flashes', None)
    rireki_num = GK1S0001.check02(user_id)
    if rireki_num != 0:
        flash("未解答の小テストがあります。")
    init01(user_id)
    if request.method == 'POST':
        init07(user_id)
        shorikbn = request.form['selection']
        if shorikbn == "practice":
            #機能：練習問題
            bunya = request.form['bunya']
            mondai_num = int(request.form['mondai_num'])
            if mondai_num < 5 or mondai_num > 25:
                flash("問題数は5問以上25問以下で指定してください。")
                return redirect(url_for('GK_menu01'))
            init02(user_id)
            if bunya == "Z":
                err, jougen_num = GK1S0001.check_gokuhi(user_id, rireki_num)
                if err:
                    session.pop('_flashes', None)
                    flash(err)
                    return redirect(url_for('GK_menu01'))
                if mondai_num > jougen_num:
                    mondai_num = jougen_num
                if jougen_num != 999:
                    GK1S0001.consume_gokuhi(user_id, mondai_num)
            GK1S0040.insertLog(user_id,"A001",f"{bunya}-{str(mondai_num).zfill(2)}")
            # if bunya == "Z" and user_id == "23C2739":
            #     flash("使用上限回数に達しました。")
            #     return redirect(url_for('GK_menu01')) 
            session[f"{user_id}_fukushu"] = []
            session[f"{user_id}_ix1"] = 0  
            session[f'{user_id}_mondaiNum'] = mondai_num
            session[f'{user_id}_kaitocount'] = 0
            mondai = GK1S0001.get_mondai(bunya, mondai_num)
            session[f"{user_id}_mondai_list"] = mondai
            return redirect(url_for('GK_practice01'))
        elif shorikbn == "test": 
            #機能：小テスト
            err, test = GK1S0001.check01(user_id)
            if err:
                session.pop('_flashes', None)
                flash("今週の小テストは完了しています。")
                return redirect(url_for('GK_menu01'))
            else:
                init03(user_id)
                session[f'{user_id}_test'] = test
                session[f'{user_id}_end'] = 0
                GK1S0040.insertLog(user_id,"A011","")
            return redirect(url_for('GK_test01'))
        elif shorikbn == "fukushu":
            #機能：復習問題
            init05(user_id)
            fukushu_num = request.form['fukushu_num']
            fukushu_kbn = request.form['kbn']
            fukushu_list, fukushu_num = GK1S0001.get_fukushuNum(user_id, fukushu_num, fukushu_kbn)
            if fukushu_list:
                session[f"{user_id}_fukushuList"] = fukushu_list
                session[f"{user_id}_fukushuNum"] = fukushu_num
                session[f"{user_id}_fukushu_ix1"] = 0
                session[f"{user_id}_fukushu_eof"] = 0
                session[f"{user_id}_fukushu_kaitocount"] = 0
                GK1S0040.insertLog(user_id,"A021",f"{fukushu_kbn}-{fukushu_num}")
                return redirect(url_for('GK_fukushu01', err=""))
            else:
                flash("復習対象の問題がありません。")
                return redirect(url_for('GK_menu01'))
        elif shorikbn == "db_show":
            db_kbn = request.form['db_kbn1']
            if db_kbn == "1":
                #機能：学生情報照会
                GK1S0040.insertLog(user_id,"B001","")
                gakuseiList = GK1S0040.get_gakuseiAll()
                return render_template('GK_db001.html',gakuseiList=gakuseiList)     
            elif db_kbn == "2":
                #機能：小テスト履歴照会
                init04(user_id)
                GK1S0040.insertLog(user_id,"B011","")
                if session.get('authority') in [7,8,9]:
                    gakuseiName = GK1S0040.get_gakuseiInfo01()
                    session[f"{user_id}_gakuseiName"] = gakuseiName
                    return render_template('GK_db021.html', gakuseiName=gakuseiName) 
                else:
                    array = GK1S0040.get_rireki(user_id)
                    session[f'{user_id}_rireki'] = array
                    if not array:
                        flash("照会するデータがありません。")
                        return redirect(url_for('GK_menu01')) 
                    return render_template('GK_db020.html',rireki=array)    
            elif db_kbn == "3":
                #機能：学科試験状況照会
                GK1S0040.insertLog(user_id,"B021","")
                gakkaShikenList = GK1S0040.get_gakkaShikenAll()
                session[f"{user_id}_gakkaShikenList"] = gakkaShikenList
                return render_template('GK_db031.html',gakkaShikenList=gakkaShikenList)  
            elif db_kbn == "4":
                #機能：各種CHK状況照会
                GK1S0040.insertLog(user_id,"B031","")
                if session.get('authority') in [6,7,8,9]:
                    chklist = GK1S0040.get_chkListAll()
                    return render_template('GK_db041.html',chklist=chklist)  
                else:
                    id = session.get('user_id')
                    chklist = GK1S0040.get_chkList(id,1)
                    return render_template('GK_db042.html',chklist=chklist)    
            elif db_kbn == "5":
                #機能：養成状況照会
                GK1S0040.insertLog(user_id,"B041","")
                wk51studentList = GK1S0040.get_renkyosei()
                session[f"{user_id}_wk51studentList"] = wk51studentList
                return render_template('GK_db051.html', studentList=wk51studentList,err1="")
            elif db_kbn == "6":
                #機能：養成状況一括照会
                GK1S0040.insertLog(user_id,"B051","")
                wk53yoseiSumAll = GK1S0040.get_yoseiSumAll()
                return render_template('GK_db053.html', wk53yoseiSumAll=wk53yoseiSumAll) 
            elif db_kbn == "7":
                #機能：MT資料作成
                GK1S0040.insertLog(user_id,"B061","")
                mtShiryo = GK1S0040.create_mtShiryo()
                session[f"{user_id}_mtShiryo"] = mtShiryo
                return render_template('GK_db060.html', mtshiryo=mtShiryo)
            elif db_kbn == "8":
                #機能：ガントチャート作成
                GK1S0040.insertLog(user_id,"B071","")
                                # ガントチャートデータ取得
                gantt_data, months = GK1S0040.get_gantt_data()
                session[f"{user_id}_gantt_data"] = gantt_data
                session[f"{user_id}_months"] = months
                # 現在月を取得（YYYYMM形式）
                current_month = datetime.now(ZoneInfo("Asia/Tokyo")).strftime("%Y%m")
                return render_template('GK_db061.html', 
                           gantt_data=gantt_data,
                           months=months,
                           current_month=current_month)
        elif shorikbn == "db_edit":
            db_kbn = request.form['db_kbn2']
            if db_kbn == "1":
                #機能：学生情報訂正
                GK1S0040.insertLog(user_id,"C001","")
                gakuseiData = GK1S0040.get_gakuseiInfo00(session.get('authority'))
                session[f"{user_id}_gakuseiData"] = gakuseiData
                return render_template('GK_db002.html', gakuseiData=gakuseiData, err1="") 
            elif db_kbn == "2":
                #機能：学生情報登録
                GK1S0040.insertLog(user_id,"C011","")
                return redirect(url_for('GK_db004',err=""))
            elif db_kbn == "3":
                #機能：学科試験状況更新
                GK1S0040.insertLog(user_id,"C021","")
                gakkaShiken_data = GK1S0040.get_gakkaShiken(session.get('user_id'))
                if gakkaShiken_data:
                    session[f"{user_id}_gakkaShiken_data"] = gakkaShiken_data
                    date_str = gakkaShiken_data[6]
                    if date_str == None:
                        limitdate = ""
                    else:
                        limitdate = f"{date_str[0:4]}-{date_str[4:6]}-{date_str[6:8]}"
                    session[f"{user_id}_limitdate"] = limitdate
                    return render_template('GK_db032.html', gakkaShiken1=gakkaShiken_data,limitdate1=limitdate, gakkaShiken2=gakkaShiken_data,limitdate2=limitdate, err1="") 
                else:
                    flash("学科試験のデータがありません。学科班に確認してください。")
                    return redirect(url_for('GK_menu01'))               
            elif db_kbn == "4":
                #機能：各種CHK状況更新
                GK1S0040.insertLog(user_id,"C031","")
                gakuseiCHK = GK1S0040.get_renkyosei()
                session[f"{user_id}_gakuseiCHK"] = gakuseiCHK
                return render_template('GK_db043.html', gakuseiCHK=gakuseiCHK, err1="") 
            elif db_kbn == "5":
                #機能：養成状況更新
                GK1S0040.insertLog(user_id,"C041","")
                wk54yoseiKamoku = GK1S0040.get_yoseiKamokuAll()
                session[f"{user_id}_wk54yoseiKamoku"] = wk54yoseiKamoku
                return render_template('GK_db054.html', wk54yoseiKamoku=wk54yoseiKamoku, err1="")     
            elif db_kbn == "6":
                #養成計画登録・訂正
                GK1S0040.insertLog(user_id,"C051","")
                team_list = GK1S0040.get_teamList()
                return render_template('GK_db062.html', team_list=team_list, err="")              
        elif shorikbn == "send_msg":
            #機能：ＭＳＧ送信
            GK1S0040.insertLog(user_id,"D001","")
            return render_template('GK_send_msg1.html', err="")  
        elif shorikbn == "aiTNGC":
            #機能:擬似谷口
            GK1S0040.insertLog(user_id,"E001","")
            taniguchiList = GK1S0201.get_taniguchiAll(user_id)
            return render_template('GK_aiTNGC.html', taniguchiList=taniguchiList, err="")
        elif shorikbn == "wx":
            wx_kbn = request.form['wx_kbn']
            if wx_kbn == "1":
                #機能：METAR/TAF取得
                GK1S0040.insertLog(user_id,"W001","")
                return render_template('GK_WX_MetarTaf.html', err="") 
            elif wx_kbn == "2":
                #機能：資料取得
                GK1S0040.insertLog(user_id,"W011","")
                return render_template('GK_WX_wx.html', err="") 
            elif wx_kbn == "3":
                #機能：概況取得
                GK1S0040.insertLog(user_id,"W021","")
                return render_template('GK_WX_gaikyoIN.html', err="") 
        elif shorikbn == "student_cntl":
            if user_id == "99A0102":
                pass
            else:
                cntl_kbn = request.form['cntl_kbn1']
                gakuseiCHK = GK1S0042.get_gakuseiInfo02()
                session[f"{user_id}_wk81gakuseiName"] = gakuseiCHK
                if cntl_kbn == "1":
                    #機能：会話履歴照会
                    GK1S0040.insertLog(user_id,"F001","")
                    session[f"{user_id}_wk81shoriKbn"] = 1
                    return render_template('GK_db081.html', gakuseiCHK=gakuseiCHK, err1="")
                elif cntl_kbn == "2":
                    #機能：会話履歴更新
                    GK1S0040.insertLog(user_id,"F011","")
                    session[f"{user_id}_wk81shoriKbn"] = 2
                    return render_template('GK_db081.html', gakuseiCHK=gakuseiCHK, err1="")
                elif cntl_kbn == "3":
                    #機能：学習状況照会
                    GK1S0040.insertLog(user_id, "F021", "")
                    info = GK1S0042.get_gakushu()
                    session[f"{user_id}_wk82info"] = info
                    return render_template('GK_gakushu.html', info=info)
        elif shorikbn == "test_cntl":
            cntl_kbn = request.form['cntl_kbn2']
            if cntl_kbn == "1":
                #機能：小テスト発行頻度変更
                GK1S0040.insertLog(user_id,"G001","")
                testInfo = GK1S0043.get_testInfo()
                session[f"{user_id}_wk91testInfoBef"] = testInfo
                return render_template('GK_db091.html', err="", info_bef=testInfo,info_aft=testInfo)
        elif shorikbn == "task_cntl":
            cntl_kbn = request.form['cntl_kbn3']
            if cntl_kbn in ["1", "2"]:
                if cntl_kbn == "1":
                    #機能：タスク照会
                    GK1S0040.insertLog(user_id,"H001","個人")
                    task_list = GK1S0042.get_task1(user_id)
                elif cntl_kbn == "2":
                    #機能：タスク照会
                    GK1S0040.insertLog(user_id,"H001","全体")
                    task_list = GK1S0042.get_task1("")
                if task_list:
                    #管理区分名は管理区分管理セグから取得して画面へ渡す
                    kanriList = GK1S0042.get_kanriName()
                    return render_template('GK_task01.html', task_list=task_list,kanriList=kanriList,cntl_kbn=cntl_kbn,err="")   
                else:
                    flash("タスクが存在しません。")     
            elif cntl_kbn == "3":
                #機能：タスク登録・更新
                GK1S0040.insertLog(user_id,"H011","")
                return redirect(url_for('GK_task02'))
            elif cntl_kbn == "4":
                #機能：タスク削除
                GK1S0040.insertLog(user_id,"H012","")
                return redirect(url_for('GK_task03'))
        elif shorikbn == "nyusho_sim":
            if session.get('authority') in [6, 7, 8, 9]:
                #機能：入所時期シミュレーション（管理者用）
                GK1S0040.insertLog(user_id,"I001","全体")
                simList = GK1S0044.get_stuList()
                simKbn = "1"
            else:
                #機能：入所時期シミュレーション（本人）
                GK1S0040.insertLog(user_id,"I002","本人")
                name = GK1S0040.get_gakuseiName(user_id)
                simList = [[user_id, name]]
                simKbn = "2"
            session[f"{user_id}_wkSimList"] = simList
            session[f"{user_id}_wkSimKbn"] = simKbn
            session.pop(f"{user_id}_wkSimResult", None)
            session.pop(f"{user_id}_wkSimErr", None)
            return redirect(url_for('GK_nyusho_sim01'))
        elif shorikbn == "password":
            cntl_kbn = request.form['cntl_kbnP']
            if cntl_kbn == "1":
                #機能：パスワードリセット
                GK1S0040.insertLog(user_id,"X001","")
                gakuseiData = GK1S0040.get_user()
                session[f"{user_id}_gakuseiData"] = gakuseiData
                return render_template('GK_db011.html', gakuseiData=gakuseiData, err1="") 
            elif cntl_kbn == "2":
                #機能：パスワード変更
                GK1S0040.insertLog(user_id,"X002","")               
                return redirect(url_for('GK_db010',err=""))
        elif shorikbn == "chart":
                #機能：航空図
                GK1S0040.insertLog(user_id,"J001","")
                return redirect(url_for('GK_chart'))
    return render_template('GK_menu01.html')

# 航空図（静的HTMLをキャッシュ・gzip圧縮付きで返す）
@app.route('/GK_chart', methods=['GET'])
def GK_chart():
    if not session.get('logged_in'):
        return redirect(url_for('GK_login'))
    return GK1S0051.get_chart()

# 練習問題（問題表示）
@app.route('/GK_practice01', methods=['GET', 'POST']) 
def GK_practice01():
    if not session.get('logged_in'):
        return redirect(url_for('GK_login'))
    user_id = session.get('user_id')
    if f"{user_id}_mondai_list" not in session:
        return redirect(url_for('GK_menu01'))    
    if session[f"{user_id}_ix1"] == session[f'{user_id}_mondaiNum']:
        end = 1
    else:
        end = 0
        question_index = session[f"{user_id}_ix1"]
        session[f'{user_id}_mondaiNo'] = session[f"{user_id}_mondai_list"][question_index][0] + session[f"{user_id}_mondai_list"][question_index][1] + session[f"{user_id}_mondai_list"][question_index][2]
        question = session[f"{user_id}_mondai_list"][question_index][3].replace("\n", "<br>")  # 改行適用
    if request.method == 'POST':
        return redirect(url_for('GK_practice02', end=end))

    return render_template('GK_practice01.html', question=question)

# 練習問題（解答表示）
@app.route('/GK_practice02', methods=['GET', 'POST'])
def GK_practice02():
    if not session.get('logged_in'):
        return redirect(url_for('GK_login'))   
    user_id = session.get('user_id')
    if f"{user_id}_mondai_list" not in session:
        return redirect(url_for('GK_menu01'))    
    question_index = session[f"{user_id}_ix1"]
    question = session[f"{user_id}_mondai_list"][question_index][3].replace("\n", "<br>")  # 改行適用
    answer = session[f"{user_id}_mondai_list"][question_index][4].replace("\n", "<br>")  # 改行適用

    # 最後の問題かどうかを判定
    if session[f"{user_id}_ix1"] + 1 >= session[f'{user_id}_mondaiNum']:
        err = 1  # 最後の問題
    else:
        err = 0  
    if request.method == 'POST':
        session[f"{user_id}_ix1"] += 1 
        result = request.form["result"]
        if session[f'{user_id}_mondaiNo'][0:1] != 'Z':
            session[f'{user_id}_kaitocount'] += 1
        if result != "1":
            if session[f'{user_id}_mondaiNo'][0:1] == "Z":
                GK1S0001.update_fukushu(user_id, session[f'{user_id}_mondaiNo'], 3)         
            else:
                GK1S0001.update_fukushu(user_id, session[f'{user_id}_mondaiNo'], 2)
            session.pop(f"{user_id}_fukushu", None)
        if err == 0:
            return redirect(url_for('GK_practice01'))
        else:
            GK1S0001.update_fukushu(user_id, session[f'{user_id}_mondaiNo'], 3)
            if session['authority'] not in [7, 9]:
                GK1S0001.grant_count(user_id, session[f"{user_id}_kaitocount"])
            return redirect(url_for('GK_menu01'))  # 最後の問題の場合はメニューに戻る

    return render_template('GK_practice02.html', answer=answer, question=question, err=err)

# 復習問題（問題表示）
@app.route('/GK_fukushu01', methods=['GET', 'POST']) 
def GK_fukushu01():
    if not session.get('logged_in'):
        return redirect(url_for('GK_login'))
    user_id = session.get('user_id')
    if f"{user_id}_fukushuList" not in session:
        return redirect(url_for('GK_menu01'))    

    if session[f"{user_id}_fukushu_ix1"] + 1 == session[f'{user_id}_fukushuNum']:
        err = "この問題が最終問題です。"
        session[f"{user_id}_fukushu_eof"] = 1
    else:
        err = ""
    question_index = session[f"{user_id}_fukushu_ix1"]
    session[f'{user_id}_fukushuNo'] = session[f"{user_id}_fukushuList"][question_index][0] + session[f"{user_id}_fukushuList"][question_index][1] + session[f"{user_id}_fukushuList"][question_index][2]
    question = session[f"{user_id}_fukushuList"][question_index][3].replace("\n", "<br>")  # 改行適用
    if request.method == 'POST':
        return redirect(url_for('GK_fukushu02', err=err))

    return render_template('GK_fukushu01.html', question=question)

# 復習問題（解答表示）
@app.route('/GK_fukushu02', methods=['GET', 'POST'])
def GK_fukushu02():
    if not session.get('logged_in'):
        return redirect(url_for('GK_login'))   
    user_id = session.get('user_id')
    if f"{user_id}_fukushuList" not in session:
        return redirect(url_for('GK_menu01'))   
    if session[f"{user_id}_fukushu_eof"] == 0:
        err = ""
    else:
        err = "この問題が最終問題です。"     
    question_index = session[f"{user_id}_fukushu_ix1"]
    question = session[f"{user_id}_fukushuList"][question_index][3].replace("\n", "<br>")  # 改行適用
    answer = session[f"{user_id}_fukushuList"][question_index][4].replace("\n", "<br>")  # 改行適用
    if request.method == 'POST':
        session[f"{user_id}_fukushu_ix1"] += 1 
        result = request.form["result"]
        session[f"{user_id}_fukushu_kaitocount"] += 1
        GK1S0001.update_fukushu1(user_id,session[f'{user_id}_fukushuNo'],result)
        if session[f"{user_id}_fukushu_eof"] == 0:
            return redirect(url_for('GK_fukushu01'))
        else:
            GK1S0001.grant_count(user_id, session[f"{user_id}_fukushu_kaitocount"])
            init05(user_id)
            return redirect(url_for('GK_menu01'))  # 最後の問題の場合はメニューに戻る

    return render_template('GK_fukushu02.html', answer=answer, question=question,err=err)

# 小テスト問題（問題表示）
@app.route('/GK_test01', methods=['GET', 'POST']) 
def GK_test01():
    if not session.get('logged_in'):
        return redirect(url_for('GK_login'))
    user_id = session.get('user_id')
    if f"{user_id}_test" not in session:
        return redirect(url_for('GK_menu01')) 
    
    err, test = GK1S0001.check01(user_id)      
    session[f'{user_id}_test' ] = test
    numbers = [4, 6, 8, 10, 12]
    column = ["解答結果１", "解答結果２", "解答結果３", "解答結果４", "解答結果５"]
    ix1 = 0
    eof_flg = 0
    while eof_flg == 0:
        if test[numbers[ix1]] == 0:
            mondai = GK1S0001.get_testMondai(test[numbers[ix1]-1])
            mondai.append(column[ix1])
            session[f'{user_id}_testList'] = mondai
            question = mondai[3].replace("\n", "<br>") 
            eof_flg = 1
            if ix1 == 5:
                session[f'{user_id}_end'] = 1
        ix1 = ix1 + 1
        if ix1 == 6:
            eof_flg = 1
    if request.method == 'POST':
        return redirect(url_for('GK_test02'))
    
    return render_template('GK_test01.html', question=question)

# 小テスト問題（解答表示）
@app.route('/GK_test02', methods=['GET', 'POST'])
def GK_test02():
    if not session.get('logged_in'):
        return redirect(url_for('GK_login'))   
    user_id = session.get('user_id')
    if f"{user_id}_test" not in session:
        return redirect(url_for('GK_menu01')) 
       
    question = session[f"{user_id}_testList"][3].replace("\n", "<br>")  # 改行適用
    answer = session[f"{user_id}_testList"][4].replace("\n", "<br>")  # 改行適用

    if request.method == 'POST':
        result = request.form["result"]
        shoriYMD = session[f'{user_id}_test'][1]
        mondai_no = session[f'{user_id}_testList'][0] + session[f'{user_id}_testList'][1] + session[f'{user_id}_testList'][2]
        column =session[f'{user_id}_testList'][5]
        GK1S0001.update_rireki01(user_id, shoriYMD, mondai_no,column, result)
        if result != "1":
            GK1S0001.update_fukushu_test(user_id, mondai_no, 1)
        if column == "解答結果５":
            session[f'{user_id}_end'] = 1
            timezone = datetime.now(ZoneInfo("Asia/Tokyo"))
            kaito_ymd = timezone.strftime('%Y%m%d%H%M')
            GK1S0001.update_rireki02(user_id, shoriYMD, kaito_ymd)
        if session[f'{user_id}_end'] == 1:
            return redirect(url_for('GK_menu01'))  
        else:
            return redirect(url_for('GK_test01'))

    return render_template('GK_test02.html', answer=answer, question=question)

#学生管理セグ・照会
@app.route('/GK_db001', methods=['GET', 'POST'])
def GK_db001():
    user_id = session.get('user_id')
    if not session.get('logged_in'):
        return redirect(url_for('GK_login'))
    if not session.get('authority') in [6,7,8,9]:
        return redirect(url_for('GK_menu01'))
    
    return render_template('GK_db001.html')

#学生管理セグ訂正・照会
@app.route('/GK_db002', methods=['GET', 'POST'])
def GK_db002():
    user_id = session.get('user_id')
    if not session.get('logged_in'):
        return redirect(url_for('GK_login'))
    if not session.get('authority') in [7,9]:
        return redirect(url_for('GK_menu01'))
    
    if request.method == 'POST':
        gakuseiInfo = request.form['selected_studentInfo']
        session[f'{user_id}_gakuseiInfo'] = gakuseiInfo
        ret_gakusei, err = GK1S0040.get_gakusei(gakuseiInfo,session.get('authority'))
        session[f'{user_id}_gakusei'] = ret_gakusei
        return redirect(url_for('GK_db003', gakusei=session.get(f'{user_id}_gakusei'), err=""))

    return render_template('GK_db002.html')

#学生管理セグ・訂正
@app.route('/GK_db003', methods=['GET', 'POST'])
def GK_db003():
    user_id = session.get('user_id')
    if not session.get('logged_in'):
        return redirect(url_for('GK_login'))
    if not session.get('authority') in [7,9]:
        return redirect(url_for('GK_menu01'))
    
    if request.method == 'POST':  
        name = request.form['name']
        status_cd = request.form['status_cd']
        kanri_cd = request.form['kanri_cd']
        shikaku_cd = request.form['shikaku_cd']
        err = GK1S0040.check02(name, status_cd, shikaku_cd)
        if err:
            return render_template('GK_db003.html', gakusei=session.get(f'{user_id}_gakusei'), err =err)   
        list = session.get(f'{user_id}_gakusei')
        id = list[0]
        update_gakusei = [id, name, int(status_cd),int(kanri_cd),int(shikaku_cd)]
        err = GK1S0040.update_gakusei(update_gakusei)
        old_shikaku = {"練許生": 0, "自家用": 1, "教証": 2}.get(list[4], 0)
        GK1S0040.grant_shikaku(id, old_shikaku, int(shikaku_cd))
        err = f"[{name}]の訂正が完了しました。"
        return render_template('GK_db002.html', gakuseiData=session.get(f"{user_id}_gakuseiData"), err1=err) 
    return render_template('GK_db003.html', gakusei=session.get(f'{user_id}_gakusei'), err ="")      

#学生管理セグ・登録
@app.route('/GK_db004', methods=['GET', 'POST'])
def GK_db004():
    user_id = session.get('user_id')
    if not session.get('logged_in'):
        return redirect(url_for('GK_login'))
    if not session.get('authority') in [7,9]:
        return redirect(url_for('GK_menu01'))
    
    if request.method == 'POST':  
        id = request.form['id']
        name = request.form['name']
        status_cd = int(request.form['status_cd'])
        kanri_cd = int(request.form['kanri_cd'])
        shikaku_cd = int(request.form['shikaku_cd'])
        err = GK1S0040.check04(id, name, status_cd, shikaku_cd)
        if err:
            return render_template('GK_db004.html', err =err)   
        err = GK1S0040.insert_gakusei(id, name, status_cd, kanri_cd, shikaku_cd)
        if err:
            return render_template('GK_db004.html', err =err)   
        flash("学生管理セグの登録が完了しました。")
        return redirect(url_for('GK_menu01'))        

    return render_template('GK_db004.html', err="")  

#パスワード変更
@app.route('/GK_db010', methods=['GET', 'POST'])
def GK_db010():
    user_id = session.get('user_id')
    if not session.get('logged_in'):
        return redirect(url_for('GK_login'))
    
    if request.method == 'POST':  
        pass1 = request.form['pass1']
        pass2 = request.form['pass2']
        err = GK1S0040.check03(pass1, pass2)
        if err:
            return render_template('GK_db010.html', err =err)   
        err = GK1S0040.update_password(user_id,pass1)
        flash(f"{user_id}のパスワード変更が完了しました。")
        return redirect(url_for('GK_menu01'))

    return render_template('GK_db010.html', err ="")  

#パスワードリセット（選択）
@app.route('/GK_db011', methods=['GET', 'POST'])
def GK_db011():
    user_id = session.get('user_id')
    if not session.get('logged_in'):
        return redirect(url_for('GK_login'))
    if not session.get('authority') in [7,9]:
        return redirect(url_for('GK_menu01'))
    if request.method == 'POST':
        gakuseiInfo = request.form['selected_studentInfo']
        gakuseiName = GK1S0040.get_userName(gakuseiInfo)
        session[f'{user_id}_wkPCgakusei'] = [gakuseiInfo,gakuseiName]
        return redirect(url_for('GK_db012'))
    #確認画面から戻ってきた場合も一覧を表示するため、メニューで退避した学生一覧を渡す
    return render_template('GK_db011.html',
                           gakuseiData=session.get(f"{user_id}_gakuseiData", []), err1="")

#パスワードリセット（確認）
@app.route('/GK_db012', methods=['GET', 'POST'])
def GK_db012():
    user_id = session.get('user_id')
    if not session.get('logged_in'):
        return redirect(url_for('GK_login'))
    if not session.get('authority') in [7,9]:
        return redirect(url_for('GK_menu01'))
    #選択画面を経由していない場合はメニューへ戻す
    gakusei = session.get(f'{user_id}_wkPCgakusei')
    if not gakusei:
        return redirect(url_for('GK_menu01'))
    if request.method == 'POST':
        newPass = GK1S0040.resetPass(gakusei[0])
        #結果画面へ引き継ぐため[学籍番号, 氏名, 新パスワード]で退避し直す
        session[f'{user_id}_wkPCgakusei'] = [gakusei[0], gakusei[1], newPass]
        return redirect(url_for('GK_db013'))
    return render_template('GK_db012.html', gakusei=gakusei, err="")

#パスワードリセット（結果）
@app.route('/GK_db013', methods=['GET', 'POST'])
def GK_db013():
    user_id = session.get('user_id')
    if not session.get('logged_in'):
        return redirect(url_for('GK_login'))
    if not session.get('authority') in [7,9]:
        return redirect(url_for('GK_menu01'))
    #リセットを実行していない場合はメニューへ戻す
    gakusei = session.get(f'{user_id}_wkPCgakusei')
    if not gakusei or len(gakusei) < 3:
        return redirect(url_for('GK_menu01'))
    return render_template('GK_db013.html', gakusei=gakusei, err="")

#履歴管理セグ・照会（学生用）
@app.route('/GK_db020', methods=['GET', 'POST'])
def GK_db020():
    if not session.get('logged_in'):
        return redirect(url_for('GK_login'))
    
    return render_template('GK_db020.html')

#履歴管理セグ・照会１（管理者用）
@app.route('/GK_db021', methods=['GET', 'POST'])
def GK_db021():
    user_id = session.get('user_id')
    if not session.get('logged_in'):
        return redirect(url_for('GK_login'))
    if f"{user_id}_gakuseiName" not in session:
        return redirect(url_for('GK_menu01'))  
    if not session.get('authority') in [7,8,9]:
        return redirect(url_for('GK_menu01'))
    
    if request.method == 'POST':
        gakuseiID = request.form['selected_student']
        session[f'{user_id}_gakuseiID'] = gakuseiID
        rireki = GK1S0040.get_rireki(gakuseiID)
        session[f'{user_id}_rireki'] = rireki
        return redirect(url_for('GK_db022'))
    
    return render_template('GK_db021.html', gakuseiName=session.get(f"{user_id}_gakuseiName"))

#履歴管理セグ・照会２（管理者用）
@app.route('/GK_db022', methods=['GET', 'POST'])
def GK_db022():
    user_id = session.get('user_id')
    if not session.get('logged_in'):
        return redirect(url_for('GK_login'))
    if f"{user_id}_gakuseiID" not in session:
        return redirect(url_for('GK_menu01'))
    if not session.get('authority') in [7,8,9]:
        return redirect(url_for('GK_menu01'))  
    
    if request.method == 'POST':
        return redirect(url_for('GK_menu01'))
    gakuseiName = GK1S0040.get_gakuseiName(session.get(f'{user_id}_gakuseiID'))
    rireki = session.get(f'{user_id}_rireki')
    
    return render_template('GK_db022.html', gakuseiName=gakuseiName, rireki=session.get(f'{user_id}_rireki'))

#学科試験管理セグ・照会
@app.route('/GK_db031', methods=['GET', 'POST'])
def GK_db031():
    user_id = session.get('user_id')
    if not session.get('logged_in'):
        return redirect(url_for('GK_login'))
    if not session.get('authority') in [6,7,8,9]:
        return redirect(url_for('GK_menu01'))
    if f"{user_id}_gakkaShikenList" not in session:
        return redirect(url_for('GK_menu01'))
    if request.method == 'POST':
        gakkaShikenList = session.get(f'{user_id}_gakkaShikenList')
        output = io.StringIO()
        writer = csv.writer(output)
        writer.writerow(['氏名', '法規', '工学', '気象', '航法', '航特', '有効期間', '更新日'])
        for row in gakkaShikenList:
            writer.writerow(row[:8])
        csv_data = '\ufeff' + output.getvalue()
        output.close()
        return Response(
            csv_data.encode('utf-8'),
            mimetype='text/csv; charset=utf-8',
            headers={'Content-Disposition': "attachment; filename*=UTF-8''%E5%AD%A6%E7%A7%91%E8%A9%A6%E9%A8%93%E7%B5%90%E6%9E%9C.csv"}
        )
    
    gakkaShikenList = session.get(f'{user_id}_gakkaShikenList')
    return render_template('GK_db031.html', gakkaShikenList=gakkaShikenList)

#学科試験管理セグ・訂正
@app.route('/GK_db032', methods=['GET', 'POST'])
def GK_db032():
    user_id = session.get('user_id')
    if not session.get('logged_in'):
        return redirect(url_for('GK_login'))
    if request.method == 'POST':  
        limitDate = request.form['limit']
        kekka = [int(request.form['hoki']), int(request.form['kogaku']), int(request.form['kisho']), int(request.form['koho']),int(request.form['kotoku']), limitDate.replace("-", "")]
        err = GK1S0040.check06(kekka)
        gakkaShiken_old = session.get(f'{user_id}_gakkaShiken_data')
        limitdate_old =session.get(f'{user_id}_limitdate')
        gakkaShiken_new = [gakkaShiken_old[0],kekka[0],kekka[1],kekka[2],kekka[3],kekka[4],gakkaShiken_old[6]]
        limitdate_new = limitDate
        if err:
            return render_template('GK_db032.html', gakkaShiken1=gakkaShiken_old,limitdate1=limitdate_old, gakkaShiken2=gakkaShiken_new,limitdate2=limitdate_new,err=err)   
        err1 = GK1S0040.update_gakkaShiken(user_id,kekka)
        GK1S0040.grant_gakkaShiken(user_id, gakkaShiken_old[1:6], kekka[0:5])
        session.pop('_flashes', None)
        flash("学科試験結果の訂正が完了しました。")
        init06(user_id)
        return redirect(url_for('GK_menu01')) 
    return render_template('GK_db032.html', gakusei=session.get(f'{user_id}_gakusei'), err ="")      

#各種CHK管理セグ・照会（管理者用）
@app.route('/GK_db041', methods=['GET', 'POST'])
def GK_db041():
    user_id = session.get('user_id')
    if not session.get('logged_in'):
        return redirect(url_for('GK_login'))
    if not session.get('authority') in [6,7,8,9]:
        return redirect(url_for('GK_menu01'))
    return render_template('GK_db041.html')

#各種CHK管理セグ・照会（練許生用）
@app.route('/GK_db042', methods=['GET', 'POST'])
def GK_db042():
    user_id = session.get('user_id')
    if not session.get('logged_in'):
        return redirect(url_for('GK_login'))
    if not session.get('authority') in [0]:
        return redirect(url_for('GK_menu01'))
    return render_template('GK_db042.html')

#各種CHK管理セグ訂正・照会
@app.route('/GK_db043', methods=['GET', 'POST'])
def GK_db043():
    user_id = session.get('user_id')
    if not session.get('logged_in'):
        return redirect(url_for('GK_login'))
    if not session.get('authority') in [6,7,9]:
        return redirect(url_for('GK_menu01'))
    if request.method == 'POST':
        chk_id = request.form['selected_chk']
        ret_array, err = GK1S0040.get_gakusei(chk_id,session.get('authority'))
        session[f'{user_id}_chk_id'] = chk_id
        session[f'{user_id}_chk_name'] = ret_array[1]
        chkData = GK1S0040.get_chkList(chk_id,2)
        if chkData:
            for ix1 in range(len(chkData)):
                if ix1 in [1,2,3,4,5,6]:
                    if chkData[ix1] == "":
                        chkdate = ""
                    else:
                        chkdate = f"{chkData[ix1][0:4]}-{chkData[ix1][4:6]}-{chkData[ix1][6:8]}"
                    chkData[ix1] = chkdate
            session[f"{user_id}_chkData1"] = chkData
            return render_template('GK_db044.html', chkData1=chkData, chkData2=chkData,stu_name=ret_array[1],err1="")
        else:
            flash("各種CHKのデータがありません。学科班に確認してください。")    
            return redirect(url_for('GK_menu01'))   
    return render_template('GK_db043.html')

#各種CHK管理セグ訂正・訂正
@app.route('/GK_db044', methods=['GET', 'POST'])
def GK_db044():
    user_id = session.get('user_id')
    if not session.get('logged_in'):
        return redirect(url_for('GK_login'))
    if not session.get('authority') in [6,7,9]:
        return redirect(url_for('GK_menu01'))
    if request.method == 'POST':
        hoki_date = request.form['hoki_date']
        kisho_date = request.form['kishou_date']
        kogaku_date = request.form['kogaku_date']
        joho_date = request.form['joho_date']
        gakuseiCHK_date = request.form['gakuseiCHK_date']
        kyoukanCHK_date = request.form['kyoukanCHK_date']
        hoki_name = request.form['hoki_name']
        kisho_name = request.form['kisho_name']
        kogaku_name = request.form['kogaku_name']
        joho_name = request.form['joho_name']
        gakuseiCHK_name = request.form['gakuseiCHK_name']
        kyoukanCHK_name = request.form['kyoukanCHK_name']
        date_array = [hoki_date, kisho_date, kogaku_date, joho_date, gakuseiCHK_date, kyoukanCHK_date]
        name_array = [hoki_name, kisho_name, kogaku_name, joho_name, gakuseiCHK_name, kyoukanCHK_name]
        bef_array = session.get(f"{user_id}_chkData1")
        err = GK1S0040.check07(date_array, name_array)
        if not err:
            err = GK1S0040.check08(date_array, session.get(f'{user_id}_chk_id'))
        kekka = [bef_array[0], hoki_date, kisho_date, kogaku_date, joho_date, gakuseiCHK_date, 
                 kyoukanCHK_date,hoki_name, kisho_name, kogaku_name, joho_name, gakuseiCHK_name, kyoukanCHK_name]
        if err:
            return render_template('GK_db044.html', chkData1=bef_array, chkData2=kekka,stu_name=session.get(f'{user_id}_chk_name'),err1=err)
        else:
            aft_array1 = [session.get(f'{user_id}_chk_id'), 1,hoki_date.replace("-", ""), kisho_date.replace("-", ""), 
                          kogaku_date.replace("-", ""), joho_date.replace("-", ""), gakuseiCHK_date.replace("-", ""), kyoukanCHK_date.replace("-", "")]
            aft_array2 = [session.get(f'{user_id}_chk_id'), 2,hoki_name, kisho_name, kogaku_name, joho_name, gakuseiCHK_name, kyoukanCHK_name]
            err = GK1S0040.update_chkList(aft_array1, aft_array2)
            GK1S0040.grant_chk(session.get(f'{user_id}_chk_id'), bef_array[1:7], date_array)
            err1 = f"{session.get(f'{user_id}_chk_name')}の訂正が完了しました。"
            return render_template('GK_db043.html', gakuseiCHK=session.get(f"{user_id}_gakuseiCHK"), err1=err1) 

#養成状況管理セグ照会１
@app.route('/GK_db051', methods=['GET', 'POST'])
def GK_db051():
    user_id = session.get('user_id')
    if not session.get('logged_in'):
        return redirect(url_for('GK_login'))
    if request.method == 'POST':
        wk51gakuseiID = request.form['selected_studentInfo']
        wk51gakuseiName = GK1S0040.get_gakuseiName(wk51gakuseiID)
        session[f'{user_id}_wk51gakuseiID'] = wk51gakuseiID
        session[f'{user_id}_wk51gakuseiName'] = wk51gakuseiName
        wk51yoseiJokyo, wk51sum = GK1S0040.get_yoseiJokyo(wk51gakuseiID)
        if not wk51yoseiJokyo:
            err = "照会するデータがありません。"
            return render_template('GK_db051.html', studentList=session.get(f"{user_id}_wk51studentList"), err1=err) 
        session[f'{user_id}_wk51yoseiJokyo'] = wk51yoseiJokyo
        session[f'{user_id}_wk51sum'] = wk51sum
        return redirect(url_for('GK_db052'))
    return render_template('GK_db051.html', studentList=session.get(f"{user_id}_wk51studentList"), err1="")

#養成状況管理セグ照会２
@app.route('/GK_db052', methods=['GET', 'POST'])
def GK_db052():
    user_id = session.get('user_id')
    if not session.get('logged_in'):
        return redirect(url_for('GK_login'))
    if not session.get('authority') in [0,1,6,7,8,9]:
        return redirect(url_for('GK_menu01'))
    
    return render_template('GK_db052.html',
                           wk51yoseiJokyo=session.get(f'{user_id}_wk51yoseiJokyo'),
                           gakuseiName=session.get(f'{user_id}_wk51gakuseiName'),
                           wk51sum=session.get(f'{user_id}_wk51sum'))

#養成状況管理セグ一括照会
@app.route('/GK_db053', methods=['GET', 'POST'])
def GK_db053():
    user_id = session.get('user_id')
    if not session.get('logged_in'):
        return redirect(url_for('GK_login'))
    if not session.get('authority') in [6,7,8,9]:
        return redirect(url_for('GK_menu01'))
    
    if request.method == 'POST':
        csv_data = GK1S0040.get_yoseiAllDataForCSV()
        if not csv_data:
            flash("データの取得に失敗しました。")
            return redirect(url_for('GK_menu01'))  
        output = io.StringIO()
        writer = csv.writer(output)
        for row in csv_data:
            writer.writerow(row)
        csv_content = '\ufeff' + output.getvalue()
        output.close()
        return Response(
            csv_content.encode('utf-8'),
            mimetype='text/csv; charset=utf-8',
            headers={'Content-Disposition': "attachment; filename*=UTF-8''%E9%A4%8A%E6%88%90%E7%8A%B6%E6%B3%81%E4%B8%80%E8%A6%A7.csv"}
        )
    return render_template('GK_db053.html')

#養成状況管理セグ更新１
@app.route('/GK_db054', methods=['GET', 'POST'])
def GK_db054():
    user_id = session.get('user_id')
    if not session.get('logged_in'):
        return redirect(url_for('GK_login'))
    if not session.get('authority') in [1,6,7,9]:
        return redirect(url_for('GK_menu01'))
    if request.method == 'POST':
        yoseiKamoku = request.form.getlist('yoseiKamoku')
        yoseiDate = request.form['yoseiDate']
        if yoseiDate:
            yoseiDate = yoseiDate.replace("-", "")
        session[f'{user_id}_wk54yoseiKamoku_sel'] = yoseiKamoku
        session[f'{user_id}_wk54yoseiDate'] = yoseiDate
        yoseiStudent = GK1S0040.get_renkyosei()
        return render_template('GK_db055.html', wk54yoseiStudent=yoseiStudent, err1="")
    return render_template('GK_db054.html', wk54yoseiKamoku=session.get(f'{user_id}_wk54yoseiKamoku'), wk54yoseiDate=session.get(f'{user_id}_wk54yoseiDate'), err1="")

#養成状況管理セグ更新２
@app.route('/GK_db055', methods=['GET', 'POST'])
def GK_db055():
    user_id = session.get('user_id')
    if not session.get('logged_in'):
        return redirect(url_for('GK_login'))
    if not session.get('authority') in [1,6,7,9]:
        return redirect(url_for('GK_menu01'))
    if request.method == 'POST':
        action = request.form.get('action')
        if action == 'back':
            return render_template('GK_db054.html', wk54yoseiKamoku=session.get(f'{user_id}_wk54yoseiKamoku'), wk54yoseiDate=session.get(f'{user_id}_wk54yoseiDate'), err1="")
        else:
            yoseiStudent = request.form.getlist('yoseiStudent')
        session[f'{user_id}_wk54yoseiStudent'] = yoseiStudent
        yoseiKamoku = session.get(f'{user_id}_wk54yoseiKamoku_sel')
        yoseiDateNew = session.get(f'{user_id}_wk54yoseiDate')
        wk54updateInfo = GK1S0040.get_yoseiJokyoUpd(yoseiKamoku, yoseiStudent, yoseiDateNew)
        session[f'{user_id}_wk54updateInfo'] = wk54updateInfo
        return render_template('GK_db056.html', wk54updateInfo=wk54updateInfo, err1="")
    yoseiStudent = GK1S0040.get_renkyosei()
    return render_template('GK_db055.html', wk54yoseiStudent=yoseiStudent, err1="")

#養成状況管理セグ更新3
@app.route('/GK_db056', methods=['GET', 'POST'])
def GK_db056():
    user_id = session.get('user_id')
    if not session.get('logged_in'):
        return redirect(url_for('GK_login'))
    if not session.get('authority') in [1,6,7,9]:
        return redirect(url_for('GK_menu01'))
    if request.method == 'POST':
        action = request.form.get('action')
        if action == 'back':
            yoseiStudent = GK1S0040.get_renkyosei()
            return render_template('GK_db055.html', wk54yoseiStudent=yoseiStudent, err1="")
        else:
            wk54updateInfo = session.get(f'{user_id}_wk54updateInfo')
            err = GK1S0040.update_yoseiJokyo(wk54updateInfo)
        if err:
            return render_template('GK_db056.html', wk54updateInfo=wk54updateInfo, err1=err)
        session.pop(f'{user_id}_wk54updateInfo', None)
        session.pop(f'{user_id}_wk54yoseiKamoku', None)
        session.pop(f'{user_id}_wk54yoseiDate', None)
        session.pop(f'{user_id}_wk54yoseiStudent', None)
        err1 = "養成状況の更新が完了しました。"
        wk54yoseiKamoku = GK1S0040.get_yoseiKamokuAll()
        session[f'{user_id}_wk54yoseiKamoku'] = wk54yoseiKamoku
        return render_template('GK_db054.html', wk54yoseiKamoku=wk54yoseiKamoku, err1=err1)

#ＭＴ資料作成
@app.route('/GK_db060', methods=['GET', 'POST'])
def GK_db060():
    user_id = session.get('user_id')
    if not session.get('logged_in'):
        return redirect(url_for('GK_login'))
    if not session.get('authority') in [6,7,8,9]:
        return redirect(url_for('GK_menu01'))   
    if request.method == 'POST':
        data = session.get(f"{user_id}_mtShiryo")
        csv_data = GK1S0040.get_mtShiryoForCSV(data)
        if not csv_data:
            flash("データの取得に失敗しました。")
            return redirect(url_for('GK_menu01'))
        output = io.StringIO()
        writer = csv.writer(output)
        for row in csv_data:
            writer.writerow(row)
        csv_content = '\ufeff' + output.getvalue()
        output.close()
        return Response(
            csv_content.encode('utf-8'),
            mimetype='text/csv; charset=utf-8',
            headers={'Content-Disposition': "attachment; filename*=UTF-8''MT%E8%B3%87%E6%96%99.csv"}
        ) 
    return render_template('GK_db060.html', mtshiryo=session.get(f"{user_id}_mtShiryo"))

#ガントチャート作成
@app.route('/GK_db061', methods=['GET', 'POST'])
def GK_db061():
    user_id = session.get('user_id')
    if not session.get('logged_in'):
        return redirect(url_for('GK_login'))
    if not session.get('authority') in [6,7,8,9]:
        return redirect(url_for('GK_menu01'))   
    return render_template('GK_db061.html', 
                           gantt_data=session.get(f"{user_id}_gantt_data"),
                           months=session.get(f"{user_id}_months"),
                           current_month=session.get(f"{user_id}_current_month"))

#養成計画管理セグ・更新（選択）
@app.route('/GK_db062', methods=['GET', 'POST'])
def GK_db062():
    user_id = session.get('user_id')
    if not session.get('logged_in'):
        return redirect(url_for('GK_login'))
    if not session.get('authority') in [7,9]:
        return redirect(url_for('GK_menu01'))   
    if request.method == 'POST':
        team_no = request.form['selected_team']
        teamInfo = GK1S0040.get_yoseiTeamInfo(team_no)
        session[f'{user_id}_yoseiTeamInfoBef'] = teamInfo
        return render_template('GK_db063.html', teamInfoBef=teamInfo, teamInfoAft=teamInfo, err="")
    return render_template('GK_db062.html', team_list=GK1S0040.get_teamList(), err="")

#養成計画管理セグ・更新（更新）
@app.route('/GK_db063', methods=['GET', 'POST'])
def GK_db063():
    user_id = session.get('user_id')
    if not session.get('logged_in'):
        return redirect(url_for('GK_login'))
    if not session.get('authority') in [7,9]:
        return redirect(url_for('GK_menu01'))   
    if request.method == 'POST':
        if request.form.get('action') == 'back':
            return render_template('GK_db062.html', team_list=GK1S0040.get_teamList(), err="")
        yoseiTeamInfoBef = session.get(f'{user_id}_yoseiTeamInfoBef')
        yoseiTeamInfoAft = []
        wk63team_no = yoseiTeamInfoBef[0][0]
        for i in range(6):
            bunya = yoseiTeamInfoBef[i][1]
            yotei = request.form.get(f'yoteiYYYYMM{i}')
            tanto = request.form.get(f'tanto{i}')
            yoseiTeamInfoAft.append([wk63team_no, bunya, yotei, tanto])
        err = GK1S0040.check09(yoseiTeamInfoBef, yoseiTeamInfoAft)
        if err:
            return render_template('GK_db063.html', teamInfoBef=yoseiTeamInfoBef, teamInfoAft=yoseiTeamInfoAft, err=err)
        err = GK1S0040.update_yoseiTeamInfo(yoseiTeamInfoBef, yoseiTeamInfoAft)
        if err:
            return render_template('GK_db063.html', teamInfoBef=yoseiTeamInfoBef, teamInfoAft=yoseiTeamInfoAft, err=err)
        err = "養成計画の更新が完了しました。"
        team_list = GK1S0040.get_teamList()
        return render_template('GK_db062.html', team_list=team_list, err=err)
    return render_template('GK_db063.html', teamInfoBef=yoseiTeamInfoBef, teamInfoAft=yoseiTeamInfoBef, err=err)
    
#ＭＳＧ送信・入力
@app.route('/GK_send_msg1', methods=['GET', 'POST'])
def GK_send_msg1():
    user_id = session.get('user_id')
    if not session.get('logged_in'):
        return redirect(url_for('GK_login'))
    if not session.get('authority') in [6,7,9]:
        return redirect(url_for('GK_menu01'))
    
    if request.method == 'POST':
        msg_kbn = request.form['msg_kbn']
        msg_title = request.form['msg_title']
        msg_body = request.form['msg_body']
        msg_array = [msg_kbn, msg_title, msg_body]
        session[f'{user_id}_msg_data'] = msg_array
        return render_template('GK_send_msg2.html', msg_array=msg_array, err="")
    
    # GET時：セッションにデータがあれば表示（戻るボタン対応）
    msg_array = session.get(f'{user_id}_msg_data')
    return render_template('GK_send_msg1.html', msg_array=msg_array, err="")

#ＭＳＧ送信・送信
@app.route('/GK_send_msg2', methods=['GET', 'POST'])
def GK_send_msg2():  # ← 関数名の重複を修正
    user_id = session.get('user_id')
    if not session.get('logged_in'):
        return redirect(url_for('GK_login'))
    if not session.get('authority') in [6,7,9]:
        return redirect(url_for('GK_menu01'))
    
    if request.method == 'POST':
        action = request.form.get('action')
        if action == 'back':
            # redirectでGK_send_msg1に戻る（セッションからデータ取得）
            return redirect(url_for('GK_send_msg1'))
        else:
            msg_array = session.get(f'{user_id}_msg_data')
            err = GK1S0041.send_msg(msg_array, user_id)
            if err:
                return render_template('GK_send_msg2.html', msg_array=msg_array, err=err)
            session.pop(f'{user_id}_msg_data', None)
            return render_template('GK_send_msg1.html', msg_array=None, err="送信完了しました。")   
    return render_template('GK_send_msg2.html', msg_array=session.get(f'{user_id}_msg_data'), err="")

#擬似谷口
@app.route('/GK_aiTNGC', methods=['GET', 'POST'])
def GK_aiTNGC():
    user_id = session.get('user_id')
    if not session.get('logged_in'):
        return redirect(url_for('GK_login'))
    
    # GETリクエスト時の初期表示
    if request.method == 'GET':
        GK1S0040.insertLog(user_id,"E001","")
        taniguchiList = GK1S0201.get_taniguchiAll(user_id)  # ← これで過去履歴を取得
        return render_template('GK_aiTNGC.html', taniguchiList=taniguchiList, err="")
    
    # POSTリクエスト時の処理
    if request.method == 'POST':
        field_ai = request.form['field']
        message = request.form['message'].strip()
        # ユーザーの質問をDBに保存
        GK1S0201.insert_taniguchi(user_id, 1, field_ai, message)
        # AI応答を取得
        anw, err = GK1S0201.get_ai_main(user_id, field_ai, message)
        if err:
            taniguchiList = GK1S0201.get_taniguchiAll(user_id)
            return render_template('GK_aiTNGC.html', taniguchiList=taniguchiList, err=err)
        
        # AIの回答をDBに保存
        GK1S0201.insert_taniguchi(user_id, 2, field_ai, anw)
        
        # 最新の会話履歴を取得して画面を再描画
        taniguchiList = GK1S0201.get_taniguchiAll(user_id)
        return render_template('GK_aiTNGC.html', taniguchiList=taniguchiList, err="")

# METARTAF取得翻訳
@app.route('/GK_WX_MetarTaf', methods=['GET', 'POST'])
def GK_WX_MetarTaf():
    if not session.get('logged_in'):
        return redirect(url_for('GK_login'))          # ← 旧: url_for('login') は存在しないため修正
    if request.method == 'POST':
        location = request.form['airport']
        shorikbn = request.form['processType']
        metar = request.form['metar']
        taf = request.form['taf']
        filePath, err_msg = WL1M0200.main(shorikbn, location, metar, taf)
        if err_msg != 0:
            # 異常時はエラーメッセージを添えて入力画面を再表示する
            return render_template('GK_WX_MetarTaf.html',
                                   err=WL1M0200.get_err_msg(err_msg),
                                   err_msg=WL1M0200.get_err_msg(err_msg))
        # 送信完了後に一時作業ディレクトリごと削除する
        workdir = os.path.dirname(filePath)
        @after_this_request
        def cleanup(response):
            try:
                WL1M0200.cleanup_workdir(workdir)
            except Exception:
                pass
            return response
        # conditional=False とキャッシュ無効化で、ブラウザ側の古い内容の再表示を防ぐ
        response = send_file(
            filePath,
            as_attachment=True,
            download_name=os.path.basename(filePath),
            conditional=False
        )
        response.headers['Cache-Control'] = 'no-store, no-cache, must-revalidate, max-age=0'
        response.headers['Pragma'] = 'no-cache'
        response.headers['Expires'] = '0'
        return response
    return render_template('GK_WX_MetarTaf.html', err="", err_msg="")

# WX資料取得
@app.route('/GK_WX_wx',methods=['GET', 'POST'])
def GK_WX_wx():
    if not session.get('logged_in'):
        return redirect(url_for('GK_login'))
    if request.method != 'POST':
        return render_template('GK_WX_wx.html')

    def error(msg):
        return render_template('GK_WX_wx.html', err=msg, err_msg=msg)

    location = request.form['airport'][0:4].upper()
    if location and not re.fullmatch(r"[A-Z0-9]{4}", location):
        return error("空港コードが正しくありません。")
    if location == "RJTY":
        location = ""  # RJTY は WX0S0000 が必ず取得するため、重複させない
    # 画面の「1」は自家用（1ファイル）、それ以外は教育用（天気図と参考資料の2ファイル）
    shoriKbn = 0 if request.form['purpose'] == "1" else 1

    # リクエストごとの作業フォルダに作成し、内容をメモリに読み込んでから削除する
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as outdir:
        try:
            fileNames = WX0S0000.main(shoriKbn, outdir, 1, location, session.get('user_id'))
        except Exception:
            app.logger.exception("WX資料の作成に失敗しました")
            return error("資料の作成に失敗しました。")
        if not fileNames:
            return error("23時から24時の間は資料を取得できません。")
        buffer = io.BytesIO()
        if shoriKbn == 0:
            with open(fileNames[0], 'rb') as file:
                buffer.write(file.read())
            download_name = os.path.basename(fileNames[0])
        else:
            with zipfile.ZipFile(buffer, 'w', zipfile.ZIP_DEFLATED) as zipf:
                for file_path in fileNames:
                    zipf.write(file_path, arcname=os.path.basename(file_path))
            download_name = 'wx資料.zip'
    buffer.seek(0)
    return send_file(buffer, as_attachment=True, download_name=download_name)

# WX概況取得（入力画面）
@app.route('/GK_WX_gaikyoIN', methods=['GET', 'POST'])
def GK_WX_gaikyoIN():
    user_id = session.get('user_id')
    if not session.get('logged_in'):
        return redirect(url_for('GK_login'))
    if request.method == 'POST':
        postNo = request.form['postNo'].strip()
        city = request.form['city'].strip()
        err = WL1M0100.check01(postNo, city)
        if err:
            return render_template('GK_WX_gaikyoIN.html', err=err)
        err, gaikyo = WL1M0100.get_gaikyo(postNo, city)
        if err:
            return render_template('GK_WX_gaikyoIN.html', err=err)
        GK1S0040.insertLog(user_id, "W021", "")
        session['gaikyo_postNo'] = postNo
        session['gaikyo_city'] = city
        return redirect(url_for('GK_WX_gaikyoOUT'))
    return render_template('GK_WX_gaikyoIN.html', err="")

# WX概況取得（結果画面）
@app.route('/GK_WX_gaikyoOUT', methods=['GET'])
def GK_WX_gaikyoOUT():
    if not session.get('logged_in'):
        return redirect(url_for('GK_login'))
    postNo = session.get('gaikyo_postNo')
    city = session.get('gaikyo_city')
    # 直接URLを叩かれた場合など、検索条件が無ければ入力画面へ
    if postNo is None or city is None:
        return redirect(url_for('GK_WX_gaikyoIN'))
    err, gaikyo = WL1M0100.get_gaikyo(postNo, city)
    if err:
        return render_template('GK_WX_gaikyoIN.html', err=err)
    return render_template('GK_WX_gaikyoOUT.html',
                           title=gaikyo["title"],
                           now_weather1=gaikyo["now_weather1"],
                           now_weather2=gaikyo["now_weather2"],
                           forecast=gaikyo["forecast"],
                           kinocd=gaikyo["kinocd"])

#会話履歴（選択）
@app.route('/GK_db081', methods=['GET', 'POST'])
def GK_db081():
    user_id = session.get('user_id')
    if not session.get('logged_in'):
        return redirect(url_for('GK_login'))
    if f"{user_id}_wk81gakuseiName" not in session:
        return redirect(url_for('GK_menu01'))  
    if not session.get('authority') in [6,7,9]:
        return redirect(url_for('GK_menu01'))
    if request.method == 'POST':
        shoriKbn = session.get(f"{user_id}_wk81shoriKbn")
        if shoriKbn == 1:
            gakuseiID = request.form['selected_chk']
            session[f'{user_id}_wk81gakuseiID'] = gakuseiID
            wk81kaiwaRireki = GK1S0042.get_KaiwaRireki(gakuseiID)
            session[f'{user_id}_wk81kaiwaRireki'] = wk81kaiwaRireki
            return redirect(url_for('GK_db082'))
        elif shoriKbn == 2:
            gakuseiID = request.form['selected_chk']
            session[f'{user_id}_wk81gakuseiID'] = gakuseiID
            return redirect(url_for('GK_db083'))
    return render_template('GK_db081.html', gakuseiCHK=session.get(f"{user_id}_wk81gakuseiName"), err1="")

#会話履歴（照会）
@app.route('/GK_db082', methods=['GET', 'POST'])
def GK_db082():
    user_id = session.get('user_id')
    if not session.get('logged_in'):
        return redirect(url_for('GK_login'))
    if f"{user_id}_wk81kaiwaRireki" not in session:
        return redirect(url_for('GK_menu01'))
    if not session.get('authority') in [6,7,9]:
        return redirect(url_for('GK_menu01'))
    gakuseiID = session.get(f'{user_id}_wk81gakuseiID')
    return render_template('GK_db082.html',
                           gakuseiID=gakuseiID,
                           gakuseiName=GK1S0040.get_gakuseiName(gakuseiID),
                           kaiwaRireki=session.get(f'{user_id}_wk81kaiwaRireki'),
                           err1="")

#会話履歴（更新）
@app.route('/GK_db083', methods=['GET', 'POST'])
def GK_db083():
    user_id = session.get('user_id')
    if not session.get('logged_in'):
        return redirect(url_for('GK_login'))
    if f"{user_id}_wk81gakuseiID" not in session:
        return redirect(url_for('GK_menu01'))
    if not session.get('authority') in [6,7,9]:
        return redirect(url_for('GK_menu01'))
    gakuseiID = session.get(f'{user_id}_wk81gakuseiID')
    koshinKbn = "1"
    naiyo = ""
    err1 = ""
    msg1 = ""
    if request.method == 'POST':
        koshinKbn = request.form.get('koshin_kbn', "1")
        naiyo = request.form.get('naiyo', "")
        if koshinKbn == "1":
            # 枝番追加：選択値は「管理区分,管理番号」の形式
            kanriKey = request.form.get('kanri_no', "")
            kanriKbn, _, kanriNo = kanriKey.partition(",")
        elif koshinKbn == "2":
            kanriKbn = request.form.get('kanri_kbn', "")
            kanriNo = ""
        else:
            kanriKbn = request.form.get('new_kanri_kbn', "")
            kanriNo = ""
        err, err1 = GK1S0042.insert_Kaiwa(gakuseiID, user_id, koshinKbn, kanriKbn, kanriNo, naiyo)
        if err == 0:
            msg1 = "会話履歴を登録しました。"
            naiyo = ""
    # 登録後の状態を反映するため、既存履歴と選択肢は毎回取得し直す
    kaiwaRireki = GK1S0042.get_KaiwaRireki(gakuseiID)
    kanriNoList, kanriKbnList, newKanriKbnList = GK1S0042.get_KoshinList(gakuseiID)
    return render_template('GK_db083.html',
                           gakuseiName=GK1S0040.get_gakuseiName(gakuseiID),
                           kaiwaRireki=kaiwaRireki,
                           kanriNoList=kanriNoList,
                           kanriKbnList=kanriKbnList,
                           newKanriKbnList=newKanriKbnList,
                           kihyosha=GK1S0040.get_gakuseiName(user_id),
                           ymd=datetime.now(ZoneInfo("Asia/Tokyo")).strftime("%Y%m%d"),
                           koshinKbn=koshinKbn,
                           naiyo=naiyo,
                           err1=err1,
                           msg1=msg1)

#学習状況照会
@app.route('/GK_gakushu', methods=['GET', 'POST'])
def GK_gakushu():
    user_id = session.get('user_id')
    if not session.get('logged_in'):
        return redirect(url_for('GK_login'))
    if f"{user_id}_wk82info" not in session:
        return redirect(url_for('GK_menu01'))
    if not session.get('authority') in [6,7,9]:
        return redirect(url_for('GK_menu01'))
    return render_template('GK_gakushu.html', info=session.get(f'{user_id}_wk82info'))

#小テスト発行頻度更新
@app.route('/GK_db091', methods=['GET','POST'])
def GK_db091():
    user_id = session.get('user_id')
    if not session.get('logged_in'):
        return redirect(url_for('GK_login'))
    if f"{user_id}_wk91testInfoBef" not in session:
        return redirect(url_for('GK_menu01'))
    if not session.get('authority') in [7,9]:
        return redirect(url_for('GK_menu01'))
    if request.method == 'POST':
        bef = session.get(f"{user_id}_wk91testInfoBef")
        akabou = [bef[1][0],request.form['mon_a'],request.form['tue_a'],request.form['wed_a'],request.form['thr_a'],request.form['fri_a'],request.form['sat_a'],request.form['sun_a']]
        jikayo = [bef[0][0],request.form['mon_b'],request.form['tue_b'],request.form['wed_b'],request.form['thr_b'],request.form['fri_b'],request.form['sat_b'],request.form['sun_b']]
        info_bef = session.get(f"{user_id}_wk91testInfoBef")
        err, info_aft, info_flg = GK1S0043.updateData(akabou,jikayo, info_bef)
        if err:
            return render_template('GK_db091.html', err=err, info_bef=info_bef,info_aft=info_aft)
        else:
            err = "小テストの発行頻度を変更しました。"
            return render_template('GK_db092.html', err=err, info=info_aft,info_flg=info_flg)
    return render_template('GK_db091.html', err="", info_bef=session.get(f"{user_id}_wk91testInfoBef"),info_aft=session.get(f"{user_id}_wk91testInfoBef"))

#タスク登録訂正
@app.route('/GK_task02', methods=['GET','POST'])
def GK_task02():
    user_id = session.get('user_id')
    if not session.get('logged_in'):
        return redirect(url_for('GK_login'))
    if not session.get('authority') in [6,7,9]:
        return redirect(url_for('GK_menu01'))
    err = ""
    msg = ""
    if request.method == 'POST':
        shoriKbn = request.form.get('shori_kbn', "1")
        naiyo = request.form.get('naiyo', "")
        tanto = request.form.get('tanto', "")
        kigenDate = request.form.get('kigen', "")
        memo = request.form.get('memo', "")
        shinchoku = request.form.get('shinchoku', "0")
        if shoriKbn == "1":
            #登録
            koshinKbn = request.form.get('koshin_kbn', "1")
            iraimoto = request.form.get('iraimoto', "")
            if koshinKbn == "1":
                # タスクid追加：管理区分のみ選択させ、タスクidは採番する
                kanriKbn = request.form.get('kanri_kbn', "")
                taskId = ""
            else:
                # 枝番追加：選択値は「管理区分,タスクid」の形式
                taskKey = request.form.get('task_id', "")
                kanriKbn, _, taskId = taskKey.partition(",")
            ret_cd, err = GK1S0042.insert_Task(koshinKbn, kanriKbn, taskId, naiyo, tanto,
                                               iraimoto, kigenDate, memo, shinchoku)
            if ret_cd == 0:
                msg = "タスクを登録しました。"
        else:
            #訂正：選択値は「管理区分,タスクid,枝番」の形式
            taskKey = request.form.get('sel_task', "")
            keyList = taskKey.split(",")
            if len(keyList) == 3:
                ret_cd, err = GK1S0042.update_Task(keyList[0], keyList[1], keyList[2], naiyo,
                                                   tanto, kigenDate, memo, shinchoku)
                if ret_cd == 0:
                    msg = "タスクを訂正しました。"
            else:
                err = "訂正するタスクを選択してください。"
    # 登録・訂正の結果を反映するため、一覧は毎回取得し直す
    task_list = GK1S0042.get_task02()
    return render_template('GK_task02.html',
                           task_list=task_list,
                           kanriList=GK1S0042.get_kanriName(),
                           gakkahanList=GK1S0042.get_gakkahan(),
                           err=err,
                           msg=msg)

#タスク削除
@app.route('/GK_task03', methods=['GET','POST'])
def GK_task03():
    user_id = session.get('user_id')
    if not session.get('logged_in'):
        return redirect(url_for('GK_login'))
    if not session.get('authority') in [7,9]:
        return redirect(url_for('GK_menu01'))
    msg = ""
    err = ""
    if request.method == 'POST':
        #チェックした明細を確定し、確認画面へ渡す
        delKeys = request.form.getlist('del_task')
        delList = GK1S0042.get_delList(GK1S0042.get_task03(), delKeys)
        if delList:
            session[f'{user_id}_wk03delList'] = delList
            return redirect(url_for('GK_task04'))
        err = "削除するタスクを選択してください。"
    else:
        #選択画面に戻ってきた時点で確定済みの削除対象は破棄する
        session.pop(f"{user_id}_wk03delList", None)
    task_list = GK1S0042.get_task03()
    kanriList = GK1S0042.get_kanriName()
    return render_template('GK_task03.html', task_list=task_list,kanriList=kanriList,msg=msg,err=err) 

#タスク削除（確認）
@app.route('/GK_task04', methods=['GET','POST'])
def GK_task04():
    user_id = session.get('user_id')
    if not session.get('logged_in'):
        return redirect(url_for('GK_login'))
    if f"{user_id}_wk03delList" not in session:
        return redirect(url_for('GK_task03'))
    if not session.get('authority') in [7,9]:
        return redirect(url_for('GK_menu01'))
    delList = session.get(f'{user_id}_wk03delList')
    kanriList = GK1S0042.get_kanriName()
    if request.method == 'POST':
        ret_cd, err = GK1S0042.delete_Task(delList)
        if ret_cd != 0:
            return render_template('GK_task04.html', delList=delList,kanriList=kanriList,err=err)
        #削除後は選択画面に戻り、完了メッセージを表示する
        session.pop(f"{user_id}_wk03delList", None)
        msg = f"タスクを{len(delList)}件削除しました。"
        return render_template('GK_task03.html', task_list=GK1S0042.get_task03(),
                               kanriList=kanriList,msg=msg,err="")
    return render_template('GK_task04.html', delList=delList,kanriList=kanriList,err="") 

#入所時期シミュレーション（入力）
@app.route('/GK_nyusho_sim01', methods=['GET', 'POST'])
def GK_nyusho_sim01():
    user_id = session.get('user_id')
    if not session.get('logged_in'):
        return redirect(url_for('GK_login'))
    #メニューを経由していない場合はメニューへ戻す
    simList = session.get(f'{user_id}_wkSimList')
    if not simList:
        return redirect(url_for('GK_menu01'))
    if request.method == 'POST':
        #選択値は「学籍番号,試算区分」の形式。試算区分が未選択の学生は含まれない
        selList = request.form.getlist('sim_kbn')
        sim_array = GK1S0044.get_simArray(selList)
        if not sim_array:
            return render_template('GK_nyusho_sim01.html', list=simList,
                                   err="試算区分を選択してください。")
        #戻り値は（試算結果, 遅延フラグ）。遅延フラグは画面表示用の13列と同じ並び
        sim_result, err_flg = GK1S0044.nyusho_sim(sim_array)
        #本人の試算でＥＣＷ＝１の場合は結果画面へ進まず当画面へエラーを出力する
        if session.get(f'{user_id}_wkSimKbn') == "2":
            for ix1 in range(len(sim_result)):
                if sim_result[ix1][0] == GK1S0044.ECW_FUKA:
                    return render_template('GK_nyusho_sim01.html', list=simList,
                                           err="試算不可")
        session[f'{user_id}_wkSimResult'] = sim_result
        session[f'{user_id}_wkSimErr'] = err_flg
        return redirect(url_for('GK_nyusho_sim02'))
    return render_template('GK_nyusho_sim01.html', list=simList, err="")

#入所時期シミュレーション（結果）
@app.route('/GK_nyusho_sim02', methods=['GET', 'POST'])
def GK_nyusho_sim02():
    user_id = session.get('user_id')
    if not session.get('logged_in'):
        return redirect(url_for('GK_login'))
    #試算を実施していない場合は選択画面へ戻す
    sim_result = session.get(f'{user_id}_wkSimResult')
    if not sim_result:
        return redirect(url_for('GK_nyusho_sim01'))
    if request.method == 'POST':
        #機能：ＣＳＶ出力。学籍番号は出力せず、1行目を項目名とする
        output = io.StringIO()
        writer = csv.writer(output)
        for row in GK1S0044.get_csvArray(sim_result):
            writer.writerow(row)
        csv_data = '\ufeff' + output.getvalue()
        output.close()
        return Response(
            csv_data.encode('utf-8'),
            mimetype='text/csv; charset=utf-8',
            headers={'Content-Disposition': "attachment; filename*=UTF-8''%E5%85%A5%E6%89%80%E6%99%82%E6%9C%9F%E3%82%B7%E3%83%9F%E3%83%A5%E3%83%AC%E3%83%BC%E3%82%B7%E3%83%A7%E3%83%B3%E7%B5%90%E6%9E%9C.csv"}
        )
    return render_template('GK_nyusho_sim02.html',
                           titleList=GK1S0044.get_simTitle(),
                           simList=GK1S0044.edit_simResult(sim_result),
                           errList=session.get(f'{user_id}_wkSimErr'), err="")

# セッションの有効期限をリセット
@app.before_request
def refresh_session():
    session.modified = True  

# ログアウト
@app.route('/GK_logout')
def GK_logout():
    session.clear()
    return redirect(url_for('GK_login'))

def init01(user_id):
    session.pop(f"{user_id}_fukushu", None)

def init02(user_id):
    session.pop(f"{user_id}_mondai_list", None)
    session.pop(f"{user_id}_ix1", None)
    session.pop(f"{user_id}_fukushu", None)
    session.pop(f"{user_id}_mondaiNum", None)
    session.pop(f"{user_id}_mondaiNo", None)

def init03(user_id):
    session.pop(f"{user_id}_testList", None)
    session.pop(f"{user_id}_test", None)
    session.pop(f"{user_id}_end", None) 

def init04(user_id):
    session.pop(f"{user_id}_gakuseiName", None)
    session.pop(f"{user_id}_gakuseiID", None)
    session.pop(f"{user_id}_rireki", None)

def init05(user_id):
    session.pop(f"{user_id}_fukushuList", None)
    session.pop(f"{user_id}_fukushuNum", None)
    session.pop(f'{user_id}_fukushuNo', None)
    session.pop(f'{user_id}_fukushu_eof', None)

def init06(user_id):
    session.pop(f"{user_id}_gakkaShiken_data", None)
    session.pop(f"{user_id}_limitdate", None)

def init07(user_id):
    session.pop(f"{user_id}_wkPCgakusei", None)
    session.pop(f"{user_id}_wkSimList", None)
    session.pop(f"{user_id}_wkSimKbn", None)
    session.pop(f"{user_id}_wkSimResult", None)
    session.pop(f"{user_id}_wkSimErr", None)
    session.pop(f"{user_id}_wk51gakuseiID", None)
    session.pop(f"{user_id}_wk51gakuseiName", None)
    session.pop(f"{user_id}_wk51yoseiJokyo", None)
    session.pop(f"{user_id}_wk51sum", None)
    session.pop(f"{user_id}_mtShiryo", None)
    session.pop(f"{user_id}_gantt_data", None)
    session.pop(f"{user_id}_months", None)      
    session.pop(f"{user_id}_current_month", None)
    session.pop(f"{user_id}_wk81gakuseiID", None)
    session.pop(f"{user_id}_wk81gakuseiName", None)
    session.pop(f"{user_id}_wk81kaiwaRireki", None)
    session.pop(f"{user_id}_wk81shoriKbn", None)
    session.pop(f"{user_id}_wk81shoriKbn", None)
    session.pop(f"{user_id}_wk82info", None)
    session.pop(f"{user_id}task02TaskList", None)
    session.pop(f"{user_id}task02user_list", None)
    session.pop(f"{user_id}_wkSimList", None)

if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port, debug=False)

