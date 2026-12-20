"""Assemble the real-time shot and a synchronized half-speed comparison.

Record barrel_demo.gd at 1440x810, 60 Hz into tmp/barrel/before.avi and
after.avi. The preview uses the new take's actual game mix for both shots.
"""
from pathlib import Path
from subprocess import run

from imageio_ffmpeg import get_ffmpeg_exe

ROOT = Path(__file__).resolve().parents[1]
TAKES = ROOT / "dev/tmp/barrel"
OUTPUT = ROOT / "previews/油桶连爆.mp4"
FONT = "HarbourSC.otf"


def label(x, title, accent):
    return (
        f"drawbox=x={x}:y=26:w=162:h=50:color=0x071215@.86:t=fill,"
        f"drawbox=x={x}:y=26:w=4:h=50:color={accent}:t=fill,"
        f"drawtext=fontfile={FONT}:text='{title}':x={x+18}:y=51-th/2:fontsize=24:fontcolor=white,"
        f"drawtext=fontfile={FONT}:text='半速':x={x+98}:y=51-th/2:fontsize=20:fontcolor={accent}"
    )


def main():
    OUTPUT.parent.mkdir(exist_ok=True)
    # Both sources have a whole frame for every simulation tick. Repeat
    # frames for the slow shot, without interpolating or smearing the sparks.
    slow = "trim=start_frame=66:end_frame=234,setpts=2*(PTS-STARTPTS),crop=720:810:0:0"
    graph = (
        "[1:v]split=2[normal][replay];"
        "[normal]trim=start_frame=12:end_frame=252,setpts=PTS-STARTPTS[run];"
        f"[0:v]{slow}[left];[replay]{slow}[right];"
        "[left][right]hstack,drawbox=x=718:y=0:w=4:h=ih:color=0x071215:t=fill,"
        f"{label(26,'原版','0xb7c8cd')},{label(746,'新版','0xffc35e')}[both];"
        "[run][both]concat=n=2:v=1:a=0,fps=60,format=yuv420p[v];"
        "[1:a]asplit=2[live][slow];"
        "[live]atrim=0.2:4.2,asetpts=PTS-STARTPTS,afade=in:d=0.05,afade=out:st=3.88:d=0.12[a1];"
        "[slow]atrim=1.1:3.9,asetpts=PTS-STARTPTS,asetrate=24000,aresample=48000,"
        "afade=in:d=0.10,afade=out:st=5.22:d=0.38[a2];"
        "[a1][a2]concat=n=2:v=0:a=1,volume=8dB[a]"
    )
    run([get_ffmpeg_exe(), "-loglevel", "error", "-y",
         "-i", TAKES / "before.avi", "-i", TAKES / "after.avi",
         "-filter_complex", graph, "-map", "[v]", "-map", "[a]",
         "-c:v", "libx264", "-crf", "16", "-preset", "fast",
         "-c:a", "aac", "-b:a", "224k", "-movflags", "+faststart", OUTPUT],
        check=True, cwd=ROOT / "godot/assets/fonts")


if __name__ == "__main__":
    main()
