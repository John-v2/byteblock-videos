#!/bin/bash
# One-time setup per fresh machine. Run from the engine/ folder.
set -e
pip install --break-system-packages -q kokoro-onnx soundfile numpy pillow 2>&1 | grep -v WARNING || true
mkdir -p kok out
[ -s kok/model.onnx ] || curl -sL -o kok/model.onnx https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/kokoro-v1.0.int8.onnx
[ -s kok/voices.bin ] || curl -sL -o kok/voices.bin https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/voices-v1.0.bin
which ffmpeg >/dev/null || (apt-get install -y -q ffmpeg >/dev/null)
ls -la kok
