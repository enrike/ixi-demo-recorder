#!/usr/bin/env bash
# Manually perform in the already-running SuperCollider session.
set -euo pipefail
root=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
if [[ "${1:-}" == --help ]]; then
    cat <<'HELP'
Usage: ./record-ixiquarks.sh [seconds, default 35]
Arrange the real ixiQuarks windows, then perform while recording.
X11 only; on Wayland use OBS and put your recording in outputs/history-ixiquarks-local/.
Optional environment variables:
  IXI_IXIQUARKS_GEOMETRY=1280x720+0+0   selected capture rectangle
  IXI_IXIQUARKS_AUDIO_SOURCE=...       Pulse/PipeWire output monitor
If slop is installed, select a rectangle with the mouse; otherwise the X11 root
screen is recorded. Do not speak or play unrelated desktop audio.
HELP
    exit 0
fi
seconds=${1:-35}
[[ $seconds =~ ^[0-9]+$ && $seconds -ge 20 && $seconds -le 180 ]] || { echo "Choose 20–180 seconds." >&2; exit 2; }
[[ -n ${DISPLAY:-} && ${XDG_SESSION_TYPE:-x11} != wayland ]] || { echo "Use OBS on Wayland; save in outputs/history-ixiquarks-local/." >&2; exit 2; }
for cmd in ffmpeg ffprobe pactl xwininfo; do command -v "$cmd" >/dev/null || { echo "Missing command: $cmd" >&2; exit 2; }; done
geometry=${IXI_IXIQUARKS_GEOMETRY:-}
if [[ -z "$geometry" ]]; then
    if command -v slop >/dev/null; then
        echo "Select the region with the ixiQuarks instruments."
        geometry=$(slop -f '%wx%h+%x+%y')
    else
        read -r w h < <(xwininfo -root | awk '/Width:/{w=$2} /Height:/{h=$2} END{print w,h}')
        geometry="${w}x${h}+0+0"
        echo "Capturing the X11 desktop. Arrange only ixiQuarks windows on it."
    fi
fi
[[ "$geometry" =~ ^([0-9]+)x([0-9]+)\+([0-9]+)\+([0-9]+)$ ]] || { echo "Invalid capture rectangle: $geometry" >&2; exit 2; }
w=$((BASH_REMATCH[1]/2*2));h=$((BASH_REMATCH[2]/2*2));x=${BASH_REMATCH[3]};y=${BASH_REMATCH[4]}
[[ $w -ge 320 && $h -ge 240 ]] || { echo "Capture rectangle is too small." >&2; exit 2; }
monitor=${IXI_IXIQUARKS_AUDIO_SOURCE:-$(pactl get-default-sink).monitor}
if ! pactl list short sources | awk '{print $2}' | grep -Fxq "$monitor"; then
    echo "Audio monitor not found: $monitor" >&2
    pactl list short sources
    exit 2
fi
out="${IXI_HISTORY_DEMOS_ROOT:-$root/outputs}/history-ixiquarks-local"
mkdir -p "$out"
target="$out/ixiquarks-$(date +%Y%m%d-%H%M%S).mkv"
part="${target%.mkv}.part.mkv"
echo "Video: ${w}x${h} at +${x},+${y}; audio: $monitor; duration: $seconds s."
read -r -p "Press Enter to start in 5 seconds (minimize this terminal and perform). " _
sleep 5
ffmpeg -hide_banner -loglevel warning -nostdin -y \
    -thread_queue_size 512 -f x11grab -draw_mouse 1 -framerate 30 -video_size "${w}x${h}" -i "${DISPLAY}+${x},${y}" \
    -thread_queue_size 1024 -f pulse -sample_rate 48000 -channels 2 -i "$monitor" \
    -t "$seconds" -map 0:v:0 -map 1:a:0 -c:v libx264 -preset ultrafast -crf 17 -threads 3 \
    -pix_fmt yuv420p -c:a pcm_s16le "$part"
stats=$(ffmpeg -hide_banner -i "$part" -map 0:a:0 -af volumedetect -f null - 2>&1)
mean=$(awk '/mean_volume:/{print $(NF-1)}' <<<"$stats")
peak=$(awk '/max_volume:/{print $(NF-1)}' <<<"$stats")
if ! awk -v mean="$mean" -v peak="$peak" 'BEGIN{exit !(mean!="" && peak!="" && mean>=-65 && peak>=-50)}'; then
    silent="${target%.mkv}.silent.mkv"
    mv -- "$part" "$silent"
    echo "The recording has no usable stereo sound. Kept for inspection: $silent" >&2
    echo "Check the actual SuperCollider output and set IXI_IXIQUARKS_AUDIO_SOURCE if needed:" >&2
    pactl list short sources >&2
    exit 1
fi
mv -- "$part" "$target"
echo "Saved: $target"
echo "Review the real sound, then run: ./record-demo.sh ixi-history --montage"
