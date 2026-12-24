import os, sys, subprocess, tempfile, shutil

def tool(name):
    p = os.path.join(getattr(sys, "_MEIPASS", ""), name + ".exe")
    if os.path.exists(p): return p
    if name == "ffmpeg":
        import imageio_ffmpeg; return imageio_ffmpeg.get_ffmpeg_exe()
    return shutil.which(name)

def download(url, folder):
    import yt_dlp
    opts = {"outtmpl": os.path.join(folder, "%(id)s.%(ext)s"), "noplaylist": True,
            "format": "bv*[height<=1080]+ba/b", "merge_output_format": "mp4",
            "ffmpeg_location": tool("ffmpeg")}
    if tool("deno"): opts["js_runtimes"] = {"deno": {"path": tool("deno")}}
    with yt_dlp.YoutubeDL(opts) as y:
        info = y.extract_info(url)
        return info["requested_downloads"][0]["filepath"]

def transcribe(path, lang, task, size, progress):
    from faster_whisper import WhisperModel
    def run(device, ctype):
        model = WhisperModel(size, device=device, compute_type=ctype)
        segs, info = model.transcribe(path, language=lang, task=task, word_timestamps=True, vad_filter=True)
        out = []
        for s in segs:
            out.append({"start": s.start, "end": s.end, "text": s.text.strip(),
                        "words": [[w.start, w.end, w.word.strip()] for w in s.words or []]})
            progress(min(99, int(100 * s.end / info.duration)))
        return out
    try: return run("cuda", "float16")
    except Exception: return run("cpu", "int8")

def find_clips(segs, min_len=25, max_len=60):
    """Split at sentence ends / pauses, then rank by simple hook signals."""
    clips, cur = [], []
    for i, s in enumerate(segs):
        cur.append(s)
        length = s["end"] - cur[0]["start"]
        nxt = segs[i + 1] if i + 1 < len(segs) else None
        boundary = s["text"].endswith((".", "?", "!", "।")) or (nxt and nxt["start"] - s["end"] > 0.8)
        if not nxt or (length >= min_len and boundary) or nxt["end"] - cur[0]["start"] > max_len:
            dur = max(length, 1)
            text = " ".join(x["text"] for x in cur)
            score = len(text.split()) / dur + text.count("?") + text.count("!")
            if length >= 8:
                clips.append({"start": cur[0]["start"], "end": s["end"], "title": text[:60], "score": score})
            cur = []
    return sorted(clips, key=lambda c: -c["score"])

def stamp(t):
    c = int(round(t * 100))
    return f"{c//360000}:{c//6000%60:02}:{c//100%60:02}.{c%100:02}"

def make_ass(segs, start, end, animated):
    head = """[Script Info]
ScriptType: v4.00+
PlayResX: 1080
PlayResY: 1920

[V4+ Styles]
Format: Name,Fontname,Fontsize,PrimaryColour,OutlineColour,Bold,BorderStyle,Outline,Alignment,MarginL,MarginR,MarginV,Encoding
Style: D,Nirmala UI,78,&H00FFFFFF,&H00000000,1,1,5,2,80,80,420,1

[Events]
Format: Layer,Start,End,Style,Text
"""
    words = [w for s in segs for w in s["words"] if w[1] > start and w[0] < end]
    ev = []
    def add(a, b, text):
        a, b = max(a, start) - start, min(b, end) - start
        if b > a: ev.append(f"Dialogue: 0,{stamp(a)},{stamp(b)},D,{text}")
    for i in range(0, len(words), 4):
        g = words[i:i + 4]
        clean = [w[2].replace("{", "").replace("}", "") for w in g]
        if not animated:
            add(g[0][0], g[-1][1], " ".join(clean)); continue
        for k, w in enumerate(g):
            line = " ".join("{\\c&H00E5FF&}" + t + "{\\c&HFFFFFF&}" if j == k else t for j, t in enumerate(clean))
            add(w[0], g[k + 1][0] if k + 1 < len(g) else w[1], line)
    return head + "\n".join(ev) + "\n"

def export(video, segs, clip, out, captions=True, animated=True, vertical=True):
    video, out = os.path.abspath(video), os.path.abspath(out)
    with tempfile.TemporaryDirectory() as tmp:
        vf = ["scale=1080:1920:force_original_aspect_ratio=increase", "crop=1080:1920", "setsar=1"] if vertical else []
        if captions:
            with open(os.path.join(tmp, "c.ass"), "w", encoding="utf-8") as f:
                f.write(make_ass(segs, clip["start"], clip["end"], animated))
            vf.append("ass=c.ass")
        for enc in (["h264_nvenc", "-cq", "21"], ["libx264", "-crf", "20"]):
            cmd = [tool("ffmpeg"), "-y", "-ss", str(clip["start"]), "-i", video,
                   "-t", str(clip["end"] - clip["start"])]
            if vf: cmd += ["-vf", ",".join(vf)]
            cmd += ["-c:v", *enc, "-pix_fmt", "yuv420p", "-c:a", "aac", out]
            r = subprocess.run(cmd, cwd=tmp, capture_output=True, text=True, errors="replace",
                               creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
            if r.returncode == 0: return out
        raise RuntimeError(r.stderr[-800:])
