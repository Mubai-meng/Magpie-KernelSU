#!/system/bin/sh
# KernelSU / Baka-SU 模块卡片的「执行」按钮入口（同时兼容 Magisk 的 action.sh）
# 逻辑：未运行 → 启动服务（缺内核时仅提示，不自动下载）并自动打开浏览器；已运行 → 停止服务（启动/停止二态循环）
MODDIR="/data/adb/modules/magpie_ksu"
if [ -n "$MODPATH" ] && [ -f "$MODPATH/bin/magpie-ctl" ]; then
  MODDIR="$MODPATH"
elif [ -f "${0%/*}/bin/magpie-ctl" ]; then
  MODDIR="${0%/*}"
fi

CTL="$MODDIR/bin/magpie-ctl"
if [ ! -f "$CTL" ]; then
  echo "错误：找不到控制脚本 $CTL，请重新安装 Magpie 便捷模块"
  exit 1
fi

exec sh "$CTL" action
