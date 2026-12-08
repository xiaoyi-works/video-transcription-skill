---
name: video-transcription-skill
description: 视频转写与口播校对。用户要求提取小红书、抖音或本地音视频的逐字稿、时间轴字幕、术语校对，或基于转写改写口播时使用。采用本地 MLX Whisper，可按需使用飞书妙记。
---

# 视频转写与口播校对

## 准备与范围

以当前 SKILL.md 所在目录为工作目录，优先使用该目录的 `.venv/bin/python`。首次安装参见 [README](README.md)。运行 `.venv/bin/python scripts/media.py doctor` 核对依赖、FFmpeg 和默认模型。模型需要提前缓存。已有合适 Python 环境时可使用其解释器。

用户只要逐字稿时，交付经过校对的原话与字幕。明确要求仅提供原始机器稿时保留原始识别并说明状态。用户要求写脚本或完整创作流程时，再继续执行改写。

## 获取素材

- 本地音视频直接复用源文件。用户给出笔记时，读取指定笔记并核对实际音视频附件。
- 小红书或抖音分享文案保留完整链接。运行 `.venv/bin/python scripts/media.py download "完整分享文案"`，读取最后返回的 `file` 和 `job`。脚本会保留元信息。
- 下载失败时先辨认是登录要求、媒体不可用还是图文帖子。按 [浏览器取材说明](references/browser-download.md) 处理。如果无法取得真实音轨，请用户提供源视频。
- 纯图文按图片顺序提取可见文字，区分 OCR 和帖子描述。视频的逐字稿必须来自音轨。

## 本地转写

```bash
.venv/bin/python scripts/media.py transcribe "/实际路径/素材.mp4"
```

平台下载后加 `--output "上一步返回的 job 路径"` 将结果与素材归在一起。默认中文，自动识别语言用 `--language auto`。相关品牌、人名或产品名可放入 UTF-8 术语文件，使用 `--terms-file "术语.txt"`，最多 600 字符。提示词只写有依据的术语。

默认 `--model accurate` 读取 `mlx-community/whisper-large-v3-mlx`。另外支持 `balanced`（`mlx-community/whisper-large-v3-turbo`）和 `fast`（`mlx-community/whisper-small-mlx`），选用前先缓存对应模型。默认结果目录为 `~/Documents/video-transcripts/` 下的独立任务目录。已有输出请选新目录，保留历史版本。

## 全文校对与交付

1. 读取 `transcript/result.json` 的所有分段和 `review.json` 的全部提示。对照音轨时长检查开头、中间和结尾，找出疑似漏转、重复或错误分段。通读全文核对术语、同音字、品牌、人名、版本、数字及单位。
2. 有疑问的片段回到对应音轨和画面核对。画面文字只用于核实说过的内容。保留讲者口误、重复和口语表达，有必要时另注。听不清处在交付稿中标为 `[待核：候选词，时间]` 或 `[听不清，时间]`。
3. 准备一个 JSON 数组，每项包含从 0 开始的 `segment_index`、该段中唯一的原文 `old`、替换文本 `new` 和证据 `evidence`。即使无需修改，也可传空数组 `[]` 生成校对版。

```bash
.venv/bin/python scripts/apply_review.py "/任务目录/transcript" "/任务目录/edits.json"
```

4. 交付 `clean.txt` 和 `clean.srt`。保留原始 `out.txt`、`out.srt` 和 `result.json`。脚本生成 `corrections.json`，助手需另行更新 `proofreading.json`，记录检查范围、复核依据、修改数与未决项，并将状态写为 `completed` 或 `completed_with_uncertainties`。如已有校对稿，给脚本指定新的 `--output-dir` 并将本轮状态记录在新目录。交付时说清实际听核范围。

## 按需扩展

用户指定飞书妙记时，按 [飞书说明](references/feishu.md) 执行。要求二创时，按 [脚本模板](references/script-template.md) 整理参考逐字稿、AI 改写、标题及发布文案。多条参考逐条保留，给用户自己的改动留空。

默认在本地交付。仅按用户指定目标写入 Obsidian、飞书、语雀或已有项目看板，先核对连接、目标目录和权限。复制附件并检查引用，保留源文件。
