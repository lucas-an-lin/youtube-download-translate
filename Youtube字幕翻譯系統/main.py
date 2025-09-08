import tkinter as tk
from tkinter import ttk, messagebox
import yt_dlp
import subprocess
import os
import re
from pathlib import Path
import whisper
import json
import threading

def transcribe_audio_to_srt(input_video_path, language="auto", progress_callback=None):
    """
    使用 OpenAI Whisper 將影片音訊轉換為字幕（含時間碼）
    
    Args:
        input_video_path (str): 輸入影片檔案路徑
        language (str): 語音辨識語言，預設為 "auto"
        progress_callback (function): 進度回調函數
    
    Returns:
        str: 字幕檔案路徑（.srt 格式）
    """
    try:
        print(f"正在載入 Whisper 模型...")
        if progress_callback:
            progress_callback("正在載入 Whisper 模型...", 90)
        
        # 載入 Whisper 模型
        model = whisper.load_model("base")
        
        print(f"正在轉錄影片: {input_video_path}")
        print(f"辨識語言: {language}")
        if progress_callback:
            progress_callback("正在轉錄影片...", 92)
        
        # 使用 Whisper 轉錄影片
        if language == "auto":
            result = model.transcribe(input_video_path)
        else:
            result = model.transcribe(input_video_path, language=language)
        
        # 檢查轉錄結果
        if not result:
            raise RuntimeError("Whisper 轉錄失敗，沒有返回結果")
        
        # 取得字幕段落
        segments = result.get("segments", [])
        if not segments:
            raise RuntimeError("Whisper 轉錄結果中沒有找到字幕段落")
        
        # 建立輸出檔案路徑
        video_path = Path(input_video_path)
        output_srt_path = video_path.parent / f"{video_path.stem}_captions.srt"
        
        print(f"正在生成 SRT 字幕檔: {output_srt_path}")
        if progress_callback:
            progress_callback("正在生成字幕檔案...", 94)
        
        # 將轉錄結果轉換為 SRT 格式
        with open(output_srt_path, 'w', encoding='utf-8') as f:
            for i, segment in enumerate(segments, 1):
                # 檢查字幕段落是否有效
                if not segment or not isinstance(segment, dict):
                    print(f"警告：跳過無效的字幕段落 {i}")
                    continue
                
                # 取得開始和結束時間（秒）
                start_time = segment.get("start", 0)
                end_time = segment.get("end", 0)
                
                # 轉換時間格式為 HH:MM:SS,mmm
                start_formatted = format_time_for_srt(start_time)
                end_formatted = format_time_for_srt(end_time)
                
                # 取得字幕文字
                text = segment.get("text", "").strip()
                
                # 跳過空白的字幕
                if not text:
                    continue
                
                # 寫入 SRT 格式
                f.write(f"{i}\n")
                f.write(f"{start_formatted} --> {end_formatted}\n")
                f.write(f"{text}\n\n")
        
        print(f"字幕轉錄完成: {output_srt_path}")
        if progress_callback:
            progress_callback("字幕轉錄完成！", 95)
        return str(output_srt_path)
        
    except Exception as e:
        print(f"轉錄過程中發生錯誤: {str(e)}")
        if progress_callback:
            progress_callback(f"轉錄錯誤: {str(e)}", 0)
        raise

