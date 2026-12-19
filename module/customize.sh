#!/system/bin/sh
# Magpie 便捷模块 安装脚本（Baka-SU / KernelSU / Magisk 通用 customize.sh）
SKIPUNZIP=0

if ! command -v ui_print >/dev/null 2>&1; then
  ui_print() { echo "$1"; }
fi
if ! command -v abort >/dev/null 2>&1; then
  abort() { echo "$1"; exit 1; }
fi

ui_print "*******************************"
ui_print " Magpie 便捷模块"
ui_print " 一键启动 / 停止 magpie 服务"
ui_print "*******************************"

ARCH=$(uname -m 2>/dev/null)
case "$ARCH" in
  aarch64|arm64) ;;
  *) abort "错误：当前架构为 ${ARCH:-未知}，magpie 仅提供 android-arm64 内核，无法在此设备使用" ;;
esac

[ -n "$MODPATH" ] || MODPATH="${0%/*}"
MODSRC="$MODPATH"

DATA_DIR="/data/adb/magpie"
mkdir -p "$DATA_DIR/conf" "$DATA_DIR/run" "$DATA_DIR/logs" "$DATA_DIR/backups" "$DATA_DIR/tmp" "$DATA_DIR/home" "$DATA_DIR/data" 2>/dev/null
chmod 700 "$DATA_DIR" "$DATA_DIR/conf" "$DATA_DIR/run" "$DATA_DIR/backups" "$DATA_DIR/tmp" "$DATA_DIR/home" 2>/dev/null
chmod 755 "$DATA_DIR/logs" "$DATA_DIR/data" 2>/dev/null

# 脚本与 WebUI 权限（WebUI 目录的 SELinux 上下文由管理器安装时自动处理，不自行修改）
chmod 755 "$MODSRC/action.sh" "$MODSRC/service.sh" "$MODSRC/uninstall.sh" "$MODSRC/customize.sh" 2>/dev/null
if [ -d "$MODSRC/bin" ]; then
  chmod 755 "$MODSRC/bin" 2>/dev/null
  chmod 755 "$MODSRC/bin/magpie-ctl" 2>/dev/null
  [ -f "$MODSRC/bin/magpie-log" ] && chmod 755 "$MODSRC/bin/magpie-log" 2>/dev/null
  [ -f "$MODSRC/bin/magpie" ] && chmod 755 "$MODSRC/bin/magpie" 2>/dev/null
fi
if [ -d "$MODSRC/webroot" ]; then
  chmod 755 "$MODSRC/webroot" 2>/dev/null
  chmod 644 "$MODSRC/webroot"/* 2>/dev/null
fi

# 初始化配置（生成 Web 访问密钥与备份密钥）
if [ -f "$MODSRC/bin/magpie-ctl" ]; then
  sh "$MODSRC/bin/magpie-ctl" init >/dev/null 2>&1
fi

# 部署安装包内置的 magpie 内核（若安装包已打包最新发行版内核）
BUNDLED_VER=""
[ -f "$MODSRC/kernel.version" ] && BUNDLED_VER=$(tr -d ' \r\n' < "$MODSRC/kernel.version" 2>/dev/null)
if [ -f "$MODSRC/bin/magpie" ] && [ -s "$MODSRC/bin/magpie" ] && [ -f "$MODSRC/bin/magpie-ctl" ]; then
  SYNC_OUT=$(MODDIR="$MODSRC" sh "$MODSRC/bin/magpie-ctl" sync-bundled 2>&1 | head -n 1)
  [ -n "$SYNC_OUT" ] && ui_print "$SYNC_OUT"
fi

ui_print "安装完成"
if [ -f "$MODSRC/bin/magpie" ] && [ -x "$DATA_DIR/magpie" ]; then
  ui_print "已内置 magpie 内核：${BUNDLED_VER:-最新发行版}，无需联网下载"
  ui_print "点击模块「执行」按钮或打开模块 WebUI 即可启动服务"
else
  ui_print "当前安装包未内置内核：请打开模块 WebUI，在「内核更新」中点击「下载内核」并确认（约 105MB，不会自动下载）"
fi
ui_print "启动成功后会自动打开浏览器进入 magpie Web 界面"
ui_print "WebUI 入口：模块卡片上的 WebUI 按钮"
