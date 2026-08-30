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

## 开发

环境搭建、运行调试、打包发布、CI 配置与目录结构详见 **[开发指南](DEVELOPMENT.md)**。

## License

本项目使用 [MIT License](LICENSE) 开源。

本项目使用的第三方工具各自遵循其原始许可证：
- **ncmdump** — MIT License（[taurusxin/ncmdump](https://github.com/taurusxin/ncmdump)）
- **ffmpeg** — LGPL/GPL（[ffmpeg.org](https://ffmpeg.org/)）