def format_time_for_srt(seconds):
    """
    將秒數轉換為 SRT 時間格式 (HH:MM:SS,mmm)
    
    Args:
        seconds (float): 秒數
    
    Returns:
        str: 格式化的時間字串
    """
    hours = int(seconds // 3600)
    minutes = int((seconds % 3600) // 60)
    secs = int(seconds % 60)
    milliseconds = int((seconds % 1) * 1000)
    
    return f"{hours:02d}:{minutes:02d}:{secs:02d},{milliseconds:03d}"

def translate_srt_with_simple_translation(input_srt_path, output_srt_path, bilingual=False, progress_callback=None):
    """
    使用簡單翻譯將英文字幕翻譯成繁體中文（備用方案）
    
    Args:
        input_srt_path (str): 輸入英文字幕檔案路徑
        output_srt_path (str): 輸出中文字幕檔案路徑
        bilingual (bool): 是否輸出雙語字幕（英文 + 中文）
        progress_callback (function): 進度回調函數
    
    Returns:
        str: 翻譯後的字幕檔案路徑
    """
    try:
        print(f"正在讀取字幕檔案: {input_srt_path}")
        if progress_callback:
            progress_callback("正在讀取字幕檔案...", 95)
        
        # 讀取 SRT 檔案
        with open(input_srt_path, 'r', encoding='utf-8') as f:
            content = f.read()
        
        # 解析 SRT 格式
        subtitle_blocks = parse_srt_content(content)
        
        print(f"找到 {len(subtitle_blocks)} 個字幕段落")
        if progress_callback:
            progress_callback(f"找到 {len(subtitle_blocks)} 個字幕段落，開始翻譯...", 97)
        
        # 翻譯每個字幕段落
        translated_blocks = []
        for i, block in enumerate(subtitle_blocks, 1):
            print(f"正在翻譯第 {i}/{len(subtitle_blocks)} 段...")
            if progress_callback:
                progress_percent = 97 + (i / len(subtitle_blocks)) * 2
                progress_callback(f"正在翻譯第 {i}/{len(subtitle_blocks)} 段...", progress_percent)
            
            # 檢查字幕區塊是否有效
            if not block or not isinstance(block, dict):
                print(f"警告：跳過無效的字幕區塊 {i}")
                continue
            
            # 提取英文文字
            english_text = block.get('text', '').strip()
            
            if not english_text:
                continue
            
            # 使用簡單翻譯
            try:
                chinese_text = translate_text_simple(english_text)
                
                # 建立翻譯後的字幕區塊
                translated_block = {
                    'index': block.get('index', i),
                    'start_time': block.get('start_time', '00:00:00,000'),
                    'end_time': block.get('end_time', '00:00:00,000'),
                    'english_text': english_text,
                    'chinese_text': chinese_text
                }
                
                translated_blocks.append(translated_block)
                
            except Exception as e:
                print(f"翻譯第 {i} 段時發生錯誤: {str(e)}")
                # 如果翻譯失敗，保留原文
                translated_block = {
                    'index': block.get('index', i),
                    'start_time': block.get('start_time', '00:00:00,000'),
                    'end_time': block.get('end_time', '00:00:00,000'),
                    'english_text': english_text,
                    'chinese_text': english_text  # 保留原文
                }
                translated_blocks.append(translated_block)
        
        # 寫入翻譯後的字幕檔案
        print(f"正在寫入翻譯後的字幕檔案: {output_srt_path}")
        if progress_callback:
            progress_callback("正在寫入翻譯後的字幕檔案...", 99)
        
        with open(output_srt_path, 'w', encoding='utf-8') as f:
            for block in translated_blocks:
                # 檢查字幕區塊是否有效
                if not block or not isinstance(block, dict):
                    continue
                
                # 寫入序號
                f.write(f"{block.get('index', '1')}\n")
                
                # 寫入時間碼
                f.write(f"{block.get('start_time', '00:00:00,000')} --> {block.get('end_time', '00:00:00,000')}\n")
                
                # 寫入字幕文字
                if bilingual:
                    # 雙語模式：英文 + 中文
                    f.write(f"{block.get('english_text', '')}\n")
                    f.write(f"{block.get('chinese_text', '')}\n")
                else:
                    # 單語模式：只顯示中文
                    f.write(f"{block.get('chinese_text', '')}\n")
                
                f.write("\n")
        
        print(f"字幕翻譯完成: {output_srt_path}")
        if progress_callback:
            progress_callback("字幕翻譯完成！", 100)
        return output_srt_path
        
    except Exception as e:
        print(f"翻譯過程中發生錯誤: {str(e)}")
        if progress_callback:
            progress_callback(f"翻譯錯誤: {str(e)}", 0)
        raise

def parse_srt_content(content):
    """
    解析 SRT 格式內容
    
    Args:
        content (str): SRT 檔案內容
    
    Returns:
        list: 字幕區塊列表
    """
    blocks = []
    lines = content.strip().split('\n')
    
    i = 0
    while i < len(lines):
        line = lines[i].strip()
        
        # 跳過空行
        if not line:
            i += 1
            continue
        
        # 檢查是否為序號
        if line.isdigit():
            index = int(line)
            i += 1
            
            # 讀取時間碼行
            if i < len(lines):
                time_line = lines[i].strip()
                i += 1
                
                # 解析時間碼
                if ' --> ' in time_line:
                    start_time, end_time = time_line.split(' --> ')
                    
                    # 讀取字幕文字
                    text_lines = []
                    while i < len(lines) and lines[i].strip():
                        text_lines.append(lines[i].strip())
                        i += 1
                    
                    text = '\n'.join(text_lines)
                    
                    # 建立字幕區塊
                    block = {
                        'index': index,
                        'start_time': start_time,
                        'end_time': end_time,
                        'text': text
                    }
                    blocks.append(block)
        
        i += 1
    
    return blocks

def translate_text_simple(text):
    """
    簡單的英文到中文翻譯函式
    這裡可以整合 Google Translate API 或其他翻譯服務
    
    Args:
        text (str): 英文文字
    
    Returns:
        str: 翻譯後的中文文字
    """
    # 這裡可以整合各種翻譯 API
    # 例如：Google Translate API, DeepL API, 等等
    
    # 暫時使用一個簡單的翻譯字典作為示例
    translation_dict = {
        "hello": "你好",
        "world": "世界",
        "welcome": "歡迎",
        "thank you": "謝謝",
        "goodbye": "再見",
        "please": "請",
        "sorry": "抱歉",
        "excuse me": "對不起",
        "how are you": "你好嗎",
        "fine": "很好",
        "good": "好",
        "bad": "壞",
        "yes": "是",
        "no": "不",
        "what": "什麼",
        "where": "哪裡",
        "when": "什麼時候",
        "why": "為什麼",
        "how": "如何",
        "who": "誰"
    }
    
    # 簡單的翻譯邏輯
    translated_text = text.lower()
    for english, chinese in translation_dict.items():
        translated_text = translated_text.replace(english, chinese)
    
    # 如果沒有找到翻譯，返回原文
    if translated_text == text.lower():
        return f"[翻譯待完成] {text}"
    
    return translated_text

def handle_error(error, context, progress_callback=None, fallback_message="操作失敗"):
    """
    統一的錯誤處理函數
    
    Args:
        error: 錯誤物件
        context (str): 錯誤上下文
        progress_callback (function): 進度回調函數
        fallback_message (str): 備用錯誤訊息
    
    Returns:
        str: 格式化的錯誤訊息
    """
    error_msg = str(error)
    print(f"⚠️ {context}時發生錯誤: {error_msg}")
    
    if progress_callback:
        progress_callback(f"{context}錯誤: {error_msg}", 0)
    
    # 根據錯誤類型提供具體的解決建議
    if "timeout" in error_msg.lower() or "timed out" in error_msg.lower():
        return f"{context}超時，請檢查網路連線或檔案大小"
    elif "ffmpeg" in error_msg.lower():
        return f"{context}失敗，請檢查 FFmpeg 安裝"
    elif "whisper" in error_msg.lower():
        return f"{context}失敗，請檢查 Whisper 模型"
    elif "yt-dlp" in error_msg.lower():
        return f"{context}失敗，請檢查 YouTube 網址或網路連線"
    else:
        return f"{fallback_message}: {error_msg}"

def burn_subtitles_bottom(input_video_path, srt_path, extra_height=120, margin_v=30, font_size=28, progress_callback=None):
    """
    產生下方黑邊並將 SRT 字幕燒錄在底部（置中）

    Args:
        input_video_path (str): 原始影片路徑
        srt_path (str): SRT 字幕檔路徑（建議 UTF-8 編碼）
        extra_height (int): 於底部新增的黑邊高度（像素）
        margin_v (int): 底部邊距（字與畫面底緣的距離，像素）
        font_size (int): 字體大小
        progress_callback (function): 進度回調

    Returns:
        str: 燒字幕後的新影片路徑；若失敗，回傳原影片路徑
    """
    try:
        video_path = Path(input_video_path)
        subs_path = Path(srt_path)
        if not video_path.exists() or not subs_path.exists():
            return input_video_path

        # 以「原影片檔名_字幕檔名.mp4」為輸出檔名
        output_path = video_path.parent / f"{video_path.stem}_{subs_path.stem}.mp4"

        # 使用單引號包住 filename，並僅跳脫單引號；其餘字元保持原樣（FFmpeg 可解析）
        subs_posix = subs_path.as_posix()
        subs_quoted = subs_posix.replace("'", r"\'")

        # 先 pad 再 subtitles，讓字幕對齊到擴增後的底部黑邊
        vf_filter = (
            f"pad=iw:ih+{extra_height}:0:{extra_height}:color=black,"
            f"subtitles='{subs_quoted}':charenc=UTF-8:force_style='Alignment=2,MarginV={margin_v},Fontsize={font_size},Outline=2,Shadow=1'"

        )

        cmd = [
            'ffmpeg', '-i', str(video_path),
            '-vf', vf_filter,
            '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '18',
            '-c:a', 'copy',
            '-y', str(output_path)
        ]

        if progress_callback:
            progress_callback("正在燒錄字幕至下方...", 98)

        print(f"FFmpeg 燒錄字幕命令: {' '.join(cmd)}")
        # Windows 主控台常為 cp950，FFmpeg 輸出含 UTF-8 可能造成解碼錯誤
        result = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            encoding='utf-8',
            errors='ignore',
            timeout=600
        )

        if result.returncode == 0 and output_path.exists() and output_path.stat().st_size > 0:
            print(f"✓ 成功生成含下方字幕的影片: {output_path}")
            if progress_callback:
                progress_callback("字幕燒錄完成！", 100)
            return str(output_path)
        else:
            print("⚠️ 字幕燒錄失敗，回退為原始影片")
            print(result.stderr)
            return input_video_path

    except subprocess.TimeoutExpired:
        print("⚠️ 字幕燒錄超時，回退為原始影片")
        return input_video_path
    except Exception as e:
        print(f"⚠️ 字幕燒錄時發生錯誤：{str(e)}")
        return input_video_path

def translate_srt_with_google_translate(input_srt_path, output_srt_path, bilingual=False, progress_callback=None):
    """
    使用 Google Translate API 將英文字幕翻譯成繁體中文
    需要安裝：pip install googletrans==4.0.0rc1
    
    Args:
        input_srt_path (str): 輸入英文字幕檔案路徑
        output_srt_path (str): 輸出中文字幕檔案路徑
        bilingual (bool): 是否輸出雙語字幕（英文 + 中文）
        progress_callback (function): 進度回調函數
    
    Returns:
        str: 翻譯後的字幕檔案路徑
    """
    try:
        from googletrans import Translator
        
        print(f"正在初始化 Google Translate...")
        if progress_callback:
            progress_callback("正在初始化 Google Translate...", 95)
        
        translator = Translator()
        
        print(f"正在讀取字幕檔案: {input_srt_path}")
        if progress_callback:
            progress_callback("正在讀取字幕檔案...", 96)
        
        # 讀取 SRT 檔案
        with open(input_srt_path, 'r', encoding='utf-8') as f:
            content = f.read()
        
        # 解析 SRT 格式
        subtitle_blocks = parse_srt_content(content)
        
        print(f"找到 {len(subtitle_blocks)} 個字幕段落")
        if progress_callback:
            progress_callback(f"找到 {len(subtitle_blocks)} 個字幕段落，開始翻譯...", 97)
        
        # 翻譯每個字幕段落
        translated_blocks = []
        for i, block in enumerate(subtitle_blocks, 1):
            print(f"正在翻譯第 {i}/{len(subtitle_blocks)} 段...")
            if progress_callback:
                progress_percent = 97 + (i / len(subtitle_blocks)) * 2
                progress_callback(f"正在翻譯第 {i}/{len(subtitle_blocks)} 段...", progress_percent)
            
            # 檢查字幕區塊是否有效
            if not block or not isinstance(block, dict):
                print(f"警告：跳過無效的字幕區塊 {i}")
                continue
            
            # 提取英文文字
            english_text = block.get('text', '').strip()
            
            if not english_text:
                continue
            
            # 使用 Google Translate 翻譯
            try:
                result = translator.translate(english_text, dest='zh-tw')
                if not result:
                    raise RuntimeError("Google Translate 沒有返回翻譯結果")
                chinese_text = result.text
                
                # 建立翻譯後的字幕區塊
                translated_block = {
                    'index': block.get('index', i),
                    'start_time': block.get('start_time', '00:00:00,000'),
                    'end_time': block.get('end_time', '00:00:00,000'),
                    'english_text': english_text,
                    'chinese_text': chinese_text
                }
                
                translated_blocks.append(translated_block)
                
            except Exception as e:
                print(f"翻譯第 {i} 段時發生錯誤: {str(e)}")
                # 如果翻譯失敗，保留原文
                translated_block = {
                    'index': block.get('index', i),
                    'start_time': block.get('start_time', '00:00:00,000'),
                    'end_time': block.get('end_time', '00:00:00,000'),
                    'english_text': english_text,
                    'chinese_text': english_text  # 保留原文
                }
                translated_blocks.append(translated_block)
        
        # 寫入翻譯後的字幕檔案
        print(f"正在寫入翻譯後的字幕檔案: {output_srt_path}")
        if progress_callback:
            progress_callback("正在寫入翻譯後的字幕檔案...", 99)
        
        with open(output_srt_path, 'w', encoding='utf-8') as f:
            for block in translated_blocks:
                # 檢查字幕區塊是否有效
                if not block or not isinstance(block, dict):
                    continue
                
                # 寫入序號
                f.write(f"{block.get('index', '1')}\n")
                
                # 寫入時間碼
                f.write(f"{block.get('start_time', '00:00:00,000')} --> {block.get('end_time', '00:00:00,000')}\n")
                
                # 寫入字幕文字
                if bilingual:
                    # 雙語模式：英文 + 中文
                    f.write(f"{block.get('english_text', '')}\n")
                    f.write(f"{block.get('chinese_text', '')}\n")
                else:
                    # 單語模式：只顯示中文
                    f.write(f"{block.get('chinese_text', '')}\n")
                
                f.write("\n")
        
        print(f"字幕翻譯完成: {output_srt_path}")
        if progress_callback:
            progress_callback("字幕翻譯完成！", 100)
        return output_srt_path
        
    except ImportError:
        print("Google Translate 未安裝，請執行: pip install googletrans==4.0.0rc1")
        if progress_callback:
            progress_callback("Google Translate 未安裝", 0)
        raise
    except Exception as e:
        print(f"翻譯過程中發生錯誤: {str(e)}")
        if progress_callback:
            progress_callback(f"翻譯錯誤: {str(e)}", 0)
        raise

def check_and_merge_video(video_path, progress_callback=None):
    """
    檢查影片檔案是否包含音訊，如果沒有則嘗試合併
    
    Args:
        video_path (str): 影片檔案路徑
        progress_callback (function): 進度回調函數
    
    Returns:
        str: 合併後的檔案路徑或原始檔案路徑
    """
    try:
        print(f"正在檢查檔案: {os.path.basename(video_path)}")
        if progress_callback:
            progress_callback("檢查檔案內容...", 75)
        
        # 使用 ffprobe 檢查檔案
        probe_cmd = [
            'ffprobe', '-v', 'quiet', '-print_format', 'json', 
            '-show_streams', video_path
        ]
        
        print("正在分析檔案流...")
        probe_result = subprocess.run(probe_cmd, capture_output=True, text=True, timeout=30)
        
        if probe_result.returncode == 0:
            import json
            try:
                streams_info = json.loads(probe_result.stdout)
                video_streams = [s for s in streams_info.get('streams', []) if s.get('codec_type') == 'video']
                audio_streams = [s for s in streams_info.get('streams', []) if s.get('codec_type') == 'audio']
                
                print(f"找到 {len(video_streams)} 個視訊流，{len(audio_streams)} 個音訊流")
                
                if video_streams and audio_streams:
                    print(f"✓ 檔案已包含音訊和視訊")
                    if progress_callback:
                        progress_callback("檔案檢查完成", 80)
                    return video_path
                elif video_streams and not audio_streams:
                    print("⚠️ 檔案只包含視訊，沒有音訊")
                    print("嘗試使用 FFmpeg 添加靜音音軌...")
                    if progress_callback:
                        progress_callback("正在添加音訊軌道...", 80)
                    
                    # 建立輸出檔案路徑
                    video_dir = os.path.dirname(video_path)
                    video_name = os.path.splitext(os.path.basename(video_path))[0]
                    merged_path = os.path.join(video_dir, f"{video_name}_with_audio.mp4")
                    
                    # 使用 FFmpeg 添加靜音音軌
                    merge_cmd = [
                        'ffmpeg', '-i', video_path, '-f', 'lavfi', '-i', 'anullsrc=channel_layout=stereo:sample_rate=44100',
                        '-c:v', 'copy', '-c:a', 'aac', '-shortest', '-y', merged_path
                    ]
                    
                    print("正在添加音訊軌道...")
                    print(f"FFmpeg 命令: {' '.join(merge_cmd)}")
                    
                    # 增加更嚴格的超時控制
                    try:
                        merge_result = subprocess.run(merge_cmd, capture_output=True, text=True, timeout=60)
                        
                        if merge_result.returncode == 0:
                            print(f"✓ 成功添加音訊軌道：{merged_path}")
                            if progress_callback:
                                progress_callback("音訊軌道添加完成", 85)
                            return merged_path
                        else:
                            print(f"⚠️ 添加音訊失敗：{merge_result.stderr}")
                            if progress_callback:
                                progress_callback("音訊添加失敗，使用原始檔案", 80)
                            return video_path
                            
                    except subprocess.TimeoutExpired:
                        print("⚠️ FFmpeg 合併超時，使用原始檔案")
                        if progress_callback:
                            progress_callback("FFmpeg 合併超時", 80)
                        return video_path
                    except Exception as merge_error:
                        print(f"⚠️ FFmpeg 合併時發生錯誤：{str(merge_error)}")
                        if progress_callback:
                            progress_callback(f"FFmpeg 合併錯誤: {str(merge_error)}", 80)
                        return video_path
                else:
                    print("⚠️ 警告：檔案格式異常")
                    if progress_callback:
                        progress_callback("檔案格式異常", 80)
                    return video_path
            except json.JSONDecodeError:
                print("⚠️ 無法解析檔案資訊")
                if progress_callback:
                    progress_callback("無法解析檔案資訊", 80)
                return video_path
        else:
            print("⚠️ 無法檢查檔案")
            if progress_callback:
                progress_callback("無法檢查檔案", 80)
            return video_path
            
    except subprocess.TimeoutExpired:
        print("⚠️ 檔案檢查超時，跳過檢查")
        if progress_callback:
            progress_callback("檔案檢查超時", 80)
        return video_path
    except Exception as e:
        print(f"⚠️ 檢查檔案時發生錯誤: {str(e)}")
        if progress_callback:
            progress_callback(f"檢查檔案錯誤: {str(e)}", 80)
        return video_path

def try_download_with_format(url, output_path, format_spec):
    """
    使用指定格式嘗試下載影片
    
    Args:
        url (str): YouTube 網址
        output_path (str): 輸出資料夾路徑
        format_spec (str): 格式規格
    
    Returns:
        tuple: (成功與否, 影片資訊, 錯誤訊息)
    """
    try:
        ydl_opts = {
            'format': format_spec,
            'outtmpl': os.path.join(output_path, '%(title)s.%(ext)s'),
            'writesubtitles': False,
            'writeautomaticsub': False,
            'quiet': False,
            'no_warnings': False,
            'ignoreerrors': True,
            'no_check_certificate': True,
            'nocheckcertificate': True,
            'prefer_ffmpeg': True,
            'merge_output_format': 'mp4',
            'postprocessors': [{
                'key': 'FFmpegVideoConvertor',
                'preferedformat': 'mp4'
            }],
            'keepvideo': True,
            'noplaylist': True,
            'extractor_retries': 3,
            'fragment_retries': 3,
            'skip_unavailable_fragments': True,
            'ignore_no_formats_error': True,
            'allow_unplayable_formats': True
        }
        
        print(f"嘗試使用格式: {format_spec}")
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            info = ydl.extract_info(url, download=True)
            if info:
                return True, info, None
            else:
                return False, None, "無法獲取影片資訊"
                
    except Exception as e:
        return False, None, str(e)

def list_available_formats(url):
    """
    列出指定 YouTube 影片的可用格式
    
    Args:
        url (str): YouTube 網址
    
    Returns:
        list: 可用格式列表
    """
    try:
        ydl_opts = {
            'quiet': False,
            'no_warnings': False,
            'ignoreerrors': True,
            'no_check_certificate': True,
            'nocheckcertificate': True
        }
        
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            print(f"正在獲取影片格式資訊: {url}")
            info = ydl.extract_info(url, download=False)
            
            if not info:
                print("無法獲取影片資訊")
                return []
            
            formats = info.get('formats', [])
            if not formats:
                print("沒有找到可用格式")
                return []
            
            print(f"找到 {len(formats)} 個可用格式:")
            for i, fmt in enumerate(formats[:10]):  # 只顯示前10個
                if fmt:
                    format_id = fmt.get('format_id', 'N/A')
                    ext = fmt.get('ext', 'N/A')
                    resolution = fmt.get('resolution', 'N/A')
                    filesize = fmt.get('filesize', 'N/A')
                    print(f"  {i+1}. ID: {format_id}, 格式: {ext}, 解析度: {resolution}, 大小: {filesize}")
            
            return formats
            
    except Exception as e:
        print(f"獲取格式資訊失敗: {str(e)}")
        return []

def test_dependencies():
    """
    測試 ffmpeg、yt-dlp 和 whisper 是否已正確安裝
    
    Returns:
        dict: 包含測試結果的字典
    """
    results = {
        'ffmpeg': {'installed': False, 'version': None, 'error': None},
        'yt_dlp': {'installed': False, 'version': None, 'error': None},
        'whisper': {'installed': False, 'version': None, 'error': None},
        'googletrans': {'installed': False, 'version': None, 'error': None}
    }
    
    # 測試 ffmpeg
    try:
        result = subprocess.run(['ffmpeg', '-version'], 
                              capture_output=True, text=True, timeout=10)
        if result.returncode == 0:
            # 提取版本號
            if result.stdout and result.stdout.strip():
                try:
                    version_line = result.stdout.split('\n')[0]
                    if version_line and 'ffmpeg version' in version_line:
                        version_parts = version_line.split(' ')
                        if len(version_parts) > 2:
                            version = version_parts[2]
                        else:
                            version = "版本格式異常"
                    else:
                        version = "版本資訊格式異常"
                except (IndexError, AttributeError):
                    version = "版本解析失敗"
            else:
                version = "版本資訊為空"
            results['ffmpeg']['installed'] = True
            results['ffmpeg']['version'] = version
        else:
            results['ffmpeg']['error'] = f"ffmpeg 執行失敗: {result.stderr}"
    except FileNotFoundError:
        results['ffmpeg']['error'] = "找不到 ffmpeg 命令，請確認已安裝 ffmpeg"
    except subprocess.TimeoutExpired:
        results['ffmpeg']['error'] = "ffmpeg 執行超時"
    except Exception as e:
        results['ffmpeg']['error'] = f"測試 ffmpeg 時發生錯誤: {str(e)}"
    
    # 測試 yt-dlp
    try:
        import yt_dlp
        results['yt_dlp']['installed'] = True
        try:
            results['yt_dlp']['version'] = yt_dlp.version.__version__
        except AttributeError:
            results['yt_dlp']['version'] = "版本未知"
    except ImportError:
        results['yt_dlp']['error'] = "找不到 yt-dlp 模組，請執行: pip install yt-dlp"
    except Exception as e:
        results['yt_dlp']['error'] = f"測試 yt-dlp 時發生錯誤: {str(e)}"
    
    # 測試 whisper
    try:
        import whisper
        results['whisper']['installed'] = True
        try:
            results['whisper']['version'] = whisper.__version__
        except AttributeError:
            results['whisper']['version'] = "版本未知"
    except ImportError:
        results['whisper']['error'] = "找不到 whisper 模組，請執行: pip install openai-whisper"
    except Exception as e:
        results['whisper']['error'] = f"測試 whisper 時發生錯誤: {str(e)}"
    
    # 測試 googletrans
    try:
        import googletrans
        results['googletrans']['installed'] = True
        try:
            results['googletrans']['version'] = googletrans.__version__
        except AttributeError:
            results['googletrans']['version'] = "版本未知"
    except ImportError:
        results['googletrans']['error'] = "找不到 googletrans 模組，請執行: pip install googletrans==4.0.0rc1"
    except Exception as e:
        results['googletrans']['error'] = f"測試 googletrans 時發生錯誤: {str(e)}"
    
    return results

def print_dependency_status():
    """
    列印依賴項狀態並提供安裝建議
    """
    print("=== 依賴項測試 ===")
    results = test_dependencies()
    
    all_installed = True
    
    # 檢查 ffmpeg
    if results['ffmpeg']['installed']:
        print(f"✓ ffmpeg 已安裝 (版本: {results['ffmpeg']['version']})")
    else:
        print(f"✗ ffmpeg 未安裝或無法執行")
        print(f"  錯誤: {results['ffmpeg']['error']}")
        print("  安裝建議:")
        print("    Windows: 下載 https://ffmpeg.org/download.html 並加入 PATH")
        print("    macOS: brew install ffmpeg")
        print("    Linux: sudo apt install ffmpeg\n")
        all_installed = False
    
    # 檢查 yt-dlp
    if results['yt_dlp']['installed']:
        print(f"✓ yt-dlp 已安裝 (版本: {results['yt_dlp']['version']})")
    else:
        print(f"✗ yt-dlp 未安裝")
        print(f"  錯誤: {results['yt_dlp']['error']}")
        print("  安裝建議: pip install yt-dlp\n")
        all_installed = False
    
    # 檢查 whisper
    if results['whisper']['installed']:
        print(f"✓ whisper 已安裝 (版本: {results['whisper']['version']})")
    else:
        print(f"✗ whisper 未安裝")
        print(f"  錯誤: {results['whisper']['error']}")
        print("  安裝建議: pip install openai-whisper\n")
        all_installed = False
    
    # 檢查 googletrans
    if results['googletrans']['installed']:
        print(f"✓ googletrans 已安裝 (版本: {results['googletrans']['version']})")
    else:
        print(f"✗ googletrans 未安裝")
        print(f"  錯誤: {results['googletrans']['error']}")
        print("  安裝建議: pip install googletrans==4.0.0rc1\n")
        all_installed = False
    
    if all_installed:
        print("✓ 所有依賴項都已正確安裝！")
    else:
        print("✗ 部分依賴項未安裝，請先安裝缺少的套件")
    
    print("=" * 40)
    return all_installed

def download_video_audio(url, start_time, end_time, output_path, preferred_format="自動選擇", progress_callback=None, skip_audio_merge=False, skip_trimming=False):
    """
    使用 yt-dlp 下載影片並使用 ffmpeg 裁切時間範圍
    
    Args:
        url (str): YouTube 網址
        start_time (str): 起始時間 (HH:MM:SS)
        end_time (str): 結束時間 (HH:MM:SS)，None 或空白代表整部下載
        output_path (str): 輸出資料夾路徑
        preferred_format (str): 偏好的影片格式
        progress_callback (function): 進度回調函數
        skip_audio_merge (bool): 是否跳過音視訊合併
        skip_trimming (bool): 是否跳過時間裁切
    
    Returns:
        str: 最終影片的路徑
    """
    try:
        # 確保輸出資料夾存在
        Path(output_path).mkdir(parents=True, exist_ok=True)
        
        # 根據偏好格式設定 yt-dlp 選項
        if preferred_format == "mp4":
            format_spec = 'best[ext=mp4]/best'
        elif preferred_format == "webm":
            format_spec = 'best[ext=webm]/best'
        elif preferred_format == "mkv":
            format_spec = 'best[ext=mkv]/best'
        elif preferred_format == "任何格式":
            format_spec = 'best'
        else:  # 自動選擇 - 優先使用已合併的格式
            format_spec = 'best[ext=mp4]/best[ext=webm]/best'
        
        # 設定 yt-dlp 選項
        ydl_opts = {
            'format': format_spec,
            'outtmpl': os.path.join(output_path, '%(title)s.%(ext)s'),
            'writesubtitles': False,  # 不下載字幕
            'writeautomaticsub': False,  # 不下載自動字幕
            'quiet': False,  # 改為 False 以顯示更多資訊
            'no_warnings': False,  # 改為 False 以顯示警告
            'ignoreerrors': True,  # 忽略部分錯誤
            'no_check_certificate': True,  # 忽略憑證檢查
            'extract_flat': False,  # 完整提取資訊
            'nocheckcertificate': True,  # 忽略憑證檢查（相容性）
            'prefer_ffmpeg': True,  # 偏好使用 ffmpeg
            'merge_output_format': 'mp4',  # 合併輸出格式
            'postprocessors': [{
                'key': 'FFmpegVideoConvertor',
                'preferedformat': 'mp4'
            }],
            'keepvideo': False,  # 不保留原始分離檔案
            'noplaylist': True,  # 不下載播放列表
            'extractor_retries': 3,  # 重試次數
            'fragment_retries': 3,  # 片段重試次數
            'skip_unavailable_fragments': True,  # 跳過不可用片段
            'ignore_no_formats_error': True,  # 忽略無格式錯誤
            'allow_unplayable_formats': True,  # 允許不可播放格式
            'audioformat': 'mp3',  # 音訊格式
            'audioquality': '0'  # 最佳音訊品質
        }
        
        # 下載影片
        print(f"正在下載影片: {url}")
        if progress_callback:
            progress_callback("正在下載影片...", 0)
        
        # 定義多個格式選項來嘗試（優先使用已合併的格式）
        format_options = [
            format_spec,  # 原始選擇的格式
            'best[ext=mp4]',  # 最佳 MP4 格式（已合併）
            'best[ext=webm]',  # 最佳 WebM 格式（已合併）
            'best',  # 最佳品質（已合併）
            '22',  # 720p MP4（已合併）
            '18',  # 360p MP4（已合併）
            '135',  # 480p（已合併）
            '133',  # 240p（已合併）
            'worst',  # 最差品質（通常最相容且已合併）
            'best[height<=720]',  # 720p以下（已合併）
            'best[height<=480]',  # 480p以下（已合併）
            'bestvideo+bestaudio/best'  # 最後才嘗試分離音視訊
        ]
        
        info = None
        last_error = None
        downloaded_file = None
        
        for i, format_option in enumerate(format_options):
            try:
                print(f"嘗試格式選項 {i+1}/{len(format_options)}: {format_option}")
                if progress_callback:
                    progress_callback(f"嘗試格式 {format_option}...", (i / len(format_options)) * 30)
                
                ydl_opts['format'] = format_option
                
                # 添加進度回調和超時控制
                def progress_hook(d):
                    if d.get('status') == 'downloading':
                        downloaded = d.get('downloaded_bytes', 0)
                        total = d.get('total_bytes') or d.get('total_bytes_estimate', 0)
                        if total > 0:
                            percent = (downloaded / total) * 100
                            speed = d.get('speed', 0)
                            eta = d.get('eta', 0)
                            if progress_callback:
                                progress_callback(f"下載中... {percent:.1f}% ({downloaded}/{total} bytes)", 30 + (percent * 0.4))
                            print(f"下載進度: {percent:.1f}% - {downloaded}/{total} bytes - 速度: {speed} bytes/s - ETA: {eta}s")
                    elif d.get('status') == 'finished':
                        if progress_callback:
                            progress_callback("下載完成，正在處理...", 70)
                        print("下載完成，正在處理...")
                
                ydl_opts['progress_hooks'] = [progress_hook]
                
                with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                    print(f"正在獲取影片資訊...")
                    if progress_callback:
                        progress_callback("正在獲取影片資訊...", 30)
                    
                    # 先嘗試獲取影片資訊（帶超時）
                    try:
                        info = ydl.extract_info(url, download=False)
                        if not info:
                            print(f"格式 {format_option} 無法獲取影片資訊")
                            continue
                        
                        # 檢查可用格式
                        formats = info.get('formats', [])
                        if formats:
                            print(f"可用格式數量: {len(formats)}")
                            # 顯示前幾個可用格式
                            for j, fmt in enumerate(formats[:5]):
                                print(f"  格式 {j+1}: {fmt.get('format_id', 'N/A')} - {fmt.get('ext', 'N/A')} - {fmt.get('height', 'N/A')}p")
                        
                        print(f"正在下載影片...")
                        if progress_callback:
                            progress_callback("正在下載影片...", 30)
                        
                        # 下載影片（帶超時）
                        info = ydl.extract_info(url, download=True)
                        if info:
                            print(f"✓ 使用格式 {format_option} 下載成功！")
                            if progress_callback:
                                progress_callback("影片下載成功！", 70)
                            
                            # 找到下載的檔案
                            video_title = info.get('title', 'video')
                            video_ext = info.get('ext', 'mp4')
                            downloaded_file = os.path.join(output_path, f"{video_title}.{video_ext}")
                            
                            # 如果檔案不存在，嘗試尋找類似的檔案名
                            if not os.path.exists(downloaded_file):
                                for file in os.listdir(output_path):
                                    if file.endswith(video_ext) and video_title.lower() in file.lower():
                                        downloaded_file = os.path.join(output_path, file)
                                        break
                            
                            if os.path.exists(downloaded_file):
                                print(f"找到下載的檔案: {downloaded_file}")
                                break
                            else:
                                print(f"格式 {format_option} 下載後找不到檔案")
                                continue
                        else:
                            print(f"格式 {format_option} 下載後無法獲取影片資訊")
                            
                    except Exception as e:
                        if "timeout" in str(e).lower() or "timed out" in str(e).lower():
                            print(f"格式 {format_option} 超時，跳過")
                            continue
                        else:
                            print(f"格式 {format_option} 發生錯誤: {str(e)}")
                            last_error = str(e)
                            continue
                            
            except Exception as e:
                last_error = str(e)
                print(f"格式 {format_option} 失敗: {str(e)}")
                continue
        
        if not info or not downloaded_file:
            print("所有格式選項都失敗，嘗試使用簡化下載...")
            if progress_callback:
                progress_callback("嘗試簡化下載...", 60)
            
            # 最後的備用方案：使用最簡單的設定
            try:
                simple_opts = {
                    'format': 'worst',  # 使用最差的格式，通常最相容
                    'outtmpl': os.path.join(output_path, '%(title)s.%(ext)s'),
                    'quiet': False,
                    'no_warnings': False,
                    'ignoreerrors': True,
                    'nocheckcertificate': True,
                    'prefer_ffmpeg': True,
                    'merge_output_format': 'mp4'
                }
                
                print("使用簡化設定下載...")
                with yt_dlp.YoutubeDL(simple_opts) as ydl:
                    info = ydl.extract_info(url, download=True)
                    if info:
                        print("✓ 簡化下載成功！")
                        if progress_callback:
                            progress_callback("簡化下載成功！", 70)
                        
                        # 找到下載的檔案
                        video_title = info.get('title', 'video')
                        video_ext = info.get('ext', 'mp4')
                        downloaded_file = os.path.join(output_path, f"{video_title}.{video_ext}")
                        
                        # 如果檔案不存在，嘗試尋找類似的檔案名
                        if not os.path.exists(downloaded_file):
                            for file in os.listdir(output_path):
                                if file.endswith(video_ext) and video_title.lower() in file.lower():
                                    downloaded_file = os.path.join(output_path, file)
                                    break
                        
                        if not os.path.exists(downloaded_file):
                            raise FileNotFoundError(f"簡化下載後找不到檔案: {downloaded_file}")
                    else:
                        raise RuntimeError("簡化下載也失敗")
                        
            except Exception as simple_error:
                raise RuntimeError(f"所有下載方法都失敗。主要錯誤: {last_error}, 簡化錯誤: {str(simple_error)}")
        
        print(f"✓ 影片下載完成！")
        if progress_callback:
            progress_callback("影片下載完成！", 70)
        
        # 檢查檔案是否存在
        if not os.path.exists(downloaded_file):
            raise FileNotFoundError(f"找不到下載的影片檔案: {downloaded_file}")
        
        print(f"影片下載完成: {downloaded_file}")
        
        # 檢查並確保檔案包含音訊（如果沒有跳過）
        if not skip_audio_merge:
            if progress_callback:
                progress_callback("檢查音視訊...", 80)
            final_video_file = check_and_merge_video(downloaded_file, progress_callback)
        else:
            final_video_file = downloaded_file
        
        # 如果選擇跳過裁切，直接回傳檔案
        if skip_trimming:
            print("使用者選擇跳過時間裁切，直接使用下載的檔案")
            if progress_callback:
                progress_callback("跳過時間裁切", 100)
            return final_video_file
        
        # 如果沒有指定時間範圍或時間為空白，直接回傳最終檔案
        if not start_time and not end_time:
            if progress_callback:
                progress_callback("處理完成！", 100)
            return final_video_file
        
        # 驗證時間格式
        def validate_time_format(time_str):
            """驗證時間格式是否正確 (HH:MM:SS)"""
            if not time_str:
                return False
            try:
                parts = time_str.split(':')
                if len(parts) != 3:
                    return False
                hours, minutes, seconds = map(int, parts)
                return 0 <= hours <= 23 and 0 <= minutes <= 59 and 0 <= seconds <= 59
            except ValueError:
                return False
        
        # 檢查時間格式
        if start_time and not validate_time_format(start_time):
            print(f"⚠️ 起始時間格式錯誤: {start_time}，使用預設值 00:00:00")
            start_time = "00:00:00"
        
        if end_time and not validate_time_format(end_time):
            print(f"⚠️ 結束時間格式錯誤: {end_time}，跳過時間裁切")
            if progress_callback:
                progress_callback("時間格式錯誤，跳過裁切", 100)
            return final_video_file
        
        # 準備 ffmpeg 命令進行裁切
        video_title = os.path.splitext(os.path.basename(final_video_file))[0]
        output_file = os.path.join(output_path, f"{video_title}_trimmed.mp4")
        
        # 建立 ffmpeg 命令（改進版本）
        ffmpeg_cmd = [
            'ffmpeg',
            '-i', final_video_file,
            '-c:v', 'copy',  # 複製視訊編碼
            '-c:a', 'copy',  # 複製音訊編碼
            '-avoid_negative_ts', 'make_zero',
            '-y'  # 覆蓋輸出檔案
        ]
        
        # 添加時間範圍參數（改進的順序）
        if start_time:
            ffmpeg_cmd.extend(['-ss', start_time])
        if end_time:
            ffmpeg_cmd.extend(['-to', end_time])
        
        ffmpeg_cmd.append(output_file)
        
        print(f"正在裁切影片: {start_time or '開始'} ~ {end_time or '結束'}")
        print(f"ffmpeg 命令: {' '.join(ffmpeg_cmd)}")
        
        if progress_callback:
            progress_callback("正在裁切影片...", 85)
        
        # 執行 ffmpeg 命令（改進的超時控制和錯誤處理）
        try:
            print("開始執行 FFmpeg 裁切...")
            result = subprocess.run(ffmpeg_cmd, capture_output=True, text=True, timeout=180)  # 3分鐘超時
            
            if result.returncode != 0:
                print(f"FFmpeg 裁切失敗，錯誤代碼: {result.returncode}")
                print(f"FFmpeg 錯誤輸出: {result.stderr}")
                print(f"FFmpeg 標準輸出: {result.stdout}")
                
                # 嘗試使用不同的裁切方法
                print("嘗試使用不同的裁切方法...")
                if progress_callback:
                    progress_callback("嘗試替代裁切方法...", 87)
                
                # 方法2：使用 seek 和 duration
                if start_time and end_time:
                    try:
                        # 計算持續時間
                        def time_to_seconds(time_str):
                            h, m, s = map(int, time_str.split(':'))
                            return h * 3600 + m * 60 + s
                        
                        start_seconds = time_to_seconds(start_time)
                        end_seconds = time_to_seconds(end_time)
                        duration = end_seconds - start_seconds
                        
                        if duration > 0:
                            alt_cmd = [
                                'ffmpeg',
                                '-ss', start_time,
                                '-i', final_video_file,
                                '-t', str(duration),
                                '-c:v', 'copy',
                                '-c:a', 'copy',
                                '-avoid_negative_ts', 'make_zero',
                                '-y',
                                output_file
                            ]
                            
                            print(f"替代裁切命令: {' '.join(alt_cmd)}")
                            alt_result = subprocess.run(alt_cmd, capture_output=True, text=True, timeout=180)
                            
                            if alt_result.returncode == 0:
                                print(f"✓ 替代裁切方法成功: {output_file}")
                                if progress_callback:
                                    progress_callback("替代裁切成功！", 100)
                                return output_file
                            else:
                                print(f"替代裁切方法也失敗: {alt_result.stderr}")
                        else:
                            print("時間範圍無效，持續時間 <= 0")
                    except Exception as alt_error:
                        print(f"替代裁切方法發生錯誤: {str(alt_error)}")
                
                # 如果所有裁切方法都失敗，回傳原始檔案
                print("⚠️ 所有裁切方法都失敗，使用原始檔案")
                if progress_callback:
                    progress_callback("裁切失敗，使用原始檔案", 90)
                return final_video_file
            
            print(f"✓ 影片裁切完成: {output_file}")
            if progress_callback:
                progress_callback("影片裁切完成！", 100)
            
            # 驗證裁切後的檔案
            if os.path.exists(output_file) and os.path.getsize(output_file) > 0:
                print(f"✓ 裁切檔案驗證成功: {output_file}")
                return output_file
            else:
                print("⚠️ 裁切檔案驗證失敗，使用原始檔案")
                return final_video_file
            
        except subprocess.TimeoutExpired:
            print("⚠️ FFmpeg 裁切超時，嘗試使用原始檔案")
            if progress_callback:
                progress_callback("裁切超時，使用原始檔案", 90)
            
            # 如果裁切超時，回傳原始檔案
            return final_video_file
            
        except Exception as ffmpeg_error:
            print(f"⚠️ FFmpeg 裁切時發生錯誤：{str(ffmpeg_error)}")
            if progress_callback:
                progress_callback(f"裁切錯誤：{str(ffmpeg_error)}", 90)
            
            # 如果裁切失敗，回傳原始檔案
            return final_video_file
        
    except Exception as e:
        print(f"下載或裁切過程中發生錯誤: {str(e)}")
        if progress_callback:
            progress_callback(f"錯誤: {str(e)}", 0)
        raise

class YouTubeSubtitleTool:
    def __init__(self, root):
        self.root = root
        self.root.title("YouTube 繁體字幕輔助學習工具")
        self.root.geometry("700x600")  # 增加高度以容納進度條
        
        # 建立主框架
        main_frame = ttk.Frame(root, padding="10")
        main_frame.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
        
        # 設定網格權重
        root.columnconfigure(0, weight=1)
        root.rowconfigure(0, weight=1)
        main_frame.columnconfigure(1, weight=1)
        
        # 變數
        self.youtube_url = tk.StringVar()
        self.start_time = tk.StringVar(value="00:00:00")
        self.end_time = tk.StringVar(value="00:01:00")
        self.speech_language = tk.StringVar(value="en")  # 預設為英文，這樣會觸發字幕轉錄
        self.translate_language = tk.StringVar(value="繁體中文")
        self.subtitle_format = tk.StringVar(value=".srt")
        self.video_format = tk.StringVar(value="自動選擇")
        self.extract_words = tk.BooleanVar()
        self.show_examples = tk.BooleanVar()
        self.skip_audio_merge = tk.BooleanVar(value=False)  # 新增：跳過音視訊合併
        self.skip_trimming = tk.BooleanVar(value=False)  # 新增：跳過時間裁切
        
        # 進度相關變數
        self.progress_var = tk.DoubleVar()
        self.progress_text = tk.StringVar(value="準備就緒")
        
        # 建立 UI 元件
        self.create_widgets(main_frame)
        
    def create_widgets(self, parent):
        row = 0
        
        # 1. YouTube 網址輸入欄位
        ttk.Label(parent, text="YouTube 網址:").grid(row=row, column=0, sticky=tk.W, pady=5)
        ttk.Entry(parent, textvariable=self.youtube_url, width=50).grid(row=row, column=1, sticky=(tk.W, tk.E), pady=5, padx=(10, 0))
        row += 1
        
        # 2. 起始時間輸入欄位
        ttk.Label(parent, text="起始時間 (HH:MM:SS):").grid(row=row, column=0, sticky=tk.W, pady=5)
        ttk.Entry(parent, textvariable=self.start_time, width=20).grid(row=row, column=1, sticky=tk.W, pady=5, padx=(10, 0))
        row += 1
        
        # 3. 結束時間輸入欄位
        ttk.Label(parent, text="結束時間 (HH:MM:SS):").grid(row=row, column=0, sticky=tk.W, pady=5)
        ttk.Entry(parent, textvariable=self.end_time, width=20).grid(row=row, column=1, sticky=tk.W, pady=5, padx=(10, 0))
        row += 1
        
        # 4. 語音辨識語言選擇
        ttk.Label(parent, text="語音辨識語言:").grid(row=row, column=0, sticky=tk.W, pady=5)
        speech_combo = ttk.Combobox(parent, textvariable=self.speech_language, width=15, state="readonly")
        speech_combo['values'] = ('auto', 'zh-TW', 'zh-CN', 'en', 'ja', 'ko', 'es', 'fr', 'de')
        speech_combo.grid(row=row, column=1, sticky=tk.W, pady=5, padx=(10, 0))
        # 重要提醒 - 放在下拉框旁邊
        ttk.Label(parent, text="⚠️ 選擇 'auto' 不會生成字幕", 
                 font=("", 8), foreground="red").grid(row=row, column=2, sticky=tk.W, pady=5, padx=(10, 0))
        row += 1
        
        # 5. 翻譯語言選擇
        ttk.Label(parent, text="翻譯語言:").grid(row=row, column=0, sticky=tk.W, pady=5)
        translate_combo = ttk.Combobox(parent, textvariable=self.translate_language, width=15, state="readonly")
        translate_combo['values'] = ('繁體中文', '簡體中文', 'English', '日本語', '한국어', 'Español', 'Français', 'Deutsch')
        translate_combo.grid(row=row, column=1, sticky=tk.W, pady=5, padx=(10, 0))
        # 重要提醒 - 放在下拉框旁邊
        ttk.Label(parent, text="⚠️ 選擇「繁體中文」會自動翻譯字幕", 
                 font=("", 8), foreground="blue").grid(row=row, column=2, sticky=tk.W, pady=5, padx=(10, 0))
        row += 1
        
        # 6. 字幕格式選擇
        ttk.Label(parent, text="字幕格式:").grid(row=row, column=0, sticky=tk.W, pady=5)
        subtitle_combo = ttk.Combobox(parent, textvariable=self.subtitle_format, width=15, state="readonly")
        subtitle_combo['values'] = ('.srt', '.vtt', '.ass')
        subtitle_combo.grid(row=row, column=1, sticky=tk.W, pady=5, padx=(10, 0))
        row += 1
        
        # 7. 影片格式選擇
        ttk.Label(parent, text="影片格式:").grid(row=row, column=0, sticky=tk.W, pady=5)
        video_combo = ttk.Combobox(parent, textvariable=self.video_format, width=15, state="readonly")
        video_combo['values'] = ('自動選擇', 'mp4', 'webm', 'mkv', '任何格式')
        video_combo.grid(row=row, column=1, sticky=tk.W, pady=5, padx=(10, 0))
        row += 1
        
        # 8. Checkbox 選項
        checkbox_frame = ttk.Frame(parent)
        checkbox_frame.grid(row=row, column=0, columnspan=2, sticky=tk.W, pady=10)
        
        # 建立選項字典以簡化重複程式碼
        checkboxes = [
            ("擷取生字", self.extract_words),
            ("顯示例句", self.show_examples),
            ("跳過音視訊合併", self.skip_audio_merge),
            ("跳過時間裁切", self.skip_trimming)
        ]
        
        for text, variable in checkboxes:
            ttk.Checkbutton(checkbox_frame, text=text, variable=variable).pack(side=tk.LEFT, padx=(0, 20))
        
        row += 1
        
        # 9. 進度顯示區域
        progress_frame = ttk.LabelFrame(parent, text="進度", padding="10")
        progress_frame.grid(row=row, column=0, columnspan=2, sticky=(tk.W, tk.E), pady=10)
        progress_frame.columnconfigure(0, weight=1)
        
        # 進度標籤
        self.progress_label = ttk.Label(progress_frame, textvariable=self.progress_text, font=("", 10))
        self.progress_label.grid(row=0, column=0, sticky=(tk.W, tk.E), pady=(0, 5))
        
        # 進度條
        self.progress_bar = ttk.Progressbar(progress_frame, variable=self.progress_var, maximum=100, length=400)
        self.progress_bar.grid(row=1, column=0, sticky=(tk.W, tk.E), pady=(0, 5))
        
        # 百分比標籤
        self.percentage_label = ttk.Label(progress_frame, text="0%", font=("", 9))
        self.percentage_label.grid(row=2, column=0, sticky=tk.W)
        
        row += 1
        
        # 10. 按鈕框架
        button_frame = ttk.Frame(parent)
        button_frame.grid(row=row, column=0, columnspan=2, pady=20)
        
        # 建立按鈕字典以簡化重複程式碼
        buttons = [
            ("測試依賴項", self.test_dependencies_action, None),
            ("測試格式", self.test_format_action, None),
            ("測試裁切", self.test_trimming_action, None),
            ("下載", self.download_action, "Accent.TButton")
        ]
        
        for text, command, style in buttons:
            if text == "下載":
                self.download_button = ttk.Button(button_frame, text=text, command=command, style=style)
                self.download_button.pack(side=tk.LEFT)
            else:
                ttk.Button(button_frame, text=text, command=command).pack(side=tk.LEFT, padx=(0, 10))
        
    def update_progress(self, text, percentage):
        """更新進度顯示"""
        self.progress_text.set(text)
        self.progress_var.set(percentage)
        self.percentage_label.config(text=f"{percentage:.1f}%")
        
        # 強制更新 GUI
        self.root.update_idletasks()
        self.root.update()
    
    def show_error_dialog(self, title, message, error_type="error"):
        """顯示錯誤對話框"""
        if error_type == "error":
            messagebox.showerror(title, message)
        elif error_type == "warning":
            messagebox.showwarning(title, message)
        else:
            messagebox.showinfo(title, message)
        
    def download_action(self):
        """下載按鈕的動作 - 使用 yt-dlp 下載影片"""
        url = self.youtube_url.get().strip()
        start_time = self.start_time.get().strip()
        end_time = self.end_time.get().strip()
        
        if not url:
            messagebox.showerror("錯誤", "請輸入 YouTube 網址")
            return
        
        # 禁用下載按鈕，防止重複點擊
        self.download_button.config(state="disabled")
        
        try:
            # 重置進度
            self.update_progress("準備下載...", 0)
            
            # 設定輸出資料夾
            output_path = os.path.join(os.getcwd(), "downloads")
            
            # 使用 download_video_audio 函式下載影片，傳入進度回調
            video_path = download_video_audio(
                url, start_time, end_time, output_path, 
                self.video_format.get(), 
                self.update_progress,
                self.skip_audio_merge.get(),
                self.skip_trimming.get()
            )
            
            # 如果選擇了語音辨識，則進行字幕轉錄
            if self.speech_language.get() != "auto":
                self.update_progress("開始字幕轉錄...", 90)
                print("=== 開始字幕轉錄 ===")
                try:
                    subtitle_path = transcribe_audio_to_srt(video_path, self.speech_language.get(), self.update_progress)
                    print(f"字幕檔案: {subtitle_path}")
                    
                    # 如果選擇了翻譯語言為繁體中文，則進行翻譯
                    if self.translate_language.get() == "繁體中文":
                        self.update_progress("開始字幕翻譯...", 95)
                        print("=== 開始字幕翻譯 ===")
                        try:
                            # 建立雙語字幕檔案路徑（只生成一個檔案）
                            subtitle_path_obj = Path(subtitle_path)
                            bilingual_path = subtitle_path_obj.parent / f"{subtitle_path_obj.stem}_bilingual.srt"
                            
                            # 直接生成雙語字幕檔案
                            try:
                                translate_srt_with_google_translate(subtitle_path, str(bilingual_path), bilingual=True, progress_callback=self.update_progress)
                                print(f"雙語字幕檔案: {bilingual_path}")
                                # 將雙語字幕路徑設為主要字幕路徑
                                subtitle_path = str(bilingual_path)
                            except Exception as google_error:
                                print(f"Google Translate 失敗，使用簡單翻譯: {str(google_error)}")
                                # 如果 Google Translate 失敗，使用簡單翻譯生成雙語字幕
                                translate_srt_with_simple_translation(subtitle_path, str(bilingual_path), bilingual=True, progress_callback=self.update_progress)
                                print(f"簡單翻譯雙語字幕完成: {bilingual_path}")
                                subtitle_path = str(bilingual_path)
                            
                        except Exception as e:
                            print(f"字幕翻譯失敗: {str(e)}")
                    
                    # 嘗試將字幕燒錄到影片下方
                    try:
                        burned_video = burn_subtitles_bottom(video_path, subtitle_path, progress_callback=self.update_progress)
                        if burned_video and os.path.exists(burned_video):
                            video_path = burned_video
                    except Exception as burn_err:
                        print(f"燒錄字幕失敗，略過：{str(burn_err)}")
                            
                except Exception as e:
                    print(f"字幕轉錄失敗: {str(e)}")
                    subtitle_path = None
            else:
                subtitle_path = None
            
            self.update_progress("處理完成！", 100)
            print("=== 下載完成 ===")
            print(f"影片路徑: {video_path}")
            if subtitle_path:
                print(f"字幕路徑: {subtitle_path}")
            print(f"YouTube 網址: {url}")
            print(f"起始時間: {start_time if start_time else '整部影片'}")
            print(f"結束時間: {end_time if end_time else '整部影片'}")
            print(f"語音辨識語言: {self.speech_language.get()}")
            print(f"翻譯語言: {self.translate_language.get()}")
            print(f"字幕格式: {self.subtitle_format.get()}")
            print(f"影片格式: {self.video_format.get()}")
            print(f"擷取生字: {self.extract_words.get()}")
            print(f"顯示例句: {self.show_examples.get()}")
            print(f"跳過音視訊合併: {self.skip_audio_merge.get()}")
            print(f"跳過時間裁切: {self.skip_trimming.get()}")
            print("=" * 40)
            
            success_msg = f"影片已成功下載到:\n{video_path}"
            if subtitle_path:
                success_msg += f"\n\n雙語字幕檔案:\n{subtitle_path}"
                success_msg += "\n\n字幕檔案已保存在 downloads 資料夾中，可以用影片播放器開啟觀看！"
            
            messagebox.showinfo("下載完成", success_msg)
            
        except Exception as e:
            error_msg = handle_error(e, "下載", self.update_progress, "下載失敗")
            self.show_error_dialog("下載錯誤", error_msg)
        
        finally:
            # 重新啟用下載按鈕
            self.download_button.config(state="normal")
    
    def test_dependencies_action(self):
        """測試依賴項按鈕的動作"""
        results = test_dependencies()
        
        # 建立詳細的狀態訊息
        status_msg = "=== 依賴項測試結果 ===\n\n"
        
        # ffmpeg 狀態
        if results['ffmpeg']['installed']:
            status_msg += f"✓ ffmpeg: 已安裝 (版本: {results['ffmpeg']['version']})\n"
        else:
            status_msg += f"✗ ffmpeg: 未安裝\n"
            status_msg += f"   錯誤: {results['ffmpeg']['error']}\n"
            status_msg += "   安裝建議:\n"
            status_msg += "   - Windows: 下載 https://ffmpeg.org/download.html 並加入 PATH\n"
            status_msg += "   - macOS: brew install ffmpeg\n"
            status_msg += "   - Linux: sudo apt install ffmpeg\n\n"
        
        # yt-dlp 狀態
        if results['yt_dlp']['installed']:
            status_msg += f"✓ yt-dlp: 已安裝 (版本: {results['yt_dlp']['version']})\n"
        else:
            status_msg += f"✗ yt-dlp: 未安裝\n"
            status_msg += f"   錯誤: {results['yt_dlp']['error']}\n"
            status_msg += "   安裝建議: pip install yt-dlp\n\n"
        
        # whisper 狀態
        if results['whisper']['installed']:
            status_msg += f"✓ whisper: 已安裝 (版本: {results['whisper']['version']})\n"
        else:
            status_msg += f"✗ whisper: 未安裝\n"
            status_msg += f"   錯誤: {results['whisper']['error']}\n"
            status_msg += "   安裝建議: pip install openai-whisper\n\n"
        
        # googletrans 狀態
        if results['googletrans']['installed']:
            status_msg += f"✓ googletrans: 已安裝 (版本: {results['googletrans']['version']})\n"
        else:
            status_msg += f"✗ googletrans: 未安裝\n"
            status_msg += f"   錯誤: {results['googletrans']['error']}\n"
            status_msg += "   安裝建議: pip install googletrans==4.0.0rc1\n\n"
        
        # 總結
        all_installed = results['ffmpeg']['installed'] and results['yt_dlp']['installed'] and results['whisper']['installed'] and results['googletrans']['installed']
        if all_installed:
            status_msg += "✓ 所有依賴項都已正確安裝！可以開始使用下載功能。"
            messagebox.showinfo("依賴項測試", status_msg)
        else:
            status_msg += "✗ 部分依賴項未安裝，請先安裝缺少的套件後再使用下載功能。"
            messagebox.showwarning("依賴項測試", status_msg)
    
    def test_format_action(self):
        """測試格式按鈕的動作"""
        url = self.youtube_url.get().strip()
        if not url:
            messagebox.showerror("錯誤", "請先輸入 YouTube 網址")
            return
        
        # 建立新視窗
        format_window = tk.Toplevel(self.root)
        format_window.title("測試可用格式")
        format_window.geometry("600x400")
        format_window.transient(self.root)
        format_window.grab_set()
        
        # 建立文字區域
        text_area = tk.Text(format_window, wrap=tk.WORD, font=("Consolas", 10))
        text_area.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        
        # 添加捲軸
        scrollbar = ttk.Scrollbar(format_window, orient=tk.VERTICAL, command=text_area.yview)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        text_area.config(yscrollcommand=scrollbar.set)
        
        # 顯示載入訊息
        text_area.insert(tk.END, "正在檢查可用格式...\n")
        text_area.see(tk.END)
        
        def check_formats():
            try:
                formats = list_available_formats(url)
                text_area.delete(1.0, tk.END)
                text_area.insert(tk.END, f"YouTube 網址: {url}\n")
                text_area.insert(tk.END, "=" * 50 + "\n\n")
                text_area.insert(tk.END, formats)
            except Exception as e:
                text_area.delete(1.0, tk.END)
                text_area.insert(tk.END, f"檢查格式時發生錯誤:\n{str(e)}")
        
        # 在新執行緒中執行
        threading.Thread(target=check_formats, daemon=True).start()
    
    def test_trimming_action(self):
        """測試裁切功能按鈕的動作"""
        # 檢查是否有下載的影片檔案
        downloads_dir = os.path.join(os.getcwd(), "downloads")
        if not os.path.exists(downloads_dir):
            messagebox.showerror("錯誤", "downloads 資料夾不存在，請先下載影片")
            return
        
        # 尋找 MP4 檔案
        video_files = [f for f in os.listdir(downloads_dir) if f.endswith('.mp4')]
        if not video_files:
            messagebox.showerror("錯誤", "downloads 資料夾中沒有 MP4 檔案，請先下載影片")
            return
        
        # 建立選擇視窗
        select_window = tk.Toplevel(self.root)
        select_window.title("選擇要測試裁切的影片")
        select_window.geometry("500x300")
        select_window.transient(self.root)
        select_window.grab_set()
        
        # 建立檔案選擇列表
        ttk.Label(select_window, text="選擇影片檔案:").pack(pady=10)
        
        file_var = tk.StringVar(value=video_files[0])
        file_listbox = tk.Listbox(select_window, selectmode=tk.SINGLE, height=8)
        file_listbox.pack(fill=tk.BOTH, expand=True, padx=10, pady=5)
        
        for file in video_files:
            file_listbox.insert(tk.END, file)
        
        # 綁定選擇事件
        def on_select(event):
            selection = file_listbox.curselection()
            if selection:
                file_var.set(video_files[selection[0]])
        
        file_listbox.bind('<<ListboxSelect>>', on_select)
        
        # 時間輸入
        time_frame = ttk.Frame(select_window)
        time_frame.pack(pady=10)
        
        ttk.Label(time_frame, text="起始時間:").pack(side=tk.LEFT)
        start_time_var = tk.StringVar(value="00:00:00")
        ttk.Entry(time_frame, textvariable=start_time_var, width=10).pack(side=tk.LEFT, padx=(5, 10))
        
        ttk.Label(time_frame, text="結束時間:").pack(side=tk.LEFT)
        end_time_var = tk.StringVar(value="00:00:10")
        ttk.Entry(time_frame, textvariable=end_time_var, width=10).pack(side=tk.LEFT, padx=(5, 0))
        
        # 測試按鈕
        def test_trim():
            selected_file = file_var.get()
            start_time = start_time_var.get()
            end_time = end_time_var.get()
            
            if not selected_file or not start_time or not end_time:
                messagebox.showerror("錯誤", "請選擇檔案並輸入時間")
                return
            
            # 關閉選擇視窗
            select_window.destroy()
            
            # 執行測試裁切
            video_path = os.path.join(downloads_dir, selected_file)
            output_path = os.path.join(downloads_dir, f"{os.path.splitext(selected_file)[0]}_test_trimmed.mp4")
            
            try:
                # 建立進度視窗
                progress_window = tk.Toplevel(self.root)
                progress_window.title("測試裁切進度")
                progress_window.geometry("400x150")
                progress_window.transient(self.root)
                progress_window.grab_set()
                
                ttk.Label(progress_window, text="正在測試裁切功能...").pack(pady=10)
                progress_var = tk.DoubleVar()
                progress_bar = ttk.Progressbar(progress_window, variable=progress_var, maximum=100)
                progress_bar.pack(fill=tk.X, padx=20, pady=10)
                
                def update_progress(text, percentage):
                    progress_var.set(percentage)
                    progress_window.title(f"測試裁切進度 - {percentage:.0f}%")
                
                # 在新執行緒中執行裁切測試
                def run_trim_test():
                    try:
                        # 使用 FFmpeg 進行裁切測試
                        ffmpeg_cmd = [
                            'ffmpeg',
                            '-ss', start_time,
                            '-i', video_path,
                            '-t', '10',  # 裁切 10 秒
                            '-c:v', 'copy',
                            '-c:a', 'copy',
                            '-y',
                            output_path
                        ]
                        
                        print(f"測試裁切命令: {' '.join(ffmpeg_cmd)}")
                        result = subprocess.run(ffmpeg_cmd, capture_output=True, text=True, timeout=60)
                        
                        if result.returncode == 0:
                            messagebox.showinfo("測試成功", f"裁切測試成功！\n輸出檔案: {output_path}")
                        else:
                            messagebox.showerror("測試失敗", f"裁切測試失敗:\n{result.stderr}")
                        
                    except Exception as e:
                        messagebox.showerror("測試錯誤", f"裁切測試時發生錯誤:\n{str(e)}")
                    finally:
                        progress_window.destroy()
                
                threading.Thread(target=run_trim_test, daemon=True).start()
                
            except Exception as e:
                messagebox.showerror("錯誤", f"啟動裁切測試時發生錯誤:\n{str(e)}")
        
        ttk.Button(select_window, text="開始測試裁切", command=test_trim).pack(pady=10)

def main():
    # 程式啟動時自動測試依賴項
    print("正在檢查依賴項...")
    print_dependency_status()
  
    root = tk.Tk()
    app = YouTubeSubtitleTool(root)
    root.mainloop()

if __name__ == "__main__":
    main()
