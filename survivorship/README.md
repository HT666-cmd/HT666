# 看不见的｜幸存者偏差 · 10 秒动画小样

Python 用 Cairo 绘制飞机、弹孔和描边，Pillow 用系统 Noto Sans CJK SC 排中文字幕，NumPy 合成一次低频冲击。FFmpeg 编码 H.264/AAC 后从 MP4 抽帧。不使用原站资源、配乐、口播或外部 API。

## 在 Ubuntu 上重渲染

使用 Python 3.10–3.13，在仓库根目录执行：

```sh
sudo apt update
sudo apt install -y python3-venv libcairo2 fontconfig fonts-noto-cjk ffmpeg
cd survivorship
python3 -m venv .venv
. .venv/bin/activate
python -m pip install cairocffi==1.7.1 numpy==2.2.6 Pillow==12.3.0
python render.py
```

每次运行会覆盖 `output/unseen.mp4` 和 `output/frames.png`（0、3、7、9.5 秒）。若字体报错，运行 `fc-cache -f`，确认 `fc-match 'Noto Sans CJK SC:style=Bold'` 匹配简体中文粗体。

## 验收

```sh
ffprobe -v error -show_entries stream=codec_name,width,height,r_frame_rate,duration,nb_frames,sample_rate output/unseen.mp4
ffmpeg -i output/unseen.mp4 -af silencedetect=noise=-60dB:d=0.2 -f null -
```

视频应为 1080×1920，30 fps，300 帧，10 秒。以零为起点，逐帧检查 209 → 210：画面从暗到亮，发动机与驾驶舱出现红圈，字幕变为「没有弹孔的地方。」；首段静音在 7 秒结束（48 kHz 源音轨从采样点 336000 开始合成）。飞机淡出后只留双圈和字幕，右下角「幸存者偏差」仅在帧 299 显示。
