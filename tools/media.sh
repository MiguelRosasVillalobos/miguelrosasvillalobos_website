#!/usr/bin/env bash
# Run from the repository root. Extract the clean demonstration windows, leaving the original films intact.
set -eu
root=${1:?Pass the path to LinkedInShowcase}
clip() {
 d=web/cases/$1
 mkdir -p "$d"
 cp "$2" "$d/video.mp4"
 ffmpeg -y -loglevel error -ss "$3" -i "$d/video.mp4" -t "$4" -an -vf "$5" -c:v libx264 -pix_fmt yuv420p -colorspace bt709 -movflags +faststart -crf 19 -preset medium "$d/clip.mp4"
 ffmpeg -y -loglevel error -ss "$6" -i "$d/clip.mp4" -frames:v 1 -quality 90 "$d/cover.webp"
 ffmpeg -y -loglevel error -ss 1.5 -i "$d/video.mp4" -frames:v 1 -vf scale=800:1000 -quality 86 "$d/poster.webp"
}
clip transfer-chute-wear "$root"/05_chute_wear/media/chute_wear_v2_4x5.mp4 8.12 5.20 crop=1080:824:0:262 2
clip seismic-sloshing "$root"/04_seismic_tank/media/seismic_tank_v4_4x5.mp4 15.84 5.15 crop=900:810:0:264 0.67
clip agitated-tank "$root"/01_agitated_tank/media/agitated_tank_v3_4x5.mp4 15.68 5.44 crop=1080:804:0:260 1
clip ore-pass-hang-ups "$root"/06_orepass_hangup/media/orepass_hangup_v2_4x5.mp4 15.2 10.6 crop=1080:768:0:278 4
