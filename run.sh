#!/bin/zsh
# Dùng: ./run.sh            -> mở giao diện web
#       ./run.sh ingest ... -> chạy lệnh CLI (ingest, record, ask, search, list, models, resume)
set -e
cd "$(dirname "$0")"
if [ ! -d .venv ]; then
  echo "Cài đặt lần đầu..."
  uv venv -p 3.13 .venv
  uv pip install -p .venv/bin/python -r requirements.txt
fi
[ -f .env ] || { cp .env.example .env; echo "⚠ Đã tạo .env — hãy điền ASSEMBLYAI_API_KEY"; }
if [ $# -eq 0 ]; then
  (sleep 1.5 && open "http://127.0.0.1:${PORT:-8765}") &
  exec .venv/bin/python -m notetaker serve
fi
exec .venv/bin/python -m notetaker "$@"
