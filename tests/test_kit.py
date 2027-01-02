import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from drama_clip_kit import parse, to_ass, to_prompts

def test_parse_and_outputs():
    s = parse("[0-10] A: 你好 | 画面一\n[10-20] B: 再见 | 画面二")
    assert len(s) == 2 and s[0]["speaker"] == "A"
    assert "你好" in to_ass(s) and "0:00:10.00" in to_ass(s)
    assert "Clip 2" in to_prompts(s)

def test_overlap_rejected():
    try:
        parse("[0-10] A: x | v\n[5-15] B: y | v"); assert False
    except ValueError: pass


def test_advanced():
    s = parse("[0-12] | 黑暗柜壁\n[12-25 @14-19] A: 台词 | 画面\n[38-50] B: 看影子 | 门外\n  @44-48 C: 她也没有影子\n  @叠字 手机短信: 两个都别信")
    assert len(s) == 3 and s[0]["text"] == ""
    ass = to_ass(s)
    assert "0:00:14.00,0:00:19.00" in ass and "0:00:44.00,0:00:48.00" in ass
    assert "两个都别信" not in ass
    prompts = to_prompts(s)
    assert "无台词" in prompts and "后期叠字(手机短信,生成留空):「两个都别信」" in prompts
    assert s[2]["overlays"][0]["text"] == "两个都别信"


def test_ass_escape_and_warnings():
    from drama_clip_kit import warnings
    s = parse("[0-20] A,B: 你{好} | 画面\n[30-35] C: 嗯 | 画面")
    ass = to_ass(s)
    assert "A，B" in ass and r"你\{好\}" in ass
    w = warnings(s)
    assert any("20s" in x for x in w) and any("gap 20-30s" in x for x in w)
    assert warnings(s, max_clip=25) == [x for x in w if "gap" in x]
    adv = parse("[0-12] | 黑\n[12-25 @14-19] A: 台词 | 画面")
    assert warnings(adv) == []

if __name__ == "__main__":
    test_parse_and_outputs(); test_overlap_rejected(); test_advanced(); test_ass_escape_and_warnings(); print("ok")
