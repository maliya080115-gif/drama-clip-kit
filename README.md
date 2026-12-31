# DramaClipKit 🎬

把 60 秒短剧分镜脚本，一键拆成 **AI 视频生成提示词 + ASS 字幕 + 场景 JSON**。零依赖，Python 3.9+ 单文件。

做 AI 短剧最烦的不是生成，是把分镜、台词、字幕时机对齐。DramaClipKit 用一种极简脚本格式解决它：

```text
[0-10] 林小满: 她不是三天后的你。 | 雨夜老公寓,衣柜门开一条缝,门左柜右
[10-25] 林小满: 衣柜里只能留一个人。 | 三人同脸对峙,冷青色调
```

## 用法

```bash
python3 drama_clip_kit.py examples/episode.txt -o out
# -> out/prompts.md      每条片段的生成提示词(带统一规格)
# -> out/subtitles.ass   竖屏720x1280安全区字幕
# -> out/scenes.json     结构化场景数据
```

自定义统一规格：

```bash
python3 drama_clip_kit.py episode.txt --style "竖屏9:16,1080x1920,国漫画风,无字幕无水印"
```

## 特性

- 自动校验：时间重叠、结束早于开始、格式错误都会报错并指出行号
- 字幕为 ASS 格式，底部安全区，适配竖屏短剧
- 提示词自动拼统一规格（同脸、左右关系写进画面描述即可）
- 零依赖，单文件，拷走就能用

## 测试

```bash
python3 -m pytest tests/ -q   # 或 python3 tests/test_kit.py
```

## License

MIT
