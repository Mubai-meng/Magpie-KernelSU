#!/system/bin/sh
# 卸载模块时：停止服务并彻底删除模块产生的全部数据（/data/adb/magpie）
# 说明：用户主动导出到手机「下载」目录的 .mpb 备份属于用户文件，不在此处删除。

MODDIR="/data/adb/modules/magpie_ksu"
if [ -n "$MODPATH" ] && [ -f "$MODPATH/bin/magpie-ctl" ]; then
  MODDIR="$MODPATH"
fi
DATA_DIR="/data/adb/magpie"

CTL="$MODDIR/bin/magpie-ctl"
if [ -f "$CTL" ]; then
  sh "$CTL" uninstall-clean >/dev/null 2>&1
fi

# 兜底：结束残留的 magpie 进程（只处理本模块安装到 /data/adb/magpie 的二进制）
if command -v pidof >/dev/null 2>&1; then
  for p in $(pidof magpie 2>/dev/null); do
    c=$(tr '\000' ' ' < "/proc/$p/cmdline" 2>/dev/null)
    case "$c" in
      *"/data/adb/magpie/magpie"*) kill -9 "$p" 2>/dev/null ;;
    esac
  done
else
  for d in /proc/[0-9]*; do
    [ -r "$d/cmdline" ] || continue
    c=$(tr '\000' ' ' < "$d/cmdline" 2>/dev/null)
    case "$c" in
      *"/data/adb/magpie/magpie"*) kill -9 "${d#/proc/}" 2>/dev/null ;;
    esac
  done
fi

# 彻底清理模块数据目录（ctl 不存在或执行失败时也保证清理）
rm -rf "$DATA_DIR" 2>/dev/null
# 兜底再删一次可能残留的内核文件
rm -f "$DATA_DIR/magpie" "$DATA_DIR/magpie.prev" 2>/dev/null
exit 0
