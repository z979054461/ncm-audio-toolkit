# 音频工具箱 (Audio Toolbox)

[![Python](https://img.shields.io/badge/Python-3.10+-blue.svg)](https://www.python.org/)
[![License](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)
[![Platform](https://img.shields.io/badge/Platform-Windows-lightgrey.svg)](https://www.microsoft.com/windows)

面向普通用户的开源音频处理桌面工具。拖拽即用，无需安装任何依赖或配置环境变量。

**关键词**：音频处理 · NCM 解码 · 格式转换 · 音频裁剪 · 音频合并 · 频谱可视化 · 标签编辑 · 拖拽操作 · ffmpeg · Python · tkinter

## 截图

![深色主题主界面](assets/screenshots/app-dark.png)

## 功能

| 功能 | 说明 |
|------|------|
| NCM 解码 | 解密网易云音乐 `.ncm` 文件，可选转码为 mp3/flac/wav |
| 格式转换 | mp3 / flac / wav / aac / ogg / m4a / wma / opus 互转，可选比特率 |
| 视频提取音频 | 从 mp4 / mkv / avi 等视频文件提取音轨 |
| 音频裁剪 | 频谱可视化 + 拖动起止手柄选取片段，内置播放器实时预览 |
| 音频合并 | 多段音频拼接为一个文件，自动重编码保证兼容 |
| 音频信息 | 查看格式/时长/比特率，编辑标题/艺术家/专辑标签 |

特性：拖拽文件到列表、批量处理、实时日志、深色/浅色主题切换（自动记忆）、手型光标反馈。

## 快速开始

1. 前往 [Releases](../../releases) 下载最新安装程序
2. 双击运行，按向导安装
3. 启动「音频工具箱」，拖入文件即可使用

程序内置 `ncmdump` 和 `ffmpeg`，**无需额外安装任何工具**。

## 外部依赖与致谢

本项目的核心能力依赖以下开源项目：

| 项目 | 用途 | 许可证 | 链接 |
|------|------|--------|------|
| **ncmdump** | NCM 文件解密 | MIT | [taurusxin/ncmdump](https://github.com/taurusxin/ncmdump) |
| **ffmpeg** | 音频解码/编码/裁剪/合并 | LGPL/GPL | [ffmpeg.org](https://ffmpeg.org/) |

Python 依赖：

| 包 | 用途 |
|---|------|
| `tkinterdnd2` | 拖拽支持 |
| `mutagen` | 音频标签读写 |
| `sv-ttk` | Sun Valley 深色主题 |
| `numpy` | 频谱 FFT 计算 |
| `sounddevice` | 音频播放（内置 PortAudio） |
| `cffi` | sounddevice 依赖 |
| `pyinstaller` | 打包为 exe |

## 开发

### 环境

```bash
git clone https://github.com/z979054461/ncm-audio-toolkit.git
cd ncm-audio-toolkit
pip install -r requirements.txt
```

开发模式下需自行准备工具：
- 将 `ncmdump.exe` 放到项目根目录（或加入 PATH）
- 将 `ffmpeg.exe` 放到项目根目录（或加入 PATH）

### 运行

```bash
python -m ncm_toolkit.gui
```

### 打包

只生成 exe（不含安装程序）：

```bash
python build.py <ncmdump.exe路径> <ffmpeg.exe路径>
```

绿色单文件版（工具内置进 exe）：

```bash
python build.py <ncmdump.exe路径> <ffmpeg.exe路径> --embed
```

一键生成 exe + 安装程序（需先安装 [Inno Setup 6](https://jrsoftware.org/isinfo.php)）：

```bash
winget install JRSoftware.InnoSetup
python make_release.py <ncmdump.exe路径> <ffmpeg.exe路径>
```

产物：
- `dist/audio-toolbox.exe` — 主程序
- `release/音频工具箱-安装程序-*.exe` — 向导式安装程序

## GitHub Actions

项目配置了 CI 工作流（`.github/workflows/build.yml`），支持：

- **Tag 触发**：推送 `v*` 标签时自动构建并发布
- **手动触发**：在 Actions 页面点击 "Run workflow" 手动构建

构建流程：
1. 检出代码
2. 安装 Python 3.12 和依赖
3. 下载 ncmdump 和 ffmpeg
4. 运行 `make_release.py` 生成安装程序
5. 上传产物到 Release

## 目录结构

```
ncm-audio-toolkit/
├── ncm_toolkit/
│   ├── gui.py              # 主窗口（侧边栏 + 多 Tab）
│   ├── base_tab.py          # Tab 基类（文件列表/日志/线程/拖拽）
│   ├── player.py            # 音频播放引擎（ffmpeg→PCM→sounddevice）
│   ├── spectrum_canvas.py   # 频谱可视化控件（可拖动裁剪手柄）
│   ├── decrypt.py           # NCM 解密（ncmdump）
│   ├── convert.py           # 格式转换（ffmpeg）
│   ├── extract.py           # 视频提取音频
│   ├── trim.py              # 音频裁剪
│   ├── merge.py             # 音频合并
│   ├── tags.py              # 元数据读写（mutagen）
│   ├── paths.py             # 工具定位（同目录/缓存/内置）
│   ├── theme.py             # 深/浅双主题配色与偏好持久化
│   └── tabs/                # 6 个功能 Tab
├── assets/                  # 图标与截图资源
├── installer/               # Inno Setup 语言文件
├── .github/workflows/       # CI 工作流
├── build.py                 # PyInstaller 打包
├── make_release.py          # 一键发布（exe + 安装程序）
├── make_icon.py             # 图标生成（自动去边框）
├── installer.iss            # Inno Setup 安装脚本
├── audio-toolbox.spec       # PyInstaller spec
└── requirements.txt         # Python 依赖
```

## License

本项目使用 [MIT License](LICENSE) 开源。

本项目使用的第三方工具各自遵循其原始许可证：
- **ncmdump** — MIT License（[taurusxin/ncmdump](https://github.com/taurusxin/ncmdump)）
- **ffmpeg** — LGPL/GPL（[ffmpeg.org](https://ffmpeg.org/)）
