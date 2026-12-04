#!/bin/bash

# TODO: Add the commands to install the Bril environment tools.

# Make sure your script installs Flit and the Bril tools.
# 請確認這個 script 會安裝 Flit，以及 Bril 需要的工具。

# Deno is already provided by the homework image; do not install it here.
# Deno 已經預先安裝在老師提供的 Docker image 裡，所以這裡不要再安裝 Deno。

# Ensure the script sets up the PATH correctly.
# 請確保安裝完成後，PATH 設定正確，讓系統可以找到 brili、bril2json、bril2txt。

# 如果中途任何指令失敗，就立刻停止整個 script。
set -e

# 安裝 Flit。
# Flit 是用來安裝 Bril 文字格式工具的 Python 工具。
python3 -m pip install --user flit

# 安裝 Bril 的 reference interpreter：brili。
# brili 會被安裝到 ~/.deno/bin。
# 安裝 Bril interpreter。
# -f 代表如果 brili 已存在，就直接覆蓋。
deno install -f ./bril/brili.ts

# 進入 Bril 的文字格式工具目錄。
cd ./bril/bril-txt

# 安裝 bril2json 和 bril2txt。
# --user 表示安裝到目前使用者自己的目錄。
# --symlink 表示用 symbolic link 的方式安裝工具。
flit install --symlink --user