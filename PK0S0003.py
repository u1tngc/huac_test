#PGM-ID:PK0S0003
#PGM-NAME:[P]Discord送信
#最終更新日:2026/08/21

import requests
import discord

def send_msg(msg_data, user_id, mention_user_ids,url, db_config):
    """Discord にメッセージを送信
    
    Args:
        msg_data: [区分, タイトル, 本文]
            区分: "1"=通知, "2"=注意, "3"=警告
        user_id: 送信者ID
        mention_user_ids: メンション対象のユーザーIDリスト（空リストまたはNoneでメンションなし）
        url: Discord Webhook URL
        db_config: データベース接続設定
    Returns:
        str: エラーメッセージ（成功時は空文字）
    """
    
    # 入力チェック
    if not msg_data[1]:
        return "タイトルを入力してください。"
    if not msg_data[2]:
        return "本文を入力してください。"
    
    # 区分に応じた色とプレフィックスを設定
    kbn = msg_data[0]
    if kbn == "1":
        color = 0x3498db  # 青色（通知）
        prefix = "【通知】"
    elif kbn == "2":
        color = 0xff0000  # 赤色（注意）
        prefix = "【注意】"
    elif kbn == "3":
        color = 0x800080  # 紫色（警告）
        prefix = ""
    else:
        color = 0x3498db
        prefix = ""
    
    # タイトルと本文
    title = prefix + msg_data[1]
    body = msg_data[2]
    
    # メンション文字列を生成
    mention_user_ids = mention_user_ids or []
    mention_content = " ".join(f"<@{uid}>" for uid in mention_user_ids)
    
    # Discord送信
    try:
        payload = {
            "content": mention_content,  # 空文字ならメンションなし
            "embeds": [{
                "title": title,
                "description": body,
                "color": color,
                "footer": {
                    "text": "※送信専用のため、返信禁止"
                }
            }],
            "allowed_mentions": {
                "users": mention_user_ids  # 明示的に許可したIDのみ通知
            }
        }
        response = requests.post(url, json=payload)

        if response.status_code == 204:
            print(f"Discordへの送信が完了しました。送信者: {user_id}")
            if db_config:
                #基本的にバッチ処理ではDBに送信履歴を残さない
                import GK0S071D
                err = GK0S071D.insert_msg_history(user_id,msg_data[0],msg_data[1],msg_data[2])
            return ""
        else:
            print(f"Discord送信エラー: {response.status_code}")
            return f"送信に失敗しました。(エラーコード: {response.status_code})"
    except discord.NotFound as e:
            print(f"Discord送信エラー: {e}")
            return "送信中にエラーが発生しました。"
    except Exception as e:
        print(f"予期しないエラー: {e}")
        return "送信中にエラーが発生しました。"
