# NCM Audio Toolkit

解密网易云音乐 `.ncm` 文件并转换音频格式的桌面工具。

## 功能

- 拖拽或选择 NCM 文件/文件夹
- 一键解密 + 格式转换（mp3 / flac / wav / aac / ogg / m4a 等）
- 可选比特率（64k ~ 320k）
- 自定义输出目录
- 实时进度日志

## 前置要求

- **ncmdump** — 在 PATH 中，或通过界面指定路径
- **ffmpeg** — 在 PATH 中，或通过界面指定路径

## 运行

```bash
pip install -r requirements.txt
python -m ncm_toolkit.gui
```

## 打包发布

```bash
pip install -r requirements.txt
python build.py
```

输出: `dist/ncm-toolkit.exe`（单文件，可直接双击运行）
