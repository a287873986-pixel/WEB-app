#!/bin/bash
# Colab GPU render of eye axis shot. Usage: bash colab_run.sh
set -e
cd /content
nvidia-smi --query-gpu=name,memory.total --format=csv
apt-get -qq install -y libxi6 libxkbcommon0 libsm6 libgl1 libxrender1 libxxf86vm1 libxfixes3 >/dev/null 2>&1 || true
[ -d blender-4.2.3-linux-x64 ] || (wget -q https://download.blender.org/release/Blender4.2/blender-4.2.3-linux-x64.tar.xz && tar xf blender-4.2.3-linux-x64.tar.xz)
wget -q -O eye_gpu.py https://raw.githubusercontent.com/a287873986-pixel/WEB-app/colab-render/eye3d/eye_gpu.py
mkdir -p out
T0=$(date +%s)
GPU=1 OUT=/content/out/f_ ./blender-4.2.3-linux-x64/blender -b -P eye_gpu.py 2>&1 | grep -E "GPU devices|Fra:1 |Fra:75 |Fra:150 |Saved|Error" | grep -E "GPU devices|Saved|Error" | tail -n 5
T1=$(date +%s)
echo "RENDER_SECONDS=$((T1-T0)) FRAMES=$(ls out/*.png | wc -l)"
ffmpeg -y -loglevel error -framerate 30 -i out/f_%04d.png -f lavfi -i anullsrc=r=44100:cl=stereo -shortest -c:v libx264 -profile:v main -crf 16 -pix_fmt yuv420p -g 30 -r 30 -c:a aac -ar 44100 eye3d_gpu.mp4
ls -la eye3d_gpu.mp4
curl -s -F "file=@eye3d_gpu.mp4" https://tmpfiles.org/api/v1/upload; echo
