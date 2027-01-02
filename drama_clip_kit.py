#!/usr/bin/env python3
"""DramaClipKit: turn a 60s short-drama script into clip prompts + ASS subtitles.

Zero dependencies, Python 3.9+.
Input format (one scene per line):
    [0-10] 林小满: 台词 | 画面描述
    [12-25 @14-19] 林小满: 台词 | 画面描述   # subtitle only 14-19s
    [38-50] 湿发女人: 看影子！ | 柜门外喊话
      第三个我: 她也没有影子                 # extra speaker, same clip
      @叠字 手机短信: 两个都别信              # post overlay, not a subtitle
    [50-60] | 无台词镜头，只写画面
Lines starting with # are comments. Speaker and visual are optional.
Indented sub-lines add speakers/overlays to the clip above; a sub-line
may start with @start-end for its own subtitle timing.
"""
import argparse, json, re, sys
from pathlib import Path

LINE = re.compile(r"^\[(?P<s>[\d.]+)-(?P<e>[\d.]+)(?:\s*@(?P<ss>[\d.]+)-(?P<se>[\d.]+))?\]\s*(?:(?P<who>[^:|]+):)?\s*(?P<text>[^|]*?)\s*(?:\|\s*(?P<visual>.*))?$")
SUB = re.compile(r"^\s+(?:@(?P<ss>[\d.]+)-(?P<se>[\d.]+)\s+)?(?P<overlay>@叠字\s*)?(?:(?P<who>[^:]+):)?\s*(?P<text>.*)$")
EMPTY_TEXT = {"", "（无台词）", "(无台词)", "无台词"}

def _timing(scene, ss, se, n):
    start = float(ss) if ss else scene["start"]
    end = float(se) if se else scene["end"]
    if end <= start: raise ValueError(f"line {n}: subtitle end must be after start")
    if start < scene["start"] or end > scene["end"]:
        raise ValueError(f"line {n}: subtitle timing outside clip {scene['start']:g}-{scene['end']:g}")
    return start, end

def parse(text):
    scenes=[]
    for n,raw in enumerate(text.splitlines(),1):
        if not raw.strip() or raw.strip().startswith("#"): continue
        if raw[:1] in " \t":
            if not scenes: raise ValueError(f"line {n}: sub-line before any clip")
            m=SUB.match(raw)
            if not m: raise ValueError(f"line {n}: bad sub-line: {raw.strip()}")
            sc=scenes[-1]
            start,end=_timing(sc,m["ss"],m["se"],n)
            who=(m["who"] or "").strip(); txt=m["text"].strip()
            if txt in EMPTY_TEXT: continue
            if m["overlay"]:
                sc["overlays"].append({"label":who,"text":txt,"start":start,"end":end})
            else:
                sc["subtitles"].append({"speaker":who,"text":txt,"start":start,"end":end})
            continue
        raw=raw.strip()
        m=LINE.match(raw)
        if not m: raise ValueError(f"line {n}: bad format: {raw}")
        s,e=float(m["s"]),float(m["e"])
        if e<=s: raise ValueError(f"line {n}: end must be after start")
        who=(m["who"] or "").strip(); txt=m["text"].strip()
        if txt in EMPTY_TEXT: who,txt="",""
        sc={"start":s,"end":e,"speaker":who,"text":txt,
            "visual":(m["visual"] or "").strip(),"subtitles":[],"overlays":[]}
        if txt:
            start,end=_timing(sc,m["ss"],m["se"],n)
            sc["subtitles"].append({"speaker":who,"text":txt,"start":start,"end":end})
        scenes.append(sc)
    scenes.sort(key=lambda x:x["start"])
    for a,b in zip(scenes,scenes[1:]):
        if b["start"]<a["end"]: raise ValueError(f"overlap: {a['end']} > {b['start']}")
    return scenes

def _ass_text(text):
    return text.replace("\\","\\\\").replace("{","\\{").replace("}","\\}").replace("\n","\\N")

def _ass_name(name):
    return name.replace(",","，").replace("\n"," ").strip()

def warnings(scenes,max_clip=15):
    out=[]
    for i,sc in enumerate(scenes,1):
        dur=sc["end"]-sc["start"]
        if dur>max_clip:
            out.append(f"clip {i} is {dur:g}s (>{max_clip:g}s), consider splitting")
        if i>1 and sc["start"]>scenes[i-2]["end"]:
            out.append(f"gap {scenes[i-2]['end']:g}-{sc['start']:g}s before clip {i}")
    return out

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
        subs=sc.get("subtitles") or ([{"speaker":sc["speaker"],"text":sc["text"],
            "start":sc["start"],"end":sc["end"]}] if sc["text"] else [])
        for sub in subs:
            rows.append(f"Dialogue: 0,{ts(sub['start'])},{ts(sub['end'])},Default,{_ass_name(sub['speaker'])},0,0,0,,{_ass_text(sub['text'])}")
    return head+"\n".join(rows)+"\n"

def to_prompts(scenes,style="竖屏9:16,720x1280,真人电影质感,无字幕无水印无可读文字"):
    out=[]
    for i,sc in enumerate(scenes,1):
        dur=sc["end"]-sc["start"]
        subs=sc.get("subtitles") or ([{"speaker":sc["speaker"],"text":sc["text"]}] if sc["text"] else [])
        line=" ".join(f"台词({x['speaker']}):「{x['text']}」" for x in subs) or "无台词"
        for ov in sc.get("overlays",[]):
            line+=f" 后期叠字({ov['label']},生成留空):「{ov['text']}」"
        out.append(f"## Clip {i} ({dur:g}s, {sc['start']:g}-{sc['end']:g}s)\n{style}。{sc['visual']} {line}\n")
    return "\n".join(out)

def main(argv=None):
    p=argparse.ArgumentParser(description="Short-drama script -> clip prompts + ASS subtitles")
    p.add_argument("script"); p.add_argument("-o","--out",default="out")
    p.add_argument("--style",default="竖屏9:16,720x1280,真人电影质感,无字幕无水印无可读文字")
    p.add_argument("--max-clip",type=float,default=15,help="warn if a clip is longer than this many seconds (default 15)")
    a=p.parse_args(argv)
    scenes=parse(Path(a.script).read_text(encoding="utf-8"))
    for w in warnings(scenes,a.max_clip):
        print(f"warning: {w}",file=sys.stderr)
    out=Path(a.out); out.mkdir(parents=True,exist_ok=True)
    (out/"subtitles.ass").write_text(to_ass(scenes),encoding="utf-8")
    (out/"prompts.md").write_text(to_prompts(scenes,a.style),encoding="utf-8")
    (out/"scenes.json").write_text(json.dumps(scenes,ensure_ascii=False,indent=2),encoding="utf-8")
    total=scenes[-1]["end"] if scenes else 0
    print(f"{len(scenes)} clips, total {total:g}s -> {out}/ (prompts.md, subtitles.ass, scenes.json)")
    return 0

if __name__=="__main__":
    sys.exit(main())
