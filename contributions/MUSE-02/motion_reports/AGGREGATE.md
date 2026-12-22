# Motion aggregate — MUSE-02
Method: ffmpeg fps=2 scale=144x256 + OpenCV frame-diff; estimate, not ground truth.
Videos with motion analysis: 642 (finals/drafts: 309)

## Finals/drafts
- motion_mean: n=309 median=0.043 mean=0.043 min=0.008 max=0.086
- motion_first_3s: n=309 median=0.039 mean=0.039 min=0.004 max=0.111
- static_ratio: n=309 median=0.000 mean=0.012 min=0.000 max=0.269
- scene_len_max_sec: n=309 median=12.000 mean=14.073 min=3.000 max=46.000
- finals with longest scene >4.5s: 299 / 309
- finals with static_ratio >0.3: 0 / 309
- finals with freeze segments >=1s: 14 / 309
- brightness: n=309 median=0.271 mean=0.384 min=0.088 max=0.880

## Most static finals (slideshow suspects)
- MUSE-02-R5120-V01 static=0.269 motion=0.0255 dur=39.298s troxler-fading-v1.mp4
- MUSE-02-R3935-V01 static=0.255 motion=0.0282 dur=24.583s magnet-fridge-v1.mp4
- MUSE-02-R4970-V04 static=0.254 motion=0.0088 dur=30.0s stopped-clock-v5.mp4
- MUSE-02-R2368-V01 static=0.18 motion=0.0129 dur=26.025s ball-bounce-energy-v1.mp4
- MUSE-02-R2463-V01 static=0.163 motion=0.0235 dur=25.431s biscuit-dunk-v1.mp4
- MUSE-02-R4970-V02 static=0.156 motion=0.0244 dur=32.7s stopped-clock-v3.mp4
- MUSE-02-R3509-V01 static=0.141 motion=0.0428 dur=32.433s gum-seven-years-myth-v1.mp4
- MUSE-02-R3043-V01 static=0.12 motion=0.0255 dur=25.876s coffee-bag-v1.mp4
- MUSE-02-R3542-V01 static=0.111 motion=0.0434 dur=32.138s hermann-grid-v1.mp4
- MUSE-02-R4970-V03 static=0.106 motion=0.0243 dur=33.367s stopped-clock-v4.mp4
- MUSE-02-R4033-V01 static=0.104 motion=0.0253 dur=34.2s microwave-center-v1.mp4
- MUSE-02-R3721-V01 static=0.098 motion=0.0352 dur=30.767s ice-stick-v1.mp4
- MUSE-02-R4971-V01 static=0.096 motion=0.0169 dur=41.967s stopped-clock-illusion.mp4
- MUSE-02-R4459-V01 static=0.091 motion=0.0336 dur=33.589s ponzo-v1.mp4
- MUSE-02-R2609-V01 static=0.082 motion=0.0219 dur=31.133s brown-egg-myth-v1.mp4

## Most dynamic finals
- MUSE-02-R3850-V01 motion=0.0858 static=0.0 dur=20.214s knife-edge-bend-v1.mp4
- MUSE-02-R3005-V01 motion=0.0837 static=0.0 dur=21.224s cloudy-ice-v1.mp4
- MUSE-02-R5300-V01 motion=0.0771 static=0.0 dur=21.977s wood-nail-split-v1.mp4
- MUSE-02-R4832-V01 motion=0.0737 static=0.0 dur=19.551s shower-side-spray-v1.mp4
- MUSE-02-R5003-V01 motion=0.0696 static=0.0 dur=20.697s suction-cup-v1.mp4
- MUSE-02-R3869-V01 motion=0.0685 static=0.023 dur=22.386s led-ghost-glow-v1.mp4
- MUSE-02-R3337-V01 motion=0.0668 static=0.0 dur=23.423s faux-leather-peel-v1.mp4
- MUSE-02-R4295-V01 motion=0.0662 static=0.0 dur=23.131s pasta-foam-v1.mp4
- MUSE-02-R5220-V01 motion=0.0651 static=0.0 dur=19.947s wax-beading-v1.mp4
- MUSE-02-R3135-V01 motion=0.0648 static=0.02 dur=25.999s cold-nose-v1.mp4
- MUSE-02-R3681-V01 motion=0.0648 static=0.0 dur=23.346s ice-drink-v1.mp4
- MUSE-02-R4620-V01 motion=0.0631 static=0.0 dur=24.615s rice-pot-stick-v1.mp4
- MUSE-02-R3279-V01 motion=0.0622 static=0.0 dur=22.702s eggplant-oil-v1.mp4
- MUSE-02-R3635-V01 motion=0.0621 static=0.0 dur=18.236s ice-crack-v1.mp4
- MUSE-02-R4460-V01 motion=0.0621 static=0.0 dur=28.447s pool-eyes-v1.mp4

## Method warning (measured)
Histogram-correlation scene cuts UNDERCOUNT cuts on template reels with similar
backgrounds: median longest "scene" 12.0s across finals contradicts PySceneDetect
spot-checks (phantom-vibration: 9 scenes, longest ~5.5s). Do NOT gate on
scene_len_max_sec from this method; use PySceneDetect ContentDetector for shot
length, and motion_mean/static_ratio/freeze segments from here.
