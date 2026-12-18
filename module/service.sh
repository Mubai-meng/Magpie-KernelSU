#!/system/bin/sh
# late_start service：开机自启动（受 /data/adb/magpie/conf/module.conf 的 AUTOSTART 控制）
MODDIR="/data/adb/modules/magpie_ksu"
if [ -n "$MODPATH" ] && [ -f "$MODPATH/bin/magpie-ctl" ]; then
  MODDIR="$MODPATH"
fi

CTL="$MODDIR/bin/magpie-ctl"
[ -f "$CTL" ] || exit 0

# 等待系统启动完成，最多 120 秒
i=0
while [ "$(getprop sys.boot_completed 2>/dev/null)" != "1" ] && [ "$i" -lt 120 ]; do
  sleep 1
  i=$((i + 1))
done
sleep 2

# 后台执行：自启动服务；若开启「开机自动检查更新」且一天内未检查过，会顺带检查新版本（仅提示，不自动下载）
if command -v nohup >/dev/null 2>&1; then
  nohup sh "$CTL" boot-start >/dev/null 2>&1 </dev/null &
else
  sh "$CTL" boot-start >/dev/null 2>&1 </dev/null &
fi
exit 0
