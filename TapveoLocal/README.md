# TapveoLocal · iPhone 本地自动化

整理于 2026-12-17。当前维护入口为 Jump.command。运行时的棋盘定位、时长估计、按压和验证都在本机完成，无需模型 API。运行会实际操作手机。

## 在原 Mac 使用

1. 保留此前的 new-chat 目录和已校准配置。展开项目，先退出占用设备的其他 MCP 客户端。不要同时启动两份跳跃程序。
2. 打开辅助触控和红色圆环，关闭停留控制，保持竖屏。双击 Jump.command。若镜像未连接，在 iPhone 控制中心选择 iphone-mcp-PC。
3. 手动进入微信跳一跳并开始一局。停在棋盘，程序识别稳定后自动长按。运行中不要切换应用。按 Ctrl+C 停止。无法确认结果时，不重复按压。遇到结算请手动开始下一局，再启动脚本。
4. 本轮日志在 work/local/jump-continuous.log，下一次运行会覆盖。结算或落地异常时尝试保存 work/local/last-jump-board.png。对外分享前请移除日志、棋盘及运行中产生的设备信息。

## 迁移环境

本包为项目快照，未包含 ESP32-S3 固件刷写环境、Tapveo 上游主程序、约 515 MB 的 AirMirror 应用和个人配对密钥。现成二进制面向 Apple Silicon Mac。需要 macOS、系统 Python 3、USB HID 路由、已配对的 ESP32-S3、498 × 1080 投屏及 430 × 932 pt 映射。其他比例需重新适配。

依赖目录依次使用 TAPVEO_HOME 指向的文件夹、项目下的 deps、上层目录中可找到的 new-chat。该目录内需要以下内容：

- tapveo/host/target/release/iphone-mcp。上游 https://github.com/tapveo/core ，本次版本 9022420。可进入上游 host 执行 cargo build --release -p iphone-mcp。
- AirMirror-Monterey.app/Contents/MacOS/uxplay 及应用附带的 GStreamer。若已有 127.0.0.1:7123 的连续 JPEG 帧流，可复用。
- 用户主目录的 ~/.config/iphone-mcp/ 中需要 config.toml、motion.toml、token。按上游说明重新配对校准。默认地址 iphone-mcp.local:7777，跳跃脚本允许设置 JUMP_ADDR。

如需重建，安装 Rust、Cargo 和 Xcode Command Line Tools，运行 Build.command。Test.command 只执行离线测试，首次可能需下载 Cargo 依赖。LocalInspect.command 用于只读页面识别；LocalCheckin.command 会尝试操作值得买，须人工确认签到结果。两者均需要已连接的投屏。

## 边界

本机公式为 2.65 × 像素距离 + 65 ms，固定按压坐标为 (255, 240) pt。程序没有分数和次数上限，但不能保证永不失误。主题、光照、背景、动画和 UI 改版都可能造成误判。停止后先检查结算页、投屏和日志，避免重复按压。experiments 仅作历史存档，旧脚本依赖原目录，可能更改配置或驱动设备，不是启动入口。
