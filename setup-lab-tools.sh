#!/usr/bin/env bash
set -euo pipefail
umask 077

repo_dir="$(cd "$(dirname "$0")" && pwd -P)"
tools_dir="$repo_dir/.lab-tools"
lab_dir="$repo_dir/students/k3341/laboratory_works/Arseniy_Safianchickov/laboratory_work_3"

mode="${1:-}"
if [[ $# -gt 1 || ( -n "$mode" && "$mode" != --skip-postgres ) ]]; then
    printf '%s\n' 'Использование: bash ./setup-lab-tools.sh [--skip-postgres]' >&2
    exit 2
fi

if [[ "$(uname -s)" != Darwin || "$(uname -m)" != arm64 ]]; then
    printf '%s\n' 'Запусти этот скрипт на Mac с Apple Silicon в обычном Terminal.' >&2
    exit 1
fi

if [[ -z "$mode" ]]; then
    docker_cli="$(command -v docker || true)"
    docker_cli="${docker_cli:-/Applications/Docker.app/Contents/Resources/bin/docker}"
    if ! "$docker_cli" info --format '{{.ServerVersion}}' >/dev/null; then
        printf '%s\n' 'Открой Docker Desktop и дождись запуска движка.' >&2
        exit 1
    fi
    "$docker_cli" compose version
fi

mkdir -p "$tools_dir/bin" "$tools_dir/downloads" "$tools_dir/tmp"
export UV_CACHE_DIR="$tools_dir/cache"
export UV_PYTHON_INSTALL_DIR="$tools_dir/python"
export UV_PYTHON_CACHE_DIR="$tools_dir/downloads/python"
export TMPDIR="$tools_dir/tmp"

download_verified() {
    local url="$1" archive="$2" digest="$3"
    if [[ -f "$archive" && "$(openssl dgst -sha256 -r "$archive" | awk '{print $1}')" == "$digest" ]]; then
        return
    fi
    curl -q --fail --location --retry 2 --output "$archive.part" "$url"
    if [[ "$(openssl dgst -sha256 -r "$archive.part" | awk '{print $1}')" != "$digest" ]]; then
        printf 'Не совпала контрольная сумма %s\n' "$archive.part" >&2
        return 1
    fi
    mv "$archive.part" "$archive"
}

uv="$tools_dir/bin/uv"
if [[ ! -x "$uv" ]]; then
    printf '\n%s\n' 'Установка uv'
    uv_archive="$tools_dir/downloads/uv-aarch64-apple-darwin.tar.gz"
    download_verified \
        "https://github.com/astral-sh/uv/releases/download/0.13.10/uv-aarch64-apple-darwin.tar.gz" \
        "$uv_archive" e419bf07533bdbf48795fc793601c834dd79db57a8c49ce8e25cfe3a8639958d
    tar -xOzf "$uv_archive" uv-aarch64-apple-darwin/uv > "$uv.part"
    chmod 700 "$uv.part"
    mv "$uv.part" "$uv"
fi

printf '\n%s\n' 'Установка Python и зависимостей лабораторной'
"$uv" --no-config python install 3.12 --no-bin
python="$tools_dir/venv/bin/python"
if [[ ! -x "$python" ]]; then
    "$uv" --no-config venv --managed-python --python 3.12 "$tools_dir/venv"
fi
"$uv" --no-config pip install --python "$python" --requirement "$lab_dir/requirements.txt"
"$uv" --no-config pip check --python "$python"

if [[ -z "$mode" ]]; then
    printf '\n%s\n' 'Запуск PostgreSQL в Docker'
    password_file="$tools_dir/postgres.password"
    if [[ ! -s "$password_file" ]]; then
        if [[ -d "$tools_dir/postgres-data" ]]; then
            printf '%s\n' 'Нужен прежний файл .lab-tools/postgres.password для существующей базы.' >&2
            exit 1
        fi
        openssl rand -hex 24 > "$password_file.part"
        mv "$password_file.part" "$password_file"
    fi
    mkdir -p "$tools_dir/postgres-data"
    "$docker_cli" compose --file "$repo_dir/compose.yaml" up --detach --wait --wait-timeout 120 postgres
    "$python" - "$password_file" "${PGPORT:-55432}" <<'PY'
import sys
from pathlib import Path

import psycopg

with psycopg.connect(
    host="127.0.0.1",
    port=sys.argv[2],
    dbname="hotel",
    user="hotel",
    password=Path(sys.argv[1]).read_text().strip(),
    connect_timeout=5,
) as connection:
    connection.execute("SELECT 1")
    print(f"PostgreSQL доступен на 127.0.0.1:{sys.argv[2]}")
PY
fi

printf '\n%s\n' 'Проверка установки'
"$python" --version
"$python" -m django --version
"$python" -m mkdocs --version
printf '\nГотово. Инструменты находятся в %s\n' "$tools_dir"
