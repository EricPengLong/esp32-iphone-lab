# ESP32-S3 控制 iPhone：真机自动化实验室

> 配套图文实录：[用 ESP32-S3 控制 iPhone：从自动跳一跳到闲置手机变现探索](https://pltop.cn/archive/184.html)（10 章 · 8 张配图 · 3 张数据表，完整 Markdown 与 PDF 见 [`docs/`](docs/)）

用一块约 6 美元的 ESP32-S3 配合一台未越狱的 iPhone，把「看画面 → 算落点 → 物理按压 → 复核结果」整条闭环留在 Mac 本地完成。不越狱、不开开发者模式、内循环不消耗大模型 Token。

这个仓库开源的是**实测代码快照与完整实践记录**，不是「闲置手机自动赚钱」的成品：技术链路已经跑通，商业收益尚未验证，文中有明确区分。

## 实测结果

| 阶段 | 结果 |
|---|---|
| 光标校准 | 三批各 36 次纯移动，平均误差 1.35 / 1.28 / 1.17 pt；无点击，不能推断游戏成功率 |
| 连续跳跃 A | 616 分起跳，第 42 跳达到 1000 分（旧版到分即停） |
| 连续跳跃 B | 1580 分起跳，50 次确认得分后到 1872 分；第 51 跳后出现结算页，仍须人工开局 |
| 视觉循环 | 上游 Rust 局部视觉处理约 6.8 ms；一次完整操作还含投屏、等待稳定与确认，不能等同单跳耗时 |
| 本地按压公式 | `按压时长(ms) ≈ 2.65 × 直线距离(px) + 65`，固定按压坐标 `(255, 240) pt`，仅适用于本次 498×1080 投屏 / 430×932 pt 映射 |

详细失败复盘、两次「未识别」的不同成因、以及商业模式的筛选取舍，见 [图文实录 Markdown](docs/ESP32-S3控制iPhone实录.md)。

## 目录结构

```
.
├── TapveoLocal/                  # 2026-12-17 整理的可运行本地快照（已脱敏，47 个文件）
│   ├── Jump.command              # 日常入口：双击进入连续跳跃模式
│   ├── LocalInspect.command      # 只读页面识别
│   ├── LocalCheckin.command      # 签到试验（会实际操作手机）
│   ├── Build.command / Test.command
│   ├── work/arena/               # Rust 棋盘检测器（棋子、平台、计分与结算判定）
│   ├── work/local/               # Python 流程编排 + Swift Vision OCR
│   ├── experiments/              # 早期实验存档，仅作查阅，不是启动入口
│   └── docs/测试摘要.md           # 原始日志索引与验证等级说明
├── docs/
│   ├── ESP32-S3控制iPhone实录.md  # 10 章图文实录（含 8 张配图与 3 张表）
│   ├── ESP32-S3控制iPhone实录.pdf # 原版 PDF
│   └── images/                    # 实录中的 8 张图
├── LICENSE                       # Apache-2.0
└── NOTICE                        # 上游项目归属与第三方依赖说明
```

## 工作原理

```
iPhone ──AirPlay 镜像──▶ UxPlay / GStreamer ──127.0.0.1:7123 JPEG 帧流──▶ Mac 本地视觉识别
   ▲                                                                              │
   └── USB HID（ESP32-S3）◀── 局域网 7777 端口 · Rust iphone-mcp ─────────────────┘
```

- **眼睛**：iPhone 通过 AirPlay 投屏到 Mac，本地 Rust 检测器追踪辅助触控红色圆环，Python 负责棋盘轮廓与距离计算。
- **手**：ESP32-S3 枚举为标准 USB HID 鼠标/键盘，手机侧零安装。
- **大脑**：全部决策在 Mac 本地完成，大模型不进入逐跳内循环。

## 运行前提

`TapveoLocal` 是一个**快照包**，不含固件刷写环境、上游主程序、第三方应用二进制和个人配对密钥。要实际运行，需自行准备：

1. 已按 [tapveo/core](https://github.com/tapveo/core) 说明刷写并配对的 ESP32-S3（本次使用版本 `9022420`），以及 `~/.config/iphone-mcp/` 下的 `config.toml`、`motion.toml`、`token`。
2. 上游 Rust 主机程序 `iphone-mcp`（在 `tapveo/host` 执行 `cargo build --release -p iphone-mcp`），或用 `TAPVEO_HOME` 指向已有目录。
3. AirPlay 投屏帧流（UxPlay + GStreamer，监听 `127.0.0.1:7123`）；已有连续 JPEG 帧流可直接复用。
4. Apple Silicon Mac、macOS、系统 Python 3、Xcode Command Line Tools；现成二进制 `bin/jump` 与 `work/local/reader` 仅面向 Apple Silicon。
5. 本机投屏 `498 × 1080` 像素、控制映射 `430 × 932 pt`。其他比例需重新适配。

依赖目录查找顺序：`TAPVEO_HOME` → 项目下 `deps` → 上层目录中的 `new-chat`。运行会**真实操作手机**，请先退出占用设备的其他 MCP 客户端，不要同时启动两份跳跃程序；停止后检查结算页与日志，避免重复按压。

```bash
cd TapveoLocal
./Test.command        # 只跑离线回归测试，不碰设备
./LocalInspect.command # 只读识别页面
./Jump.command        # 连上投屏与设备后再双击，会实际长按
```

## 关于商业收益

文章第 7–10 章调研了游戏装备交易、AWS Device Farm、uTest 被动采集、Acurast 算力、Nielsen 样本等方向，并给出一份尚未执行的 72 小时最小验证方案。**目前没有一笔可核实的现金收入**；表中的价格、费率与招募条件均为调研时的公开信息，可能已变化，不构成投资或经营建议。

## 许可与归属

- 本仓库中的自整理快照、脚本与图文实录采用 [Apache-2.0](LICENSE)。
- 上游 [tapveo/core](https://github.com/tapveo/core) 由原作者以 Apache-2.0 发布，本仓库未复制其源码，仅作为运行时依赖引用；其文档摘录见 `TapveoLocal/docs/Tapveo-LICENSE.txt` 与 [NOTICE](NOTICE)。
- AirMirror-Monterey.app、UxPlay、GStreamer 等第三方二进制与运行时凭据均**未**随仓库分发，请按各自许可自行获取。

作者：[EricPeng](https://github.com/EricPengLong) · 个人站：https://pltop.cn
