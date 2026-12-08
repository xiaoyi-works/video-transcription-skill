# 视频转写与口播校对

把一条小红书、抖音视频，或电脑里的录屏、采访、播客交给 Codex，就能从真实音轨整理出**逐字稿（TXT）**和**带时间轴的字幕（SRT）**。适合拿自己的口播做字幕，也适合拆解参考视频：可以从一句话的时间戳回到原片，核对产品名、数字和听不清的词。

## 装好后，直接这样说

把视频文件拖进 Codex，或者粘贴完整分享链接，然后按需要选一句。

| 我想做什么 | 可以直接发给 Codex 的话 |
| --- | --- |
| 给自己的录屏配字幕 | 用视频转写 Skill 处理这个录屏，给我校对后的逐字稿和 SRT 字幕，保留原话。 |
| 提取一条短视频的口播 | 用视频转写 Skill 提取这条视频的口播。品牌名对照画面核一遍，听不清的地方带上时间戳。［在这里粘贴分享链接］ |
| 用两条参考做自己的稿子 | 分别转写这两条视频，把两份原文并排放，再写一版面向 AI 工具新手的口播。给我三个标题，把“我的改动”一栏留空。 |

转写和改写可以分开做。默认交付保留原话的校对稿。要求二创时，助手还可以整理开头、完整口播、封面标题、发布正文和标签。

## 第一次安装

本地转写使用 MLX Whisper。下面的步骤适用于 **Apple 芯片的 Mac（M 系列）**，需已安装 Git、Python 3.11 和 Codex。首次安装依赖、下载模型需要联网，之后本地音视频可离线识别。

**1. 把 Skill 放进 Codex 的个人技能目录。** 在终端执行：

```bash
mkdir -p "$HOME/.agents/skills"
git clone https://github.com/xiaoyi-works/video-transcription-skill.git "$HOME/.agents/skills/video-transcription-skill"
cd "$HOME/.agents/skills/video-transcription-skill"
```

**2. 创建 Python 环境，下载默认中文转写使用的 large-v3 模型。** 模型只需下载一次。脚本会在下方指定的 Hugging Face 缓存目录查找权重。

```bash
python3.11 -m venv .venv
.venv/bin/python -m pip install mlx-whisper yt-dlp numpy imageio-ffmpeg huggingface-hub
.venv/bin/python -c "from huggingface_hub import snapshot_download; from pathlib import Path; snapshot_download('mlx-community/whisper-large-v3-mlx', cache_dir=str(Path.home()/'.cache/huggingface/hub'))"
.venv/bin/python scripts/media.py doctor
```

**3. 在 Codex 新开一个对话。** 输入 `$video-transcription-skill` 选择技能，附上视频文件或链接，再发上面的示例指令。如果从网页下载了 ZIP，也可以解压后在 Codex 中打开该文件夹，让它读取 [SKILL.md](SKILL.md) 并按上述步骤配置环境。

## 结果在哪里

默认放在当前用户的 `~/Documents/video-transcripts/` 下，每条素材单独建目录，结果在其中的 `transcript/`。用 Codex 操作时，也可以直接要求它把结果存到指定位置。

| 文件 | 用途 |
| --- | --- |
| `clean.txt`、`clean.srt` | 助手完成校对后的交付稿。TXT 用来读和编辑，SRT 可导入剪辑软件。 |
| `out.txt`、`out.srt` | 原始机器转写和分段字幕，保留作对照。 |
| `result.json`、`review.json` | 识别分段、时间戳，以及建议回听的低置信度或疑似重复片段。 |
| `corrections.json`、`proofreading.json` | 逐条修改依据、校对进度和仍待确认的词。 |

命令行只跑 `transcribe` 时，校对状态会是 `pending`。要拿到 `clean.srt`，请让 Codex 继续按 Skill 校对。遇到无法确认的词，交付稿会保留时间标记，便于回听。

## 在终端使用

以下命令都在仓库根目录运行。把示例文件路径或分享链接替换成自己的。

```bash
# 本地文件，默认按中文识别
.venv/bin/python scripts/media.py transcribe "/实际路径/录屏.mp4"

# 指定语言、结果目录和术语表。术语表是 UTF-8 文本，最多 600 字符
.venv/bin/python scripts/media.py transcribe "/实际路径/访谈.m4a" \
  --language auto --terms-file "/实际路径/术语.txt" --output "./访谈结果"

# 平台链接先下载，接着用上一步返回的 file 和 job 路径转写
.venv/bin/python scripts/media.py download "完整分享链接或含链接的分享文案"
.venv/bin/python scripts/media.py transcribe "上一步返回的 file 路径" --output "上一步返回的 job 路径"
```

**平台链接打不开怎么办？** 下载取决于平台是否向当前会话提供视频。遇到登录要求，可让助手使用你已登录的浏览器打开原帖，也可以把本地视频直接拖进来。纯图文帖子可按图片整理文字，结果会标注为 OCR。[浏览器取材说明](references/browser-download.md)

**还有哪些可选功能？** 已有飞书妙记账号和相应权限时，可以明确要求使用云端转写。有脚本创作需求时，可查看完整参考对照表和改写模板。[飞书妙记](references/feishu.md) · [脚本模板](references/script-template.md)
