# 可选的飞书妙记转写

本地音轨识别是默认方式。用户明确选择飞书妙记后，才将其指定的素材上传至飞书。此路径需要已安装的 `lark-cli`、可用的用户登录、云盘和妙记权限。先运行 `lark-cli whoami --as user` 核对账号，再查看当前 CLI 的命令帮助。

```bash
lark-cli drive +upload --as user --file "./视频.mp4" --name "视频.mp4"
lark-cli minutes +upload --as user --file-token "上一步返回的 file_token"
lark-cli vc +notes --as user --minute-tokens "妙记 token" --output-dir "./minutes"
```

第一步返回云盘文件 token，第二步创建妙记并返回地址，从该地址取得妙记 token。处理可能需要一段时间，查询同一个任务即可。保存返回的文字稿和时间信息，分清逐字稿、会议摘要和关键词。缺少权限时向用户说明当前进度，可继续使用本地流程。
