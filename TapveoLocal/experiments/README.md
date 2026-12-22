# TapveoLocal 游戏实验
在 new-chat-2 下运行 ./Arena.command。默认仅回放官方 GIF 和模拟协议，不连接设备。依赖相邻 new-chat/tapveo 仓库与 macOS Swift。重建用 cd work/arena && cargo build --release --offline。
- ./Arena.command watch 只读 127.0.0.1:7123 的 180 帧竖屏 JPEG，要求 498×1080。超时请恢复投屏。
- ./Arena.command probe 在关闭停留控制、空白页、无其他程序占用设备时测试 142 次左右交替移动。只计协议应答，不等于 iOS 实际刷新率。
- 内部 steer 为未验证的相对移动实验，最多发 100 条移动，无按下、松开或点击。没有自动进入游戏或拖动能力。仅适合指针跟随式控制，尚未验证真机，未接入启动器。
- 识别适配演示左侧区域，按 108×215 归一化，红环附近需有青色飞机。绿橙色连通域作为威胁候选。按同色最近邻估速，预测 300ms，比较水平避让方案。GIF 按平均 12fps 回放计算速度。tracked 表示算法输出有效决策的帧，含原地不动，无人工标注。更换游戏需重新适配。
