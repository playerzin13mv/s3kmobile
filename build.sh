#!/data/data/com.termux/files/usr/bin/bash
# Compila o motor (teste no Termux) e aplica os overrides do S3K
set -e
cd "$(dirname "$0")"
# copia scripts/overrides do S3K por cima de data/
mkdir -p data/Scripts data/Sprites/Touch
cp -r game/Scripts/* data/Scripts/ 2>/dev/null || true
cp assets/touch/*.png data/Sprites/Touch/
cd engine/RSDKv4-Decompilation
cmake -B build -DCMAKE_BUILD_TYPE=Release
cmake --build build -j4
echo "Build pronto em engine/RSDKv4-Decompilation/build"
