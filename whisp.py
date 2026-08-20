import argparse
from pathlib import Path
import whisper

def process_directory(folder_name: str, model_name: str = "medium"):
    """
    指定されたフォルダ内の音声ファイル（AAC, MP3, WAV）をすべて文字起こしし、
    結果をテキストファイルとして出力フォルダに保存する。
    """
    input_dir = Path(f"./input/{folder_name}")
    output_dir = Path(f"./output/{folder_name}")

    if not input_dir.exists() or not input_dir.is_dir():
        print(f"エラー: 入力フォルダが見つかりません -> {input_dir}")
        return

    # 対応する拡張子を定義（大文字・小文字両対応）
    valid_extensions = {".aac", ".mp3", ".wav"}
    
    # 対象拡張子のファイルを一覧取得してソート
    audio_files = sorted([
        p for p in input_dir.iterdir() 
        if p.is_file() and p.suffix.lower() in valid_extensions
    ])
    
    if not audio_files:
        print(f"フォルダ内に対象の音声ファイル（.aac, .mp3, .wav）が見つかりません -> {input_dir}")
        return

    output_dir.mkdir(parents=True, exist_ok=True)

    print(f"モデル '{model_name}' をロード中... (これには少し時間がかかります)")
    model = whisper.load_model(model_name)

    print(f"\n合計 {len(audio_files)} 件のファイルの文字起こしを開始します...\n")

    for audio_file in audio_files:
        print(f"処理中: {audio_file.name} ...")
        
        try:
            result = model.transcribe(str(audio_file), language="ja")
            text_result = result["text"]
            
            output_file = output_dir / f"{audio_file.stem}.txt"
            
            with open(output_file, "w", encoding="utf-8") as f:
                f.write(text_result)
                
            print(f"  -> 保存完了: {output_file}")
            
        except Exception as e:
            print(f"  -> エラー: {audio_file.name} の処理中に問題が発生しました。詳細: {e}")

    print("\nすべての処理が完了しました！")

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="指定フォルダ内の音声ファイル（AAC/MP3/WAV）を一括文字起こしします")
    parser.add_argument("folder_name", type=str, help="対象のフォルダ名 (例: XXXX)")
    parser.add_argument("--model", type=str, default="medium", help="使用するモデル名 (例: base, small, medium, large)")
    
    args = parser.parse_args()
    
    process_directory(args.folder_name, args.model)