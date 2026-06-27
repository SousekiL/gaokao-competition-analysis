#!/usr/bin/env bash
set -euo pipefail

cd "$(dirname "$0")/.."
say -v "Tingting" -r 45 -f public/voiceover.txt -o public/voiceover_raw.aiff
ffmpeg -y -i public/voiceover_raw.aiff -filter:a atempo=0.695 public/voiceover.m4a
