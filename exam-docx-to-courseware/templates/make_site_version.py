# -*- coding: utf-8 -*-
"""【模板：用时复制到项目根目录，改 SRC/TMP/TARGET/BITRATE 即可】

生成本课件的「站点版」：单文件自包含 HTML（音频按 64 kbps 单声道重编码后内嵌为 data URI）。
时间范围取自 work/audio/segments.json 与 work/audio/questions/segments.json，
直接从**原音**重切一次编码，避免二次压缩。

为什么单独做一版：站点发布根目录里历来讲评页都是**平铺的单文件 HTML**（音频内嵌，26—34 MB），
学生端只下载一个文件；本地交付版仍保留原质量音频与独立分段文件。

输出：站点版/<卷名>讲评.html
"""
import base64, json, subprocess
from pathlib import Path

BASE = Path(__file__).resolve().parent
OUT = BASE / "out"
SRC = BASE / "work/sources/听力.mp3"
TMP = BASE / "work/site_audio"
FFMPEG = r"C:\Users\hyjhs\.workbuddy\ffmpeg-9.0.1\bin\ffmpeg.EXE"
TARGET = BASE / "站点版/国庆作业1听力讲评.html"
BITRATE = "64k"

TMP.mkdir(parents=True, exist_ok=True)
TARGET.parent.mkdir(parents=True, exist_ok=True)

ranges = {"full.mp3": (0.0, None)}
for kind, p in (("text", "work/audio/segments.json"),
                ("question", "work/audio/questions/segments.json")):
    data = json.loads((BASE / p).read_text(encoding="utf-8"))
    for s in data["segments"]:
        ranges[s["id"] + ".mp3"] = (s["start"], s["end"])

uris, raw = {}, 0
for name, (a, b) in ranges.items():
    f = TMP / name
    if not f.is_file():
        cmd = [FFMPEG, "-y", "-v", "error", "-ss", str(a), "-i", str(SRC)]
        if b is not None:
            cmd += ["-t", str(round(b - a, 3))]
        cmd += ["-vn", "-ac", "1", "-ar", "22050", "-c:a", "libmp3lame", "-b:a", BITRATE, str(f)]
        subprocess.run(cmd, check=True)
    data = f.read_bytes()
    raw += len(data)
    uris[name] = "data:audio/mpeg;base64," + base64.b64encode(data).decode()

html = (OUT / "index.html").read_text(encoding="utf-8")
hit = 0
for name, uri in uris.items():
    needle = '"audio/%s"' % name
    n = html.count(needle)
    assert n >= 1, "HTML 里找不到音频引用 %s" % name
    html = html.replace(needle, '"%s"' % uri)
    hit += n
assert not any('"audio/%s"' % n in html for n in uris), "仍有未内嵌的音频引用"
TARGET.write_text(html, encoding="utf-8")

print("内嵌音频 %d 处 / %d 个文件，音频 %.1f MB → 目标 %.1f MB"
      % (hit, len(uris), raw / 1048576, TARGET.stat().st_size / 1048576))
