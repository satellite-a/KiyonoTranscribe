import argparse
from pathlib import Path
import re
import whisper
import pandas as pd

def format_timestamp(seconds: float) -> str:
    """
    秒数(float)を HH:MM:SS 形式の文字列に変換する。
    """
    total_seconds = int(seconds)
    hours = total_seconds // 3600
    minutes = (total_seconds % 3600) // 60
    secs = total_seconds % 60
    return f"{hours:02d}:{minutes:02d}:{secs:02d}"

def is_hallucination(text: str) -> bool:
    """
    ハルシネーション（無音区間の幻覚テキストや極端な反復パターン）を検出する。
    """
    cleaned = text.strip()
    if not cleaned:
        return True
    
    # 代表的な無音区間のハルシネーション定型句
    known_hallucinations = [
        "ご視聴ありがとうございました",
        "視聴ありがとうございました",
        "チャンネル登録お願いします",
        "チャンネル登録よろしくお願いします",
        "高評価よろしくお願いします",
        "ご視聴いただきありがとうございました",
        "お気をつけてお帰りください",
        "Thank you for watching",
        "Thanks for watching",
        "Subtitles by",
        "Amara.org"
    ]
    for h in known_hallucinations:
        if h in cleaned:
            return True
            
    # 極端な文字繰り返し検出 (例: 8回以上の同一文字連続やフレーズ反復)
    if re.search(r'(.)\1{7,}', cleaned):
        return True
        
    return False

def export_to_google_sheet(df: pd.DataFrame, folder_name: str, credentials_path: str = "credentials.json"):
    """
    Google Sheets API (gspread) を用いてスプレッドシートに出力するオプション関数。
    """
    try:
        import gspread
        gc = gspread.service_account(filename=credentials_path)
        sheet_title = f"Timeline_{folder_name}"
        sh = gc.create(sheet_title)
        worksheet = sh.get_worksheet(0)
        
        # ヘッダー + データのリストに変換
        content = [df.columns.values.tolist()] + df.values.tolist()
        worksheet.update('A1', content)
        print(f"  -> Googleスプレッドシートを出力・作成しました: '{sheet_title}'")
    except Exception as e:
        print(f"  -> Googleスプレッドシートへの出力中にエラーが発生しました: {e}")

def process_timeline(folder_name: str, model_name: str = "medium", language: str = "ja", export_gsheet: bool = False):
    """
    指定フォルダ内の発言者ごとの音声ファイルをWhisperで文字起こしし、
    時系列順に結合したタイムラインCSVを出力する。
    """
    input_dir = Path(f"./input/{folder_name}")
    output_dir = Path(f"./output/{folder_name}")

    if not input_dir.exists() or not input_dir.is_dir():
        print(f"エラー: 入力フォルダが見つかりません -> {input_dir}")
        return

    valid_extensions = {".aac", ".mp3", ".wav"}
    audio_files = sorted([
        p for p in input_dir.iterdir() 
        if p.is_file() and p.suffix.lower() in valid_extensions
    ])
    
    if not audio_files:
        print(f"フォルダ内に対象の音声ファイル（.aac, .mp3, .wav）が見つかりません -> {input_dir}")
        return

    output_dir.mkdir(parents=True, exist_ok=True)

    # 発言者名一覧（ファイル名のステム）を取得
    speakers = sorted(list({p.stem for p in audio_files}))
    print(f"検出された発言者 ({len(speakers)}名): {', '.join(speakers)}")

    print(f"モデル '{model_name}' をロード中... (これには少し時間がかかります)")
    model = whisper.load_model(model_name)

    all_segments = []

    print(f"\n合計 {len(audio_files)} 件のファイルの文字起こしを開始します...\n")

    for audio_file in audio_files:
        speaker = audio_file.stem
        print(f"処理中: {audio_file.name} (発言者: {speaker}) ...")
        
        try:
            result = model.transcribe(str(audio_file), language=language)
            segments = result.get("segments", [])
            
            valid_count = 0
            for seg in segments:
                text = seg.get("text", "").strip()
                if is_hallucination(text):
                    continue
                
                all_segments.append({
                    "start_sec": seg.get("start", 0.0),
                    "start": format_timestamp(seg.get("start", 0.0)),
                    "end": format_timestamp(seg.get("end", 0.0)),
                    "speaker": speaker,
                    "text": text
                })
                valid_count += 1
                
            print(f"  -> {audio_file.name}: {valid_count} 個のセグメントを取得")
            
        except Exception as e:
            print(f"  -> エラー: {audio_file.name} の処理中に問題が発生しました。詳細: {e}")

    if not all_segments:
        print("\n文字起こしデータが取得できませんでした。")
        return

    # 開始時間（秒）で昇順ソート
    all_segments.sort(key=lambda x: x["start_sec"])

    # 行列（ピボット）構造データを作成
    rows = []
    for item in all_segments:
        row = {
            "開始時間": item["start"],
            "終了時間": item["end"]
        }
        for spk in speakers:
            row[spk] = item["text"] if spk == item["speaker"] else ""
        rows.append(row)

    df = pd.DataFrame(rows)
    columns = ["開始時間", "終了時間"] + speakers
    df = df[columns]

    output_csv = output_dir / "timeline.csv"
    df.to_csv(output_csv, index=False, encoding="utf-8-sig")
    print(f"\n -> タイムラインCSVの保存完了: {output_csv}")

    if export_gsheet:
        export_to_google_sheet(df, folder_name)

    print("\nすべての処理が完了しました！")

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="発言者別音声の一括文字起こし＆タイムラインCSV生成ツール")
    parser.add_argument("folder_name", type=str, help="対象のフォルダ名 (例: Meeting_01)")
    parser.add_argument("--model", type=str, default="medium", help="使用するWhisperモデル名 (例: tiny, base, small, medium, large)")
    parser.add_argument("--language", type=str, default="ja", help="言語コード (デフォルト: ja)")
    parser.add_argument("--export-gsheet", action="store_true", help="Googleスプレッドシートへの書き出し連携（任意）")
    
    args = parser.parse_args()
    
    process_timeline(args.folder_name, model_name=args.model, language=args.language, export_gsheet=args.export_gsheet)
