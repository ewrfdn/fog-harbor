"""从完整实机录像剪出原速一分钟预览。运行 python dev/cut_preview.py"""
from pathlib import Path
import re
import subprocess

import imageio_ffmpeg


ROOT = Path(__file__).resolve().parent.parent
SOURCE = ROOT / "previews" / "雾港撤离-自动试玩全程.mp4"
OUTPUT = SOURCE.with_name("雾港撤离-一分钟试玩.mp4")
STAGE = ROOT / "dev" / "tmp" / "cutCandidate.mp4"
FFMPEG = imageio_ffmpeg.get_ffmpeg_exe()
FPS = 30
RATE = 48000
# 每段取自 CAMERA 事件附近，起止点为完整帧。可在命令行传入临时目录内的录制名。
from reel import take
EDL = take().cuts()


def encode():
    STAGE.parent.mkdir(exist_ok=True)
    for target in (STAGE, OUTPUT):
        if target.exists() and target.samefile(SOURCE):
            raise ValueError("输出路径与原片相同")
    args = [FFMPEG, "-hide_banner", "-loglevel", "warning", "-nostdin", "-y", "-stats"]
    streams, filters = [], []
    frame_count = 0
    for i, (start, end) in enumerate(EDL):
        n = round(end * FPS) - round(start * FPS)
        frame_count += n
        samples = n * (RATE // FPS)
        # 多读三帧，再精确按帧与音频样本裁切，避免 AAC 包边界引入时差。
        args.extend(["-threads", "2", "-ss", str(start), "-t", f"{(n+3)/FPS:.8f}", "-i", str(SOURCE)])
        filters.append(f"[{i}:v]trim=end_frame={n},settb=1/{FPS},setpts=N[v{i}]")
        rise = round(RATE * (0.16 if i == 0 else 0.025))
        fall = round(RATE * (0.45 if i == len(EDL)-1 else 0.04))
        filters.append(
            f"[{i}:a]atrim=end_sample={samples},asetpts=N/SR/TB,"
            f"afade=t=in:ss=0:ns={rise},afade=t=out:ss={samples-fall}:ns={fall}[a{i}]"
        )
        streams.append(f"[v{i}][a{i}]")
    if frame_count != FPS * 60:
        raise ValueError("片段总长应为 60 秒")
    filters.append("".join(streams) + f"concat=n={len(EDL)}:v=1:a=1[v][a]")
    args.extend([
        "-filter_complex_threads", "4", "-filter_complex", ";".join(filters),
        "-map", "[v]", "-map", "[a]", "-c:v", "libx264", "-preset", "medium",
        "-threads", "8", "-crf", "15", "-r", str(FPS), "-pix_fmt", "yuv420p",
        "-colorspace", "bt709", "-c:a", "aac", "-ar", str(RATE), "-ac", "2",
        "-b:a", "192k", "-movflags", "+faststart", str(STAGE),
    ])
    subprocess.run(args, check=True)


def check_output():
    # 整片解码，核实视频帧数、音轨长度和真实音量后再发布。
    result = subprocess.run(
        [FFMPEG, "-hide_banner", "-nostdin", "-xerror", "-threads", "6", "-i", str(STAGE),
         "-map", "0:v:0", "-map", "0:a:0", "-af", "volumedetect",
         "-progress", "pipe:1", "-nostats", "-f", "null", "-"],
        check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
    )
    info = result.stderr.decode(errors="replace")
    frames = int(re.findall(rb"frame=(\d+)", result.stdout)[-1])
    audio_samples = int(re.findall(r"n_samples: (\d+)", info)[-1]) // 2
    peak = float(re.findall(r"max_volume: ([-.\d]+) dB", info)[-1])
    print(f"{frames} frames @ {FPS} fps, {audio_samples} stereo samples @ {RATE} Hz, peak {peak} dBFS")
    if frames != FPS * 60 or abs(audio_samples - RATE * 60) > 1024 or peak <= -60:
        raise ValueError("成片音画时长或音量异常")
    if "1440x810" not in info or "30 fps" not in info or "48000 Hz, stereo" not in info:
        raise ValueError("成片分辨率或音视频格式异常")


if __name__ == "__main__":
    encode()
    check_output()
    STAGE.replace(OUTPUT)
    print(OUTPUT, OUTPUT.stat().st_size, "bytes")
