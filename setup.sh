#!/data/data/com.termux/files/usr/bin/bash
# Setup do S3K RSDK (Termux). Rode: bash setup.sh
set -e
pkg update -y
pkg install -y git clang cmake make sdl2 libvorbis libogg zip unzip
mkdir -p engine
if [ ! -d engine/RSDKv4-Decompilation ]; then
  git clone --recursive https://github.com/RSDKModding/RSDKv4-Decompilation engine/RSDKv4-Decompilation
fi
echo "OK: engine clonado. Agora copie seu Data.rsdk pra pasta data/ e rode: bash build.sh"
