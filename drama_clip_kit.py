#!/usr/bin/env python3
"""DramaClipKit: turn a 60s short-drama script into clip prompts + ASS subtitles.

Zero dependencies, Python 3.9+.
Input format (one scene per line):
    [0-10] 林小满: 台词 | 画面描述
Lines starting with # are comments. Speaker and visual are optional.
"""
import argparse, json, re, sys
from pathlib import Path

LINE = re.compile(r"^\[(?P<s>[\d.]+)-(?P<e>[\d.]+)\]\s*(?:(?P<who>[^:|]+):)?\s*(?P<text>[^|]*?)\s*(?:\|\s*(?P<visual>.*))?$")

def parse(text):
    scenes=[]
    for n,raw in enumerate(text.splitlines(),1):
        raw=raw.strip()
        if not raw or raw.startswith("#"): continue
        m=LINE.match(raw)
        if not m: raise ValueError(f"line {n}: bad format: {raw}")
        s,e=float(m["s"]),float(m["e"])
        if e<=s: raise ValueError(f"line {n}: end must be after start")
        scenes.append({"start":s,"end":e,"speaker":(m["who"] or "").strip(),
                       "text":m["text"].strip(),"visual":(m["visual"] or "").strip()})
    scenes.sort(key=lambda x:x["start"])
    for a,b in zip(scenes,scenes[1:]):
        if b["start"]<a["end"]: raise ValueError(f"overlap: {a['end']} > {b['start']}")
    return scenes

def ts(sec):
    h=int(sec//3600); m=int(sec%3600//60); s=sec%60
    return f"{h}:{m:02d}:{s:05.2f}"

def to_ass(scenes,title="DramaClipKit"):
    head=f"""[Script Info]
Title: {title}
ScriptType: v4.00+
PlayResX: 720
PlayResY: 1280

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, OutlineColour, BackColour, Bold, Outline, Shadow, Alignment, MarginL, MarginR, MarginV
Style: Default,Microsoft YaHei,42,&H00FFFFFF,&H00000000,&H64000000,1,3,1,2,40,40,90

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    rows=[]
    for sc in scenes:
        if not sc["text"]: continue
        rows.append(f"Dialogue: 0,{ts(sc['start'])},{ts(sc['end'])},Default,{sc['speaker']},0,0,0,,{sc['text']}")
    return head+"\n".join(rows)+"\n"

def to_prompts(scenes,style="竖屏9:16,720x1280,真人电影质感,无字幕无水印无可读文字"):
    out=[]
    for i,sc in enumerate(scenes,1):
        dur=sc["end"]-sc["start"]
        line=f"台词({sc['speaker']}):「{sc['text']}」" if sc["text"] else "无台词"
        out.append(f"## Clip {i} ({dur:g}s, {sc['start']:g}-{sc['end']:g}s)\n{style}。{sc['visual']} {line}\n")
    return "\n".join(out)

def main(argv=None):
    p=argparse.ArgumentParser(description="Short-drama script -> clip prompts + ASS subtitles")
    p.add_argument("script"); p.add_argument("-o","--out",default="out")
    p.add_argument("--style",default="竖屏9:16,720x1280,真人电影质感,无字幕无水印无可读文字")
    a=p.parse_args(argv)
    scenes=parse(Path(a.script).read_text(encoding="utf-8"))
    out=Path(a.out); out.mkdir(parents=True,exist_ok=True)
    (out/"subtitles.ass").write_text(to_ass(scenes),encoding="utf-8")
    (out/"prompts.md").write_text(to_prompts(scenes,a.style),encoding="utf-8")
    (out/"scenes.json").write_text(json.dumps(scenes,ensure_ascii=False,indent=2),encoding="utf-8")
    total=scenes[-1]["end"] if scenes else 0
    print(f"{len(scenes)} clips, total {total:g}s -> {out}/ (prompts.md, subtitles.ass, scenes.json)")
    return 0

if __name__=="__main__":
    sys.exit(main())
