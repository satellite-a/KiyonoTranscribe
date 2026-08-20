# Whisper Audio whispr & Timeline CSV Generator

OpenAIのWhisperを利用して、指定したフォルダ内の音声ファイル（AAC, MP3, WAV）を一括で文字起こしするPythonツール群です。
従来の単体テキスト出力 (`whisp.py`) に加え、Craig等で録音された発言者別音声から時系列順の対話ログタイムラインCSVを生成する機能 (`transcribe_timeline.py`) を備えています。

## 概要

- `./input/<フォルダ名>/` にある音声ファイルを一括処理します。
- 対応フォーマット: `.aac`, `.mp3`, `.wav`
- Whisperのモデルを一度だけロードして全ファイルを処理するため、複数ファイルの連続処理を効率的に行えます。

### 提供スクリプト

1. **`transcribe_timeline.py` (タイムラインCSV生成)**
   - 発言者ごと（ファイル名＝発言者名）の音声群をWhisperのタイムスタンプ付きで文字起こし。
   - 時系列順（開始時間昇順）に統合・ピボットし、時間を行・発言者を列にした対話ログCSV (`timeline.csv`) を出力します。
   - 無音区間のハルシネーション（幻覚テキスト）フィルタリング機能を搭載。
   - （オプション）Googleスプレッドシート連携 (`--export-gsheet`)

2. **`whisp.py` (個別テキスト出力)**
   - 音声ファイルごとに `<元のファイル名>.txt` として個別の文字起こし結果を出力します。

---

## 必須要件 (Requirements)

このスクリプトを実行するには、以下のインストールが必要です。

### 1. ffmpegのインストール
Whisperは内部で音声ファイルの読み込みに `ffmpeg` を使用します。OSに合わせてインストールしてください。
```bash
# Ubuntu/Debian (Linux) の場合
sudo apt update && sudo apt install ffmpeg -y

# macOS の場合
brew install ffmpeg

# Windows の場合
# winget や Chocolatey などを使用してインストール
```

### 2. Pythonパッケージのインストール
仮想環境（venv）での実行を推奨します。
```bash
pip install -U openai-whisper pandas openpyxl gspread
```

---

## ディレクトリ構成 (Directory Structure)

`input` フォルダ内に任意のプロジェクトフォルダ（例: `Meeting_01`）を作成し、音声ファイルを配置します。

```text
.
├── transcribe_timeline.py # タイムラインCSV生成スクリプト
├── whisp.py               # 個別テキスト出力スクリプト
├── input/
│   └── Meeting_01/        # 任意のフォルダ名 (実行時の引数)
│       ├── Alice.aac      # ファイル名が発言者名になります
│       ├── Bob.mp3
│       └── Charlie.wav
└── output/                # 実行時に自動作成されます
    └── Meeting_01/
        ├── timeline.csv   # transcribe_timeline.py の出力結果
        ├── Alice.txt      # whisp.py の出力結果
        ├── Bob.txt
        └── Charlie.txt
```

### 出力CSVイメージ (`timeline.csv`)

| 開始時間 | 終了時間 | Alice | Bob | Charlie |
| :--- | :--- | :--- | :--- | :--- |
| 00:00:05 | 00:00:08 | こんにちは、お集まりいただきありがとうございます。 | | |
| 00:00:07 | 00:00:09 | | よろしくお願いします！ | |
| 00:00:10 | 00:00:13 | | | お願いします。 |
| 00:00:12 | 00:00:15 | 本日の議題ですが… | | |

---

## 使い方 (Usage)

### 1. タイムラインCSVの生成 (`transcribe_timeline.py`)

```bash
# 基本実行 (デフォルトモデル: medium, 言語: ja)
python transcribe_timeline.py Meeting_01

# Whisperモデルを指定して実行
python transcribe_timeline.py Meeting_01 --model small

# 言語を指定して実行
python transcribe_timeline.py Meeting_01 --language en

# Googleスプレッドシートへのエクスポート (credentials.jsonが必要)
python transcribe_timeline.py Meeting_01 --export-gsheet
```

### 2. 個別テキスト出力 (`whisp.py`)

```bash
python whisp.py Meeting_01 --model medium
```

---

## 主な機能と仕様

- **モデル再ロードの回避**: 処理開始時にモデルを1回のみロードするため効率的です。
- **文字化け対策**: 生成される `timeline.csv` は Excel 等で直接開いても文字化けしない `utf-8-sig` 形式で出力されます。
- **無音・ハルシネーション対策**: 定型フレーズ（「ご視聴ありがとうございました」等）や異常な反復文字列を自動的に除外します。
- **エラーハンドリング**: 一部ファイルで読み込みエラー等が発生しても、処理全体を中断せずエラーログを出力して後続の処理を継続します。

---

## 注意事項 (Notes)

- GPU（CUDA）が利用可能な環境の場合、Whisperは自動的にGPUを使用して高速処理を行います。