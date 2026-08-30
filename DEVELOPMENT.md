# 开发指南

面向开发者的环境搭建、运行、打包与项目结构说明。普通用户请直接看 [README](README.md) 下载安装。

## 环境

```bash
git clone https://github.com/z979054461/ncm-audio-toolkit.git
cd ncm-audio-toolkit
pip install -r requirements.txt
```

开发模式下需自行准备工具：
- 将 `ncmdump.exe` 放到项目根目录（或加入 PATH）
- 将 `ffmpeg.exe` 放到项目根目录（或加入 PATH）

### Python 依赖

| 包 | 用途 |
|---|------|
| `tkinterdnd2` | 拖拽支持 |
| `mutagen` | 音频标签读写 |
| `sv-ttk` | Sun Valley 主题（深/浅） |
| `numpy` | 频谱 FFT 计算 |
| `sounddevice` | 音频播放（内置 PortAudio） |
| `cffi` | sounddevice 依赖 |
| `pyinstaller` | 打包为 exe |

## 运行

```bash
python -m ncm_toolkit.gui
```

## 打包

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
- `release/AudioToolbox-Setup-*.exe` — 向导式安装程序（文件名须为 ASCII，中文名上传 Release 时会被净化）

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
