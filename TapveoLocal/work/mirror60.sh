#!/usr/bin/env bash
# 用 AirMirror 打包的 uxplay + GStreamer，复刻 Tapveo 官方方案：
# AirPlay 接收 -> 解码 -> JPEG -> TCP 7123，供 iphone-mcp 视觉层读取。
set -uo pipefail

APP="$PWD/AirMirror-Monterey.app"
UX="$APP/Contents/MacOS/uxplay"
GSTLIB="$APP/Contents/Frameworks/GStreamer.framework/lib"
GSTPLUG="$GSTLIB/gstreamer-1.0"

export GST_PLUGIN_PATH="$GSTPLUG"
export DYLD_LIBRARY_PATH="$GSTLIB"
export GST_PLUGIN_SYSTEM_PATH="$GSTPLUG"

NAME="iphone-mcp-PC"
DEVICE_ID="02:69:70:6d:63:70"
PORT="7123"
QUALITY="90"

# 官方 pipeline（Tapveo uxplay-live.sh）：tee 分流 -> 一路显示(osxvideosink)，一路 jpeg -> TCP
# macOS 用 vtdec 硬解（AirMirror 验证过），sync=false 降低延迟
SINK="videoconvert ! tee name=imcp_t ! queue leaky=downstream max-size-buffers=2 ! videoconvert ! osxvideosink sync=false async=false imcp_t. ! queue leaky=downstream max-size-buffers=2 ! videoconvert ! jpegenc quality=$QUALITY ! tcpserversink host=127.0.0.1 port=$PORT sync=false async=false sync-method=latest buffers-soft-max=3 recover-policy=latest"

echo "启动 AirPlay 接收 + TCP 帧流 (port $PORT)..."
echo "设备名: $NAME (iPhone 控制中心 -> 屏幕镜像 -> 选它)"
echo "pipeline: $SINK"

# 不用 -p（那会强制传统端口 7000，被 macOS 自带 AirPlay 占用）
# uxplay 自动选随机高位端口，AirMirror 验证过这条路径
exec "$UX" -n "$NAME" -nh -m "$DEVICE_ID" -fps 60 -vsync no -vd vtdec -vs "$SINK"
