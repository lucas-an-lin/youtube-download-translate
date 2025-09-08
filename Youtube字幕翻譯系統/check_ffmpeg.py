import os
import subprocess
from pathlib import Path

def check_ffmpeg_installation():
    """檢查 ffmpeg 安裝狀態"""
    print("=== ffmpeg 安裝檢查 ===")
    
    # 檢查 C:\ffmpeg\bin 資料夾
    ffmpeg_bin_path = Path("C:/ffmpeg/bin")
    
    print(f"檢查路徑: {ffmpeg_bin_path}")
    
    if not ffmpeg_bin_path.exists():
        print("❌ C:\\ffmpeg\\bin 資料夾不存在")
        print("請先下載並解壓縮 ffmpeg 到 C:\\ffmpeg")
        return False
    
    print("✅ C:\\ffmpeg\\bin 資料夾存在")
    
    # 檢查必要檔案
    required_files = ['ffmpeg.exe', 'ffprobe.exe', 'ffplay.exe']
    missing_files = []
    
    for file in required_files:
        file_path = ffmpeg_bin_path / file
        if file_path.exists():
            print(f"✅ {file} 存在")
        else:
            print(f"❌ {file} 不存在")
            missing_files.append(file)
    
    if missing_files:
        print(f"\n缺少檔案: {', '.join(missing_files)}")
        print("請確認已正確解壓縮 ffmpeg")
        return False
    
    print("\n✅ 所有必要檔案都存在")
    
    # 測試 ffmpeg 執行
    try:
        result = subprocess.run([str(ffmpeg_bin_path / 'ffmpeg.exe'), '-version'], 
                              capture_output=True, text=True, timeout=10)
        if result.returncode == 0:
            version_line = result.stdout.split('\n')[0]
            print(f"✅ ffmpeg 可以正常執行")
            print(f"版本: {version_line}")
        else:
            print(f"❌ ffmpeg 執行失敗: {result.stderr}")
            return False
    except Exception as e:
        print(f"❌ 測試 ffmpeg 時發生錯誤: {e}")
        return False
    
    # 檢查是否在 PATH 中
    try:
        result = subprocess.run(['ffmpeg', '-version'], 
                              capture_output=True, text=True, timeout=10)
        if result.returncode == 0:
            print("✅ ffmpeg 已在 PATH 中")
        else:
            print("⚠️  ffmpeg 不在 PATH 中，需要加入 PATH")
            print("建議: 將 C:\\ffmpeg\\bin 加入系統 PATH")
    except FileNotFoundError:
        print("⚠️  ffmpeg 不在 PATH 中，需要加入 PATH")
        print("建議: 將 C:\\ffmpeg\\bin 加入系統 PATH")
    
    return True

def show_download_instructions():
    """顯示下載說明"""
    print("\n=== ffmpeg 下載說明 ===")
    print("1. 前往: https://ffmpeg.org/download.html")
    print("2. 點擊 'Windows Builds'")
    print("3. 點擊 'Windows builds from gyan.dev'")
    print("4. 下載 'ffmpeg-release-essentials.zip'")
    print("5. 解壓縮到 C:\\ffmpeg")
    print("6. 確保 C:\\ffmpeg\\bin 中有 ffmpeg.exe, ffprobe.exe, ffplay.exe")

if __name__ == "__main__":
    if check_ffmpeg_installation():
        print("\n✅ ffmpeg 安裝檢查完成")
    else:
        print("\n❌ ffmpeg 安裝有問題")
        show_download_instructions() 