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

if __name__ == "__main__":
    test_parse_and_outputs(); test_overlap_rejected(); print("ok")
