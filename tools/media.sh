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
if [[ $# == 1 ]]; then
clip transfer-chute-wear "$root"/05_chute_wear/media/chute_wear_v2_4x5.mp4 8.12 5.20 crop=1080:824:0:262 2
clip seismic-sloshing "$root"/04_seismic_tank/media/seismic_tank_v4_4x5.mp4 15.84 5.15 crop=900:810:0:264 0.67
clip agitated-tank "$root"/01_agitated_tank/media/agitated_tank_v3_4x5.mp4 15.68 5.44 crop=1080:804:0:260 1
fi

# Optional second argument selects one case by number or all five with "textures".
refresh() {
 [[ ( ${selection} == textures && 10#$1 -lt 30 ) || ${selection} == "$1" ]] || return 0
 local d=web/cases/$2 src="$root/$3/media/$4"
 ffmpeg -y -loglevel error -i "${src}_$5_4x5.mp4" -vf scale=864:1080 -map_metadata -1 -an -c:v libx264 -pix_fmt yuv420p -movflags +faststart -crf 25 -preset medium "$d/video.mp4"
 ffmpeg -y -loglevel error -ss "$6" -i "${src}_$5_4x5.mp4" -t "$7" -vf "$8" -map_metadata -1 -an -c:v libx264 -pix_fmt yuv420p -movflags +faststart -crf 23 -preset medium "$d/clip.mp4"
 ffmpeg -y -loglevel error -ss "$9" -i "$d/clip.mp4" -frames:v 1 -quality 90 "$d/cover.webp"
 ffmpeg -y -loglevel error -i "${src}_cover.png" -vf scale=864:1080 -frames:v 1 -quality 88 "$d/poster.webp"
}
selection=${2:-06}
refresh 06 ore-pass-hang-ups 06_orepass_hangup orepass_hangup v3 15.2 10.6 crop=1080:768:0:278 4
refresh 07 haul-truck-berm 07_haul_berm truck_berm v2 1.7 5.5 crop=1080:748:0:306,scale=864:-2 3
refresh 09 thickener-feedwell 09_thickener_feedwell thickener_feedwell v3 16 6.8 crop=1080:748:0:320,scale=864:-2 2
refresh 13 water-screw 13_screw_pump water_screw v2 8.2 5.8 crop=1080:748:0:312,scale=864:-2 4
refresh 14 intake-screen 14_intake_screen intake_screen v2 23.5 5 crop=1080:748:0:330,scale=864:-2 1

# Public DEM shorts. Keep overlay text outside the landscape preview.
refresh 34 ball-mill 34_ball_mill ball_mill v1 0.3 4.6 crop=1080:820:0:260,scale=864:656 2
refresh 38 bucket-elevator 38_bucket_elevator bucket_elevator v1 0.3 4.6 crop=1080:820:0:260,scale=864:656 2
refresh 39 grain-auger 39_inclined_screw grain_auger v1 0.3 4.6 crop=1080:820:0:260,scale=864:656 2
refresh 44 bin-dumper 44_bin_dumper bin_dumper v1 5.6 4.1 crop=1080:820:0:260,scale=864:656 2
