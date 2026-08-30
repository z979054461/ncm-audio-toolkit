# 音频工具箱

一个多功能音频处理桌面工具，内置 NCM 解码与 ffmpeg，开箱即用。

## 功能

| 功能 | 说明 |
|------|------|
| NCM 解码 | 解密网易云音乐 `.ncm` 文件，可选转码 |
| 格式转换 | mp3 / flac / wav / aac / ogg / m4a 等互转 |
| 视频提取音频 | 从 mp4 / mkv 等视频提取音轨 |
| 音频裁剪 | 按起止时间裁剪片段 |
| 音频合并 | 多段音频拼接成一个文件 |
| 音频信息 | 查看 / 编辑元数据标签（标题、艺术家、专辑） |

特性：拖拽文件、批量处理、可选比特率、实时日志。

## 面向小白用户

发布版把 `ncmdump` 和 `ffmpeg` 全部内置进单个可执行文件，用户**无需安装任何依赖、无需配置环境变量**，双击即用。安装程序额外提供快捷方式、卸载器，以及可选的「加入 PATH」。

## 开发运行

```bash
pip install -r requirements.txt
python -m ncm_toolkit.gui
```

> 开发模式下，把 `ncmdump.exe` 放到项目根目录（或加入 PATH）；`ffmpeg` 在 PATH 中即可。

## 一键打包发布（exe + 安装程序）

前置：安装 [Inno Setup 6](https://jrsoftware.org/isinfo.php)

```bash
winget install JRSoftware.InnoSetup
pip install -r requirements.txt
python make_release.py <ncmdump.exe路径> <ffmpeg.exe路径>
```

产物：
- `dist/audio-toolbox.exe` — 主程序（~13MB，不含工具）
- `release/音频工具箱-安装程序-1.0.0.exe` — 向导式安装程序（含全部工具）

安装程序会把主程序和 `ncmdump.exe`、`ffmpeg.exe` 一起装到目标目录，程序自动从同目录找到工具，**用户无需任何配置**。

只打包主程序 + 工具到 `dist/`（不生成安装程序）：

```bash
python build.py <ncmdump.exe路径> <ffmpeg.exe路径>
```

绿色单文件版（把工具内置进 exe，体积大，适合免安装分发）：

```bash
python build.py <ncmdump.exe路径> <ffmpeg.exe路径> --embed
```

## 目录结构

```
ncm_toolkit/
├── gui.py           # 主窗口（多 Tab）
├── base_tab.py      # Tab 基类（文件列表/日志/线程）
├── decrypt.py       # NCM 解密（ncmdump）
├── convert.py       # 格式转换（ffmpeg）
├── extract.py       # 视频提取音频
├── trim.py          # 音频裁剪
├── merge.py         # 音频合并
├── tags.py          # 元数据读写（mutagen）
├── paths.py         # 工具定位（同目录/缓存/内置）
└── tabs/            # 6 个功能 Tab
installer/
└── ChineseSimplified.isl  # Inno Setup 简体中文
installer.iss        # 安装脚本
build.py             # PyInstaller 打包
make_release.py      # 一键发布（exe + 安装程序）
```
