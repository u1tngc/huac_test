#PGM-ID:WX0S0011
#PGM-NAME:[WX]定時天気概況変換
#最終更新日:

import os
import re
import time
import json
import shutil
import base64
from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.chrome.options import Options

def convertToPdf(filename1, filename2, path):
    try:
        # 保存対象URL一覧取得
        html_path = os.path.join(path, filename1)
        # 呼び出し元のリネームが失敗して作成直後のHTMLが残っている場合は、そちらを使う
        new_html = os.path.join(path, f"天気概況_{filename2}.html")
        if os.path.exists(new_html):
            os.replace(new_html, html_path)
        url = f"file:///{html_path.replace(os.sep, '/')}"
        
        print(f"Converting: {html_path}")
        print(f"URL: {url}")
        
        # Chrome オプション設定
        options = Options()
        
        # 重要: ヘッドレスモードを無効にする（印刷問題回避）
        # options.add_argument('--headless')  # コメントアウト
        
        # 代わりにウィンドウを最小化
        options.add_argument('--window-size=1920,1080')
        options.add_argument('--start-minimized')
        
        # その他の安定化オプション
        options.add_argument('--no-sandbox')
        options.add_argument('--disable-dev-shm-usage')
        options.add_argument('--disable-web-security')
        options.add_argument('--disable-features=VizDisplayCompositor')
        
        # ダウンロード設定
        download_path = "C:/Users/tanig/Downloads"
        
        # PDF印刷設定（より確実な設定）
        prefs = {
            "printing.print_preview_sticky_settings.appState": json.dumps({
                "recentDestinations": [{
                    "id": "Save as PDF",
                    "origin": "local",
                    "account": ""
                }],
                "selectedDestinationId": "Save as PDF",
                "version": 2,
                "isHeaderFooterEnabled": False,
                "isLandscapeEnabled": True,
                "isCssBackgroundEnabled": True,
                "mediaSize": {
                    "height_microns": 297000,
                    "name": "ISO_A4",
                    "width_microns": 210000,
                    "custom_display_name": "A4"
                },
                "marginsType": 2,
                "scaling": 90,
                "scalingType": 3,
                "shouldPrintBackgrounds": True,
                "shouldPrintSelectionOnly": False
            }),
            "download.default_directory": download_path,
            "download.prompt_for_download": False,
            "download.directory_upgrade": True,
            "safebrowsing.enabled": True,
            "profile.default_content_setting_values.notifications": 2
        }
        
        options.add_experimental_option("prefs", prefs)
        options.add_argument('--kiosk-printing')
        options.add_argument('--print-to-pdf')

        # ChromeDriverのパス設定
        webdriver_path = os.path.join('C:/Users/tanig/OneDrive/開発言語/谷口ツール/WX資料定時稼働', 'chromedriver.exe')
        
        if not os.path.exists(webdriver_path):
            try:
                from webdriver_manager.chrome import ChromeDriverManager
                webdriver_path = ChromeDriverManager().install()
                if not webdriver_path.endswith('.exe'):
                    webdriver_dir_path = os.path.dirname(webdriver_path)
                    webdriver_path = os.path.join(webdriver_dir_path, 'chromedriver.exe')
            except Exception as e:
                raise Exception(f"ChromeDriver not found: {e}")
        
        print(f"Using ChromeDriver: {webdriver_path}")
        chrome_service = Service(executable_path=webdriver_path)

        with webdriver.Chrome(service=chrome_service, options=options) as driver:
            wait = WebDriverWait(driver, 30)
            driver.implicitly_wait(15)
            
            print("Loading page...")
            driver.get(url)
            
            # ページ読み込み完了まで待機
            wait.until(EC.presence_of_all_elements_located)
            time.sleep(5)  # 追加の待機時間
            
            print("Page loaded, executing print...")
            
            # 方法1: 通常の印刷
            try:
                driver.execute_script('window.print()')
                print("Print command executed, waiting...")
                time.sleep(15)  # 印刷完了まで待機
                
                # PDFファイルの確認
                source_pdf = os.path.join(download_path, "気象概況.pdf")
                if os.path.exists(source_pdf):
                    print("PDF generated successfully with method 1")
                else:
                    raise Exception("PDF not generated with method 1")
                    
            except Exception as e:
                print(f"Method 1 failed: {e}")
                
                # 方法2: CDP (Chrome DevTools Protocol) を使用
                print("Trying method 2 (CDP)...")
                try:
                    # CDP経由で印刷
                    result = driver.execute_cdp_cmd('Page.printToPDF', {
                        'landscape': True,
                        'format': 'A4',
                        'scale': 0.9,
                        'marginTop': 0.4,
                        'marginBottom': 0.4,
                        'marginLeft': 0.4,
                        'marginRight': 0.4,
                        'printBackground': True
                    })
                    
                    # Base64データをPDFファイルに保存
                    pdf_data = base64.b64decode(result['data'])
                    source_pdf = os.path.join(download_path, "気象概況.pdf")
                    with open(source_pdf, 'wb') as f:
                        f.write(pdf_data)
                    
                    print("PDF generated successfully with method 2")
                    
                except Exception as e2:
                    print(f"Method 2 also failed: {e2}")
                    raise Exception("Both PDF generation methods failed")
        
        # PDFファイルの移動（日付フォルダーへ、ファイル名は MM月DD日HH時）
        month, day, hour = map(int, re.match(r"(\d+)月(\d+)日(\d+)時", filename2).groups())
        target_folder = os.path.join(path, f"{month}月{day}日")
        os.makedirs(target_folder, exist_ok=True)
        target_name = f"{month:02d}月{day:02d}日{hour:02d}時_気象概況"
        source_pdf = os.path.join(download_path, "気象概況.pdf")
        target_pdf = os.path.join(target_folder, f"{target_name}.pdf")
        
        print(f"Moving PDF from {source_pdf} to {target_pdf}")
        
        if os.path.exists(source_pdf):
            if os.path.exists(target_pdf):
                os.remove(target_pdf)
            shutil.move(source_pdf, target_pdf)
            print(f"PDF moved successfully: {target_pdf}")
            os.remove(html_path)  # PDFの作成と移動に成功したらHTMLを削除
            return target_name
        else:
            # ダウンロードフォルダの内容を確認
            print("Files in download directory:")
            for file in os.listdir(download_path):
                if file.endswith('.pdf'):
                    print(f"  Found PDF: {file}")
            raise FileNotFoundError(f"Generated PDF not found: {source_pdf}")
            
    except Exception as e:
        print(f"Error in convertToPdf: {e}")
        import traceback
        traceback.print_exc()
        raise

# テスト実行用
if __name__ == "__main__":
    import sys
    if len(sys.argv) >= 4:
        try:
            result = convertToPdf(sys.argv[1], sys.argv[2], sys.argv[3])
            print(f"SUCCESS: {result}")
        except Exception as e:
            print(f"FAILED: {e}")
    else:
        print("Usage: python WX1S0011.py <input_filename> <output_filename> <path>")