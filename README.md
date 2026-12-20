# Magpie 便捷模块（KSU / Baka-SU / Magisk）

面向小白的 [magpie](https://github.com/yetone/magpie) 管理器：在 Baka-SU / KernelSU / Magisk 里点一下就能启动 magpie 服务并自动打开浏览器；附带 KSU WebUI，可视化查看服务状态、备份/恢复配置、检查更新（仅提示，确认后才下载）。

> 适配说明：同时兼容 **Baka-SU**、**KernelSU** 与 **Magisk**。Baka-SU 与 KernelSU 均注入 `window.ksu` 与 `window.ksu_download` 两套 WebView 桥，且都支持模块卡片的 `action.sh`「执行」按钮。

---

## 一、功能特性

| 功能 | 说明 |
| --- | --- |
| 模块卡片一键启动 | 在管理器模块页面点击「执行」按钮（`action.sh`）：未运行则启动并打开浏览器，运行中再点则停止（启动/停止循环） |
| 安装包内置最新内核 | 打包时自动拉取官方最新 Release 的 `magpie-cli-android-arm64`，校验 SHA256 后打进安装包；安装时部署到数据目录，装完即可直接启动，无需联网下载 |
| 手动补装内核 | 若安装包未内置内核（或内核被删除），**不会自动下载**：WebUI 会提示，用户点击「下载内核」并确认后才从 GitHub Release 下载并校验 SHA256 |
| GitHub 加速镜像 | 设置里可填写镜像前缀（支持只填域名自动补全），下载内核、检查更新、获取校验文件全部走镜像并自动回退直连；WebUI 提供一键填入的推荐镜像 |
| 浏览器自动跳转 | 启动成功后自动调用系统浏览器打开 `http://127.0.0.1:<端口>/?k=<密钥>` |
| KSU WebUI | 状态展示、启动/停止/重启/打开页面、错误提示、运行日志、设置项 |
| 配置快速备份 | 使用本机随机密钥加密，一键备份，无需输入口令，自动保留最近 5 份 |
| 备份 / 恢复 / 导入 | 自定义口令加密备份；WebUI 可直接从手机文件选择器挑选并导入官方 `.magpie-backup` 与模块 `.mpb` 备份（也可展开手动路径导入），恢复时按需输入 Passphrase/口令；自动停服务→恢复→按需重启，恢复中显示阶段与耗时，失败原因中文提示；无 Bun 运行时恢复时自动跳过插件安装（不卡住）并在恢复结果中列出未安装插件；可导出到手机下载目录 |
| 内核更新检查 | 检查 GitHub Release 最新版本（结果缓存 6 小时），显示版本、发布时间、安装包大小 |
| 内核更新 | 全部需要用户确认后才下载：手动一键更新（带进度条）或开机仅检查并提示（每天最多一次；下载失败/启动失败自动回滚旧版） |
| 自启动 | `service.sh` 在 `late_start` 阶段启动服务（受设置里的「开机自启动」开关控制） |
| 错误提示 | 启动失败自动归类原因（端口占用、密钥无效、文件损坏等）并在 WebUI 顶部横幅显示 |

---

## 二、模块目录结构

```text
module/
├── module.prop              # 模块信息（id=magpie_ksu，版本 v1.2.2，作者 Mubai-meng）
├── customize.sh             # 安装脚本：架构检查、建目录、设权限、生成初始配置
├── action.sh                # 模块卡片「执行」按钮入口
├── service.sh               # 开机自启动（late_start）
├── uninstall.sh             # 卸载清理（停止进程并彻底删除 /data/adb/magpie 全部数据）
├── bin/
│   ├── magpie-ctl           # 核心控制脚本（sh，全部子命令）
│   ├── magpie-log           # 日志时间换算工具（Go 静态 ELF，arm64，内嵌 tzdata；启动时把内核 UTC 行首时间换算为本机时区）
│   └── magpie               # 内置内核（magpie-cli-android-arm64，构建时自动下载；--no-bundle 构建时不存在）
├── kernel.version           # 内置内核版本号（与 bin/magpie 同时生成）
└── webroot/
    └── index.html           # KSU WebUI（单文件，内嵌样式与脚本，无外部依赖）
```

打包产物：`dist/Magpie-KSU-v1.2.2.zip`（解压即模块根目录，可直接在管理器中「从本地安装」；已内置最新内核）。

### 运行时数据目录（模块升级不丢数据）

```text
/data/adb/magpie/
├── magpie                   # magpie 内核二进制（magpie-cli-android-arm64）
├── magpie.prev              # 更新时的旧版备份（成功后自动删除）
├── conf/module.conf         # 模块配置（AUTOSTART/AUTO_UPDATE/PAGE_PORT/GH_MIRROR/PROXY/WEB_KEY/BACKUP_KEY/BACKUP_KEEP）
├── run/                     # 运行状态：magpie.pid、progress、error.txt、version、latest.json、update.lock、update.pid
├── logs/                    # magpie.log（上次日志 magpie.log.prev）、boot.log、auto-update.log、update.log
├── backups/                 # 备份文件：quick-*.mpb（快速） / enc-*.mpb（加密） / upload-*.mpb（外部导入） / upload-*.magpie-backup（官方备份导入）
├── home/                    # 作为 HOME 运行：配置在 home/.config/magpie，缓存 home/.cache/magpie
├── data/                    # 便携模式目录（与内核同级存在 data/ 时 magpie 写入此目录）
├── tmp/                     # 临时文件
```

> 模块安装目录（`/data/adb/modules/magpie_ksu`）在升级时会被整体替换，因此内核、配置、备份、日志都放在 `/data/adb/magpie`。

---

## 三、关键脚本与配置

### 1. `module.prop`

```properties
id=magpie_ksu
name=Magpie 便捷模块
version=v1.2.2
versionCode=14
author=Mubai-meng
description=面向小白的 magpie 管理器：模块卡片一键启动/停止并由浏览器打开 Web 界面；自带 KSU WebUI，支持状态查看、配置备份与恢复、内核更新（仅提示，确认后才下载）；安装包内置最新发行版内核，可直接启动。兼容 Baka-SU / KernelSU / Magisk。
```

### 2. `action.sh`（模块卡片「执行」）

定位模块目录后执行 `sh magpie-ctl action`：
- 服务已运行 → 停止服务（启动 / 停止二态循环）；
- 服务未运行 → 启动服务（优先本地部署安装包内置内核，不联网；内核缺失时只提示去 WebUI 手动下载，不自动下载），成功后打开浏览器。
- Baka-SU 执行时会注入 `MODPATH`、`KSU`、`BAKASU` 等环境变量；KernelSU 按脚本所在目录定位，两者都能正确找到 `bin/magpie-ctl`。

### 3. `service.sh`（开机自启动）

- 类型 `late_start`：等待 `sys.boot_completed=1`（最多 120 秒）后再延时 2 秒；
- 后台执行 `magpie-ctl boot-start`：`AUTOSTART=1` 时静默启动服务（不打开浏览器）；
- 若 `AUTO_UPDATE=1`，后台执行 `magpie-ctl auto-update`（24 小时节流）：**只检查版本并在页面提示「有新版本」，不会自动下载或安装**，需用户在 WebUI 确认后才更新。

### 4. `customize.sh`（安装脚本）

- 检查 CPU 架构必须为 `aarch64/arm64`（magpie 仅提供 android-arm64 内核）；
- 创建 `/data/adb/magpie/{conf,run,logs,backups,tmp,home,data}`：`data` 与 `logs` 为 755，其余敏感目录（配置/备份/临时/运行/家目录）为 700；
- 脚本 chmod 755，webroot 644；**不手动修改 SELinux 上下文**，由管理器安装流程统一处理；
- 调用 `magpie-ctl init` 生成 `module.conf`（初始 `WEB_KEY`、`BACKUP_KEY` 为 32 位随机 hex，配置文件 umask 077 → 600）；
- 若安装包内置了内核（`bin/magpie` + `kernel.version`）：chmod 755 后以 `MODDIR="$MODSRC"` 调用 `magpie-ctl sync-bundled` 部署到 `/data/adb/magpie/magpie`——已安装版本相同则跳过、已安装版本更新则保留现有内核、否则原子替换并写入 `run/version`（v1.1.3 修复：安装阶段模块位于 `/data/adb/modules_update/<id>`，此前 `MODULE_DIR` 默认指向 `/data/adb/modules/<id>` 导致找不到内置内核、误报「没有内核」）；

### 5. `bin/magpie-ctl` 子命令

```text
action               模块卡片「执行」：启动服务并打开 Web 界面；运行中再点则停止（缺内核时只提示，不自动下载）
start [--no-open]    启动 magpie 服务（默认自动打开浏览器）
stop                 停止服务（先 TERM，12 秒后 KILL）
restart [--open]     重启服务
status               输出 key=value 状态（供 WebUI 使用）
open                 在浏览器打开 magpie Web 界面
log [行数]           查看最近日志
diag                 手机端自检：进程/内核 cgroup/端口/时区/日志时间换算/Bun 运行时/插件宿主/系统代理/内核代理/外网连通性，并用本机 curl 实测 Web 页面与 /api/state、/api/settings、/api/plugins
progress             查看当前任务进度（供 WebUI 使用）
check-update [--force] [--quiet]   检查 GitHub Release 更新
update [--force]     下载、校验并安装最新内核（仅在用户确认后调用；--force 强制重装）
update-bg [--force]  后台下载并安装最新内核（WebUI 在用户确认后调用，完全脱离当前会话，进度写 run/progress）
sync-bundled         把安装包内置的内核同步到数据目录（由 customize.sh 调用）
backup [口令B64]     备份配置（不传口令 = 本机快速备份）
backup-list          列出本机备份（文件名|字节数|mtime|类型：quick/official/import/enc）
restore <文件> [口令B64]  从备份恢复（支持 .mpb 与官方 .magpie-backup；校验格式→按需停服务→恢复→按需重启；默认 180 秒超时，可用 MAGPIE_RESTORE_TIMEOUT 覆盖）
remove-backup <文件> 删除备份（.mpb / .magpie-backup）
import <路径>        校验并导入官方 .magpie-backup / 模块 .mpb 到本机备份列表（WebUI 可直接选择文件上传导入）
export <文件>        导出备份到手机下载目录（保留原扩展名）
set <项> <值>        修改设置：AUTOSTART / AUTO_UPDATE / PAGE_PORT / GH_MIRROR / PROXY
init                 初始化目录与默认配置
version              显示当前/最新内核版本
boot-start           开机自启动入口（由 service.sh 调用）
auto-update          开机检查更新入口（仅提示，不自动下载；由 service.sh 调用）
uninstall-clean      卸载清理（由 uninstall.sh 调用，删除整个 /data/adb/magpie 数据目录）
wui <子命令> [参数]  供 WebUI 调用：把子命令输出压成单行 __MPB1:<退出码>:<base64> 返回（含退出码与完整输出）；单条子命令 20 秒超时兜底
                    子命令：ping diag status progress backup backup-list restore-bg remove-backup import export
                            upload-begin upload-append upload-finish upload-abort
                            start-bg stop-bg restart-bg action-status open update-bg set log
                            check-update-bg check-result version
start-bg / stop-bg / restart-bg / restore-bg  后台执行启动/停止/重启/恢复并立即返回（供 WebUI 调用，避免同步 exec 长时间阻塞页面）
action-status        查询后台服务操作状态：STATE=IDLE|RUNNING|DONE、CMD、PID、RC，完成时附 OUT_B64（输出 base64）；恢复运行中附 MSG_B64（当前阶段提示）
check-update-bg [--force]  后台检查更新（WebUI 调用，立即返回；结果用 check-result 读取）
check-result         读取后台检查更新结果（STATE=RUNNING 或 STATE=DONE + RC + 检查输出）
ping                 连通性探测，输出 pong
```

#### 服务运行方式

```sh
HOME=/data/adb/magpie/home
XDG_CONFIG_HOME=$HOME/.config  XDG_CACHE_HOME=$HOME/.cache
XDG_DATA_HOME=$HOME/.local/share  XDG_STATE_HOME=$HOME/.local/state
TMPDIR=/data/adb/magpie/tmp
MAGPIE_WEB_KEY=<module.conf 中的 WEB_KEY>
MAGPIE_NO_KEYCHAIN=1  NO_COLOR=1  TERM=dumb

exec "$BIN" web --no-open --gateway --addr "127.0.0.1:$PAGE_PORT"
```

- 使用官方 `magpie-cli-android-arm64`（nogui 构建），同进程同时提供 Web 页面（默认 `127.0.0.1:3430`）与 AI 网关（`http://127.0.0.1:3425`，即 `--gateway`）；
- `MAGPIE_WEB_KEY` 固定后，浏览器登录状态可跨重启保持；页面地址为 `http://127.0.0.1:<端口>/?k=<WEB_KEY>`；
- 启动后轮询端口是否监听（最长 30 秒），失败时根据日志关键词归类错误并写入 `run/error.txt`；
- **保后台（v1.2.2）**：`magpie-ctl` 入口先把自身移出管理器 App 的 cgroup（复刻 ksud `switch_cgroups()` 移到 `/sys/fs/cgroup`、`/acct`、`/dev/cg2_bpf`、`/dev/memcg/apps` 等根 cgroup，并把 `/dev/freezer`、`/dev/cpuctl`、`/dev/cpuset`、`/dev/blkio` 与 mountinfo 里其它 cgroup 挂载一并移回根），再把 `oom_score_adj` 设为 -1000；内核与 `magpie-log` 均以 `setsid` 新建会话启动。这样从 WebUI（`ksud debug su -g` 未切换 cgroup）或模块卡片启动的服务都不再位于管理器 App 的 `cgroup.procs` 里，不会被 Android `PhantomProcessList` / `PhantomProcessReaper` 当幽灵进程清理，也不会随 App 冻结而冻结。

#### 内核更新流程

1. 获取版本信息按三级回退：直连 `https://api.github.com/repos/yetone/magpie/releases/latest` → 走「GitHub 加速镜像」的 API → 读取 `releases/latest` 的重定向地址解析 tag（兼容不支持 API 的镜像），结果缓存 6 小时；
2. 比较版本号选取资产 `magpie-cli-android-arm64`，写入 `run/progress`（STATE/MESSAGE/GOT/TOTAL）供 WebUI 轮询；
3. 下载候选顺序为「镜像优先、直连回退」（未填镜像则直连），每个源失败自动换下一个；`--connect-timeout 6 --max-time 25`，长时间无数据（<1KB/s 持续 30 秒）自动断开重试；
4. `SHA256SUMS` 同样多源获取并比对哈希（无 `sha256sum` 时仍要求校验文件存在且含该资产行）；
5. 安装：旧内核移为 `magpie.prev` → 新内核 chmod 755 → 执行 `--version` 验证；
6. 若服务原本运行则自动重启；启动失败自动回滚旧版并恢复服务；
7. 成功写入 `run/version` 与 `run/last_update`，清空错误信息。

#### 后台检查更新（v1.1.4）

- WebUI 的「检查更新」不再同步阻塞等待网络（最长可达 25s×3 次尝试），改为 `check-update-bg --force` 起后台进程，结果写入 `run/check.out`，完成标记 `run/check.done`，进程号 `run/check.pid`，启动时间 `run/check.start`；
- WebUI 每 700ms 轮询 `check-result`，最多 300 次（约 3.5 分钟）；脚本侧对「进程刚启动、pid 文件还没写入」有 6 秒宽限，不会把正常启动误判为「进程意外退出」；
- 检查结果输出 `STATE=RUNNING` 或 `STATE=DONE` + `RC=<退出码>` + 原始检查输出，WebUI 据此展示版本信息或错误原因。

#### 后台更新与 WebUI 恢复（v1.1.0 修复）

- `update-bg` 通过 `setsid` 启动更新进程，并把 stdin 指向 `/dev/null`、关闭继承自 WebUI root shell 的 `3~9` 号文件描述符，彻底脱离当前会话——更新过程中退出 WebUI 不会占用 shell 输出通道，再次进入 WebUI 可正常操作和查看进度；
- 更新进程 PID 写入 `run/update.pid`，锁目录 `run/update.lock` 内的 PID 只有在进程确实存活（`kill -0` 且 `/proc/<pid>/cmdline` 含 `magpie-ctl`）时才算有效，进程已消失的残留锁会自动清理；
- 若进度文件仍处于 `STARTING/DOWNLOADING/VERIFYING/INSTALLING/RESTARTING`，但更新进程已不存在且进度文件超过 20 秒未更新，`status`/`progress` 会对外报告 `STATE=ERROR` 并提示「上次内核更新被中断（可能退出了管理界面或进程被系统清理），请重新点击更新」，WebUI 进入页面时也会自动发现并收尾，不再卡在进度条上。

#### WebUI 白屏与主按钮修复（v1.1.1）

- **白屏根因**：BakaSU/KernelSU 的 WebUI 执行接口 `ksu.exec` 是同步阻塞的（每次调用都要新建一个 root shell 并跑完命令才返回），
  而页面原先在 `DOMContentLoaded` 里、首帧绘制之前就同步调用了 `ksu.exec`（`status`、`backup-list`），
  WebView 渲染线程被卡住，表现为「点开 WebUI 一片白，几秒后才出来甚至被当成卡死」，每 4 秒的轮询也会周期性卡顿；
- **修复**：
  1. 启动改为「双 `requestAnimationFrame` + 250ms 定时器兜底」后再执行任何 `ksu` 调用，保证页面先画出首帧；
  2. 改用 `ksu.spawn` 异步执行命令（回调走 `stdout.emit('data')` / `emit('exit')`），命令再慢也不阻塞渲染与点击；
     首次启动先探测 `spawn` 是否可用，不可用自动退回同步 `exec`；
  3. 每条命令都有超时（普通 60 秒、检查更新 240 秒），超时会给出明确提示而不是无限等待；
  4. 页面增加 `window.onerror` 兜底：脚本异常时在顶部错误横幅显示原因，不再只看到空白；
  5. 状态轮询从 4 秒放宽到 8 秒，减少无谓的 shell 创建；
  6. `magpie-ctl status` 顺手清理上次被中断的更新残留：超过 60 秒且无更新进程的 `run/update.lock`、`run/update.pid`，
     以及超过 10 分钟的半截 `run/magpie.download`（都在确认没有更新进程时才删除）；
- **主按钮**：同一按钮循环「启动 ↔ 停止」——未运行时显示「启动服务」（未装内核时为「下载内核并启动」），
  运行中变为红色「停止服务」，点一下就停；「打开 Web 界面」拆成独立次级按钮，与「重启」并排显示。

#### v1.1.2：修复「一直显示正在读取、按钮点不动」与浏览器乱跳

- **根因**：BakaSU / KernelSU 的 `ksu.spawn(command, args, options, callback)` 中 `args` 形参是 **字符串**，
  管理器内部用 `JSONArray(args)` 解析（KernelSU 官方 js 封装就是 `JSON.stringify(args)`）。
  v1.1.1 误把 JS 数组直接传了进去，桥接时参数被丢弃 → `spawn` 的回调永远不返回，
  页面停在「正在读取…」，后续命令也排不上队，按钮自然没反应；
- **修复**：两处 `ksu.spawn` 都改为 `JSON.stringify(['-c', shellQuote(cmd)])`，与官方用法一致；
- **不再乱跳浏览器**：在 WebUI 里点「启动服务」改为执行 `magpie-ctl start --no-open`，
  服务在后台启动后留在当前页面刷新状态，需要浏览器时点「打开 Web 界面」；
- **模块卡片「执行」按钮改为启动 / 停止循环**：未运行时启动服务（并自动打开浏览器），
  运行中再点一次则停止服务，再点又启动，不再每次只是打开浏览器。

#### v1.1.3：修复「内置内核被当成没有内核、自动开始更新」，所有下载/更新改为确认后执行
- **根因 1（误报没有内核）**：`customize.sh` 安装阶段模块文件位于 `/data/adb/modules_update/<id>`（`MODPATH`/`MODSRC`），
  而 `magpie-ctl` 的 `MODULE_DIR` 默认写死 `/data/adb/modules/<id>`，`sync-bundled` 在那里找不到 `bin/magpie`，
  内置内核没被部署到 `/data/adb/magpie/magpie`；`status` 又只检查该文件是否存在 → `KERNEL_INSTALLED=0` → 页面提示没有内核并开始自动下载；
- **根因 2（自动下载）**：`doStart()` 在未安装内核时直接 `beginUpdate()`；`magpie-ctl start` 缺内核时直接 `cmd_update`；
  `auto-update` 开机检查到新版后直接 `sh $0 update`，全部没有用户确认；
- **修复**：
  1. `magpie-ctl` 的 `MODULE_DIR` 优先按脚本自身位置解析（`$0/..` 下有 `module.prop` 即为模块目录），
     `customize.sh` 额外传 `MODDIR="$MODSRC"`，安装时即可正确部署内置内核；
  2. `status` 把「模块内置了 `bin/magpie`」也视为 `KERNEL_INSTALLED=1`，版本回退显示 `kernel.version`；
  3. `start`/`boot-start` 缺内核时先纯本地复制内置内核（不联网），仍缺失则只输出提示「请在 WebUI 下载」并失败退出，**不再自动下载**；
  4. `auto-update` 只检查版本并写日志提示，不再调用 `update`；设置项改名为「开机自动检查更新（仅提示）」；
  5. WebUI 中「启动服务 / 下载内核 / 立即更新 / 重装当前版本」在真正下载前一律弹出确认框（取消则什么都不做）；
     状态还没读取完成时按钮禁用，点击也只会提示「正在读取模块状态」，不会因为 `KERNEL_INSTALLED` 未定义而误触发下载；
  6. 模块卡片「执行」按钮缺内核时同样只提示，不发 HTTP 请求。

#### v1.1.4：修复「WebUI 一直停在正在读取 / 按钮全部点不动」，命令桥改为单参同步 exec + 单行 base64 载荷

- **根因**：Baka-SU / KernelSU 的 `WebViewInterface` 所有异步回调（`exec(cmd, options, cb)` 与 `spawn`）都是通过 `webView.post { webView.loadUrl("javascript: ...") }` 把 JS 当 URL 注入来投递的。这条注入路径在部分管理器/系统 WebView 版本上不生效（或被打断），回调永远不送达 → Promise 永不 settle → 页面永久停在「正在读取…」占位；v1.1.3 又用 `statusLoaded` 门控所有按钮，于是「服务状态 / 内核更新 / 配置备份」三块全部卡死、按钮全灰；
- **修复**：改用 Baka-SU 与 KernelSU **都提供、且不经过 loadUrl 注入**的单参同步 `exec(cmd): String`：
  1. `magpie-ctl` 新增 `wui <子命令> [参数]`：把子命令 stdout+stderr 合并重定向到临时文件，用 base64 编码，最终只输出**一行** `__MPB1:<退出码>:<base64(UTF-8)>`（KernelSU 的 `ShellUtils.fastCmd` 只返回 stdout 最后一行，所以必须压成单行；`__MPB1:` 标记行也可被 libsu 的结束标记机制正确剥离）；
  2. WebUI 启动时先探测 `window.ksu.exec('echo __mp_sync_probe_ok')` 是否返回字符串：是则走同步 exec，把返回文本从最后一行向前匹配 `^__MPB1:(-?\d+):([A-Za-z0-9+/=]*)$` 解码出完整 stdout 与退出码；否则才回退到 `ksu.spawn`（args 必须 `JSON.stringify`）或 `exec(cmd, options, cb)` 回调式桥接，三者统一过同一解码器；
  3. 同步调用前用双 `requestAnimationFrame` + 60ms 兜底让出一帧，先画出「正在…」再进入阻塞调用；
  4. 状态门控拆分 `bootDone`（首次尝试已结束）与 `statusLoaded`（真正拿到状态）：按钮只在 `busy || !bootDone` 时禁用，读取失败也会立刻放开按钮并在顶部横幅显示原因；`refreshStatus` 成功且尚未加载备份列表时自动补拉 `backup-list`（自愈）；
  5. 进度轮询增加空转早退（连续 3 拍未见活跃状态才收尾），区分「内核更新完成」与「已是最新版本，无需更新」；`progress` 返回非 0 时立刻停轮询并报错；
  6. 页面增加 `unhandledrejection` 监听写入顶部错误横幅；
  7. 8 秒状态轮询在输入框聚焦时跳过，避免同步 exec 阻塞打断输入；
  8. `check-update` 改为后台任务 + 轮询（见上「后台检查更新」），不再同步阻塞页面。

#### v1.1.5：修复真机「服务状态等三块仍不显示 + 点启动服务直接卡死」

- **现象**：v1.1.4 装到真机（Baka-SU v4.2.0-rc3 / OnePlus PLK110 / Android 17）后，WebUI 的服务状态、内核更新、备份列表仍停在占位，点「启动服务」整页卡死（按钮无反应、日志无崩溃/ANR）。
- **根因**：v1.1.4 改成了单参同步 `ksu.exec(cmd)`（`@JavascriptInterface` 同步方法，WebView 的 JS 执行线程要一直等到命令返回）。`status` 子命令在第一次输出前会调用 `latest_tag()` 解析 `/data/adb/magpie/run/latest.json`，旧实现是
  `sed -n 's/.*"tag_name"[[:space:]]*:[[:space:]]*"\([^"]*\)".*/\1/p'`。
  GitHub API 的 `releases/latest` 响应是 **54KB 的单行 JSON**，Android toybox `sed` 在这条带首尾 `.*` 的回溯型正则上发生灾难性回溯：`sed` 进程长期占着 CPU 空转（真机进程快照：`sed` 状态 `R`、`head -n 1` 阻塞在 `pipe_read`），`status` 永不返回 → 同步 `ksu.exec` 永不返回 → WebView 的 JS 线程被永久占住，于是状态读不出来、任何按钮都点不动（表现为「点启动服务就卡死」）。同一组 `latest_*` 函数还被 `fetch_latest`、`check-update`、`cmd_version`、`auto-update` 调用，属于全局隐患；另外旧 `latest_asset_size` 用 `tr '{' '\n'` 切分，资产对象里 `name` 与 `size` 之间隔着 uploader 子对象，实际上永远取不到大小。
- **修复**：
  1. `latest_tag` / `latest_published` / `latest_asset_url` / `latest_asset_size` 全部改为**线性解析**（去空白 + 字面量 `grep -o` / `tr ',' '\n'` 定位后取字段，无回溯正则）：`json_str_field` 取字符串字段；资产 URL 用 `"browser_download_url":"[^"]*magpie-cli-android-arm64"` 字面量匹配；资产大小按逗号拆行后在目标 `"name"` 行之后 40 行窗口内取第一个 `"size"`（uploader 子对象内无 `size` 字段）。已用真实 54KB 响应样本与最小 JSON 验证（tag/published/url/size 全部正确，耗时约 0.2 秒）；
  2. 脚本彻底移除对 `awk` 的依赖（`fmt_size`、`set_conf_key`、`sha256_of`、`ver_gt`、`current_version`、`check-update` 输出、`cmd_version` 改用纯 shell 或 `sed`/`cut`/`second_field` 实现），避免部分 root 环境缺少 `awk`；
  3. `wui` 增加**外层超时兜底**：`cmd_wui` 先做 20 项子命令白名单校验，再用 `timeout 20 sh "$0" __wui-run <子命令>` 执行（无 `timeout` 时降级直接执行）；退出码 124/137/143 统一视为超时，追加「错误：命令执行超时（超过 20 秒未完成），已终止」并返回 124，保证同步 exec 最坏也不会无限阻塞页面；
  4. 耗时操作改为**后台执行 + 轮询**：新增 `start-bg` / `stop-bg` / `restart-bg` / `restore-bg`（内部 `action_launch` 用 `setsid`/`nohup` 脱离会话启动 `__action-run`，立即返回「正在…」）与 `action-status`（读 `run/action` 输出 `STATE=IDLE|RUNNING|DONE`、`CMD`、`PID`、`RC`，完成时带 `OUT_B64` 输出）；后台进程被系统杀掉（PID 不存在或超过 3 秒仍未写入 PID）时自动判定为 `DONE RC=1` 并提示「操作进程意外退出，请重试」，旧操作不会覆盖新操作的结果；
  5. WebUI 的启动 / 停止 / 重启 / 恢复备份改为 `runAction(...)`：先调 `*-bg` 立即返回，再每 800ms 轮询 `action-status`（启动最多 60 秒、停止 30 秒、重启/恢复/改端口重启 90 秒），按钮期间保持禁用与「正在…」文案，完成后刷新状态；服务运行时修改端口改为保存后在后台重启到新端口并自动等待刷新；
  6. `usage` 帮助与 README 同步补充新的 `wui` 子命令与后台操作说明。
- **验证**：`sh -n` 全脚本 + `node new Function` JS 语法通过；真实 GitHub JSON 样本验证 `latest_*` 四个字段；本机桩目录冒烟 `wui status/ping/version/action-status/start-bg/stop-bg/restart-bg/restore-bg/set PAGE_PORT` 与未知子命令、超时兜底、后台进程意外退出兜底全部符合预期；Node 仿真覆盖启动/停止/重启/恢复/改端口/检查更新/更新进度 7 条流程与同步 exec、回调、spawn 三种桥接路径。

#### v1.2.2：修复管理器关闭 / 切后台 / 锁屏后内核被系统清理或冻结（保后台）

- **现象**：启动后只要关闭 Baka-SU、退回桌面、锁屏，过一会儿 magpie 内核就自动退出或端口无响应；`magpie.log` 停在某一时刻，没有任何退出/报错日志（像是被系统直接杀掉或冻结）。
- **真机日志证据**（用户回传的 Baka-SU v4.2.0-rc3 / OnePlus PLK110 / Android 17 / OxygenOS 17 日志）：
  - `ActivityManager: Process PhantomProcessRecord {… 26265:12121:magpie/0} died`，同一时段还有 `sh/0`、`timeout/0` 的 PhantomProcessRecord 被杀；紧接着 `init: Untracked process (pid: 26265 name: (magpie) ppid: 1 …) received SIGTERM`。也就是 magpie 被 Android 的幽灵进程清理器（`PhantomProcessReaper`）当成管理器 App 的子进程杀掉了；
  - 此前 `libprocessgroup: AddTidToCgroup failed to write '26265'; path=foreground; process: Permission denied`：系统仍把 magpie 当作管理器 App 的附属进程管理，但因为它是 root 进程搬不动。
- **根因**：Baka-SU / KernelSU 的 `ksud` 在 `root_shell()`（普通 `su -c`）与模块 `action.sh`（`exec_script`）路径都会调用 `switch_cgroups()` 把进程移出 App cgroup，但 WebUI 走的是 `ksud debug su -g` → `grant_root()`，该路径**没有调用 `switch_cgroups()`**（上游 KernelSU-Next issue #1180，Baka-SU 同样存在）。因此从模块 WebUI（`ksu.exec` / 后台 `start-bg` 等）启动的整个进程树都留在管理器 App 的 `cgroup.procs` 里（`/sys/fs/cgroup/apps/uid_<uid>/pid_<pid>/cgroup.procs` 及 v1 的 `/dev/freezer`、`/dev/memcg/apps` 等）。Android 的 `PhantomProcessList` 直接读取 App 的 `cgroup.procs` 登记幽灵进程，管理器一关/切后台/锁屏且缓存后即清理；App 被冻结时其中的进程也会被一起冻结。`nohup`、`setsid` 只改信号与会话，改不了 cgroup，所以单独用它们无效。
- **修复（模块侧自保，不依赖管理器版本）**：
  1. `magpie-ctl` 入口新增 `escape_app_cgroup()`：在任何 fork 之前把当前脚本进程（`$$`，子进程自动继承）移回各 cgroup 层级的根 cgroup——先按 ksud 的 `switch_cgroups()` 写 `/sys/fs/cgroup`、`/acct`、`/dev/cg2_bpf`、`/dev/memcg/apps`（受 `ro.config.per_app_memcg` 控制）；再把本机存在的混合布局 cgroup v1 层级 `/dev/freezer`、`/dev/cpuctl`、`/dev/cpuset`、`/dev/blkio` 一并写根 `cgroup.procs`（无则退 `tasks`）；最后解析 `/proc/self/mountinfo` 覆盖 ROM 自定义的 cgroup/cgroup2 挂载点。任何一步失败都静默忽略，不影响原流程；
  2. 同一函数把 `oom_score_adj` 设为 `-1000`（子进程继承），避免 root 内核进程被 LMK 选中；
  3. `cmd_start()` 启动内核与日志过滤器时，两端分别 `setsid` 进入独立会话/进程组（新增 `detach_exec()`，无 `setsid` 时回退 `nohup`），不再与管理器 App 共享会话/进程组；`helper_pids()` 扫描 `/proc` 找回真实的 `magpie-log` PID（`setsid` 后可能与 `$!` 不同），`stop` 时一并兜底清理，避免过滤器被清理后内核写日志触发 SIGPIPE；
  4. `magpie-ctl diag` 新增「内核 cgroup：…」一行，自检时可直接确认运行中的内核是否已脱离 App cgroup（应为 `0::/` 等根路径，而不是 `…/apps/uid_…/pid_…`）。
- **验证**：本地桩测试 `_research/cgroup_test/run.sh` 覆盖 cgroup 切换（组合根、v1 各层、`tasks` 回退、mountinfo 自定义挂载点、`per_app_memcg=false` 跳过 memcg、命令行 `version` 等子命令也会执行迁移）与 `cmd_start` 在 `setsid`/无 `setsid` 两种环境下 PID 记录、日志管道、`stop` 清理；`sh -n module/bin/magpie-ctl` 通过；`_research/proxy_test/run.sh` 16 项、`_research/smoke_backup/run_tests.sh` 178 项、`_research/test_upload_smoke_local.py` 51 项、Node WebUI 回归（`test_webui.mjs` / `test_backup_webui.mjs` / `test_fallback.mjs` / `test_spawn.mjs`）全部通过；`python build.py --offline --proxy none` 产出 `dist/Magpie-KSU-v1.2.2.zip`。

#### v1.2.1：内核代理设置（让内核与插件宿主走 VPN / 代理 App 的本地端口）、自检增强

- **背景（手机实测）**：用户反馈打开 VPN 后「发现」页仍提示「无法连接 GitHub，下面是之前获取的列表」。手机 root shell 实测：
  - `api.github.com/search/repositories?...&per_page=1` 直连 200（0.88s）、开 VPN 也 200（1.86s），`github.com` 的 DNS/TCP/TLS 均正常；
  - 三个插件目录源返回 200 但文件 `tagged.json` 高达 11.46 MB，15 秒内都下不完：未开 VPN 时 `usemagpie.ai` 仅收到 20 KB、`cdn.jsdelivr.net` 收到 4.96 MB（约 330 KB/s，下完需约 34 秒）、`raw.githubusercontent.com` 收到 0 字节；开 VPN 时三者 15 秒分别约 0.6–1.5 MB（约 40–100 KB/s）。而内核 v0.1.6712 的 `askCatalog` 对每个目录源只给 **12 秒** 超时（`context.WithTimeout(ctx, 12*time.Second)`，上限 16 MB），按此速度必然 `context deadline exceeded`（日志里已有 `catalog: context deadline exceeded`），随后回退到 GitHub 搜索 + 逐个仓库读 `package.json`/npm，在 8 秒等待窗口内读不完，最终以旧缓存 + 报错展示。要把 11.46 MB 在 12 秒内下完需要持续约 1 MB/s（约 8 Mbps）以上，实测 VPN 线路远达不到；
  - Android VPN（TUN）按 UID 做策略路由，KernelSU 模块以 root（uid 0）启动的 magpie 不保证被 VPN 捕获；同时内核日志 `plugin: host starts with no proxy NODE_USE_SYSTEM_CA=1`、自检「系统 HTTP 代理：未设置」说明内核未拿到任何代理设置。
- **新增模块设置 `PROXY`（内核代理）**：`/data/adb/magpie/conf/module.conf` 新增 `PROXY=`（`ensure_conf` 自动补键），WebUI 设置卡片新增「内核代理（可选）」输入框与保存按钮，`magpie-ctl set PROXY <值>` 同步支持（`set PROXY ''` 清空即恢复直连）；支持 `http://`、`https://`、`socks5://`、`socks5h://`，只填 `host:port` 时自动补 `http://`，非法 scheme/字符/超长（>256）会被拒绝。
- **代理环境注入**：`magpie_env()` 在启动内核（`magpie web`）和 `restore` 子进程时，将 `PROXY` 导出为 `HTTPS_PROXY`、`HTTP_PROXY`、`ALL_PROXY`（含小写）并设置 `NO_PROXY=127.0.0.1,localhost,::1`；`PROXY` 留空时自动跟随系统全局 HTTP 代理（`settings get global http_proxy`，`null`/`:0` 视为未设置）；两者都没有时 `unset` 掉可能从调用环境继承的代理变量，保证「留空 = 直连」。内核侧 `internal/netproxy` 与官方 `Downloads` 上下文读取这些环境变量（插件目录、GitHub API/raw、npm、Bun 下载），插件宿主（Bun / git / npm）由内核经 `EnvDownloads` 继承，因此只要指向 VPN / 代理 App 的本地端口（回环连接不受 Android VPN UID 路由影响），内核与插件的全部外网请求都会稳定走该代理；若 magpie 自身设置里填了全局代理或插件下载代理（`proxy` / `pluginProxy`），以 magpie 设置为准。修改 `PROXY` 时若服务在运行会自动在后台重启生效，WebUI 保存后轮询 `action-status` 直到重启完成。
- **自检 `diag` 增强**：新增「内核代理（模块设置 / 跟随系统 / 未设置）」一行；读取运行中内核进程的 `/proc/<pid>/environ` 输出实际生效的 `HTTPS_PROXY`/`HTTP_PROXY`/`ALL_PROXY`（凭据部分以 `***` 掩码），用于确认重启后代理已注入；外网 `github.com` / `registry.npmjs.org` 探测由「3 秒内下载完整个首页正文」改为 HEAD 仅测响应头（`--max-time 5`），并在配置了代理时带 `-x <代理>` 测试（输出「（经代理）」），避免再把慢速链路误判为「无法访问 GitHub」，也顺便验证代理本身是否可用。
- **验证**：`_research/proxy_test/run.sh` 16 项全部通过（默认配置含 `PROXY=`、只填 `host:port` 规范化、`socks5://` 接受、非法 scheme/字符拒绝、`status` 输出 `PROXY=`、启动后内核环境含大小写 `HTTPS_PROXY/HTTP_PROXY/ALL_PROXY` 与 `NO_PROXY`、留空且无系统代理时不导出代理、跟随模拟系统 `http_proxy`、`socks5://` 配置生效）；`diag` 输出与掩码正常；`_research/smoke_backup/run_tests.sh` 178/0、`_research/test_upload_smoke_local.py` 51/0、`_research/test_webui.mjs` / `test_backup_webui.mjs`（19 场景）/ `test_fallback.mjs` / `test_spawn.mjs` 全部通过；`sh -n module/bin/magpie-ctl`、内联 JS `node --check` 通过。

#### v1.2.0：日志时间在落盘时换算为本机时区、手机端自检（Bun / 插件宿主 / 回环接口）

- **日志时间（手机端根治）**：v1.1.9 只在 WebUI 显示时换算，终端 `cat /data/adb/magpie/logs/magpie.log` 或下载日志文件看到的仍是 UTC（比本地早 8 小时）。根因是 Go 在 Android 上 `time.Local` 固定为 UTC 且忽略 `TZ`，内核自身无法修正。v1.2.0 新增 `bin/magpie-log`（Go 静态 ELF，Android arm64，内嵌 `time/tzdata`，无动态依赖），`magpie-ctl start` 把内核 stdout+stderr 经标准管道交给它，按 `getprop persist.sys.timezone`（空则回退 `date +%z`）把行首 `YYYY/MM/DD HH:MM:SS` 由 UTC 换算为本机时区后再追加到 `magpie.log`，首行写入 `# magpie-log: 行首时间已换算为本机时区（…）` 标记；工具缺失或无法执行时自动退回直写原始 UTC 日志。内核真实 PID 仍写入 `magpie.pid`，过滤进程 PID 写入 `run/logfilter.pid`，`stop` 一并清理。曾用 `mkfifo` 做中转，但 MSYS/Git Bash 的 FIFO 与原生二进制不兼容，改为 POSIX 标准管道（Android mksh 与桌面 sh 均支持）。
- **WebUI**：`utcLogToLocal()` 检测到 `# magpie-log:` 标记时跳过二次换算（防止旧逻辑再加一次偏移）；旧日志（无标记）仍按 UTC 解析换算。运行日志卡片头新增「自检」按钮，调用 `magpie-ctl wui diag` 把手机端诊断结果直接输出到日志框。**未添加任何网络/插件提示文案**（按要求保持界面干净）。
- **手机端自检 `magpie-ctl diag`**：输出本机时间、系统时区、内核进程、Web 端口 / 网关 3425 监听、日志时间换算是否可用、Bun 运行时缓存（`home/.cache/magpie/bun/*/magpie-bun*` 与 `data/cache/bun/*/magpie-bun*`）、`magpie-bun` 插件宿主进程、系统 HTTP 代理、外网 `github.com` / `registry.npmjs.org` 直连结果，并用手机本机 `curl` 带着 `?k=` 登录 Cookie 实测 `/`、`/api/state`、`/api/settings`、`/api/plugins` 的 HTTP 码、耗时与字节数（单项 3 秒上限，避免同步桥超时）。据此区分「内核接口没返回」「插件宿主/Bun 未就绪」「外网不可达」与「只是浏览器侧加载失败」。
- **验证**：`magpie-log` 在 Windows 测试通过时区换算（`Asia/Shanghai`、`America/New_York`、`MAGPIE_LOG_OFFSET=+0800`、非法日期透传）；用假内核桩实测 `magpie-ctl start` 管道：`2026/12/19 01:42:08` → `# magpie-log: 行首时间已换算为本机时区（UTC+08:00）` + `2026/12/19 09:42:08`，`stop` 后无残留进程/PID/FIFO；`diag` 对本地运行实例输出完整且 `wui diag` 返回 `__MPB1:0:…`；WebUI `utcLogToLocal()` Node 测试（带标记原样返回、旧日志仍换算）通过；`sh -n`、`node --check` 通过。

#### v1.1.9：日志时间按本机时区显示、去除启动探活产生的 `turned away` 日志噪声

- **背景**：反馈手机浏览器里插件 / 供应商 / 设置等界面加载不出（`Failed to fetch` / `同步失败`），且日志时间 00:37–00:50 与截图 08:58 对不上。核查结论：设备上的内核已是 v0.1.6712（最新发行版）；同一版本、同配置在本地复现时 `GET /` 与 `/api/plugins`、`/api/providers`、`/api/settings`、`/api/state`、`/api/lanes`、`POST /api/sync` 全部返回 200，不是内核缺陷；模块只负责启动内核、不代理 API，问题在手机端环境（网络无法访问 GitHub / npm 导致插件宿主 Bun 下载与插件更新卡住，或浏览器 Cookie / 代理劫持 127.0.0.1）。GitHub issue 中也没有完全匹配的已知问题（最接近的 #4198 是 iOS Safari 的 CSP `connect-src`，与 Android 浏览器不同）。
- **日志时间**：`magpie web` 用 Go `log` 输出时间；Go 标准库 Android 端的 `initLocal()` 固定 `localLoc = *UTC` 并忽略 `TZ` 环境变量（`time/zoneinfo_android.go` 中仍为 TODO），因此内核日志行首时间是 UTC，比东八区本地时间早 8 小时；模块自身日志由系统 `date` 生成，本来就是本地时间。修复放在 WebUI：读取日志时把行首 `YYYY/MM/DD HH:MM:SS` 按 UTC 解析后换算为浏览器本地时区，并在末尾标注「已按本机时区 UTC±HH:MM 换算显示」。
- **探活日志噪声**：`magpie-ctl` 的 `port_listening()` 原先优先 `curl GET http://127.0.0.1:<端口>/`（不带 Cookie）探测端口，服务一启动就会在 `magpie.log` 留下 `magpie web: turned away / from 127.0.0.1:xxxxx: no cookie sent`（日志 00:50:01 那条即来自探活，不是浏览器故障）。现改为优先读 `/proc/net/tcp`、`/proc/net/tcp6` 的 `0A`（LISTEN）状态匹配本地端口，不发任何 HTTP 请求；仅当 `/proc/net/tcp` 不可读时才退回 curl。
- **验证**：`sh -n` 与 JS 语法检查通过；`port_listening` 用桩 `/proc/net/tcp` 验证 LISTEN 命中、未监听、无匹配与回退路径；日志换算在 Node 中以 UTC、UTC+8、UTC-5 三个时区验证（`2026/12/19 00:37:01` → UTC+8 显示 `2026/12/19 08:37:01`）；原有备份恢复、上传、WebUI 测试回归通过；`python build.py --offline --proxy none` 重新打包 `dist/Magpie-KSU-v1.1.9.zip`（内置内核 v0.1.6649，若设备已装更新版本则仍保留现有内核）。

#### v1.1.8：修复「输入口令后一直卡在恢复中 / 重进 WebUI 提示恢复失败」

- **现象**：在 WebUI 输入备份口令点恢复后页面长时间停在「正在恢复…」；退出重进 WebUI 顶部横幅显示「恢复失败：2026/12/18 06:24:16 plugins: Bun runtime not ready: downloading Bun 1.4.2 to /data/adb/magpie/data/cache/bun/1.4.2/magpie-bun」，配置（settings/profiles/library 等）没有恢复。
- **根因**：官方 `magpie restore` 在恢复 provider 之后会同步执行 `AddPlugins` → `plugin.Bun()`；当备份里含插件且本机尚无 Bun 运行时时，`Bun()` 会从 GitHub 下载 Bun 1.4.2（10 分钟上下文、60 秒停滞才判失败、失败重试 5s/20s），期间**没有任何进度输出**。设备网络访问 GitHub 缓慢，下载长时间停在 30 KB，「正在恢复」看起来永远不动；最终 `magpie` 进程被 Android 后台清理/信号终止（退出码非 0），脚本兜底把 `restore.out` 最后一行 Go 日志当作错误原因展示，于是重进 WebUI 看到红色的「恢复失败：<时间戳> plugins: Bun runtime not ready…」，而此时 settings/profiles 等后续数据尚未恢复（半完成状态）。
- **修复**：
  1. **插件阶段 Bun 隔离**：`cmd_restore` 先查找本机可用的 Bun（`data/cache/bun/*/magpie-bun`、`data/cache/bun/*/bun`、`home/.bun/bin/bun`、PATH 中的 `bun`，并实际执行 `--version` 验证）；找到则通过官方 `MAGPIE_BUN` 环境变量传给插件阶段；**找不到时指向不存在的哨兵路径**（`$TMP_DIR/.magpie-no-bun`，恢复结束即清理）——官方 `plugin.Bun()` 遇到已设置的 `MAGPIE_BUN` 直接返回、不下载 Bun，插件安装随即快速失败并被官方记入 `PluginErrors`，`magpie restore` 继续恢复 settings / profiles / agents / library / memory 等其余全部数据并**正常退出（退出码 0）**；
  2. **恢复超时兜底**：默认 180 秒（环境变量 `MAGPIE_RESTORE_TIMEOUT` 可覆盖），超时由 `run_with_timeout` 先 TERM 后 KILL 终止官方进程，映射为「恢复失败：恢复操作超时（超过 N 秒未完成）已被中断，部分数据可能已写入，请检查后重试」；被系统终止（137/143）映射为「恢复失败：恢复进程被系统终止，部分数据可能已写入，请重试」；官方 Go 日志行（时间戳 + `plugins: Bun runtime not ready…`）不再作为错误原因直接展示；
  3. **插件未安装明确提示**：恢复成功但官方输出 `Couldn't add the plugin <spec>: ...` 时，追加中文说明——「插件未安装（N 个）：<插件列表>」「说明：本机尚无 Bun 运行时，已跳过插件安装以免恢复长时间卡住；其余数据已全部恢复。」或「插件安装失败（可能是网络或插件包问题）；其余数据已全部恢复…」及处理建议，同时保留官方原始输出行与统计；
  4. **恢复阶段可见**：新增 `run/action.msg` 记录当前阶段（正在停止 Magpie 服务 / 正在恢复备份数据 / 正在重启 Magpie 服务），`action-status` 在 RUNNING 时输出 `MSG_B64`；WebUI 恢复中在状态区显示阶段与已用秒数，恢复/后台操作等待上限调整为 240 秒，超时（errno 124）提示「恢复操作耗时较长，后台仍在处理…」而不是报失败，并恢复按钮；
  5. **镜像设置传给官方内核**：`magpie_env` 将模块设置里的 `GH_MIRROR` 映射为官方识别的 `MAGPIE_MIRRORS=1` 与 `MAGPIE_GITHUB_MIRROR=<镜像>`（对 `magpie web` 进程与恢复子进程都生效），官方下载（Bun / 插件等）会走同一镜像；
  6. 恢复成功但含插件告警时，WebUI 状态区用警示色（`.msg.warn`）展示，toast 仍为「恢复成功：文件名」。
- **验证**：`sh -n` 与 JS 语法检查通过；`_research/smoke_backup/run_tests.sh` 共 178 项全部通过（哨兵 `MAGPIE_BUN` 传入且不残留、无 Bun 恢复 rc=0、插件失败中文告警/缺 Bun 说明/处理建议/保留官方原始行、已有可用 Bun 时改传其真实路径且说明文案切换、`GH_MIRROR` → `MAGPIE_MIRRORS=1` + `MAGPIE_GITHUB_MIRROR`、原始 Go 日志行不直接展示、进程被终止与超时映射、慢速恢复期间 `MSG_B64` 阶段提示、直接命令行 `restore` 告警输出）；`_research/test_backup_webui.mjs` 19 个场景全部通过（新增 `restore_progress` 8 项、`restore_plugins` 6 项）；其余 `_research/test_webui.mjs`、`test_fallback.mjs`、`test_spawn.mjs`、`test_parse.sh`、`test_upload_smoke.py`（51 项）回归全部通过。

#### v1.1.7：WebUI 直接选文件导入备份；修复导入误报「超过 2GB」

- **背景**：v1.1.6 的导入入口只能手动填写 `/sdcard/...` 路径，且真机上导入任意非空文件都会提示「备份文件超过 2GB，无法导入」（实际文件只有几百 KB）。
- **2GB 误报根因**：`cmd_import` 用 `[ "$im_sz" -gt 2147483648 ]` 判断上限，而 Android 自带的 `/system/bin/sh`（mksh）算术是 32 位有符号，常量 `2147483648` 会溢出成 `-2147483648`，任何正整数大小都大于它，于是所有非空文件都被判成超过 2GB。
- **改动**：
  1. `magpie-ctl` 新增 `size_gt_2g()`：先按位数判断，10 位数再拆成高 5 位 / 低 5 位（均小于 2^31）比较，全程不出现溢出常量；`cmd_import` 与上传导入统一调用（2147483648 字节允许，2147483649 字节拒绝）；
  2. 新增 WebUI 上传导入子命令 `wui upload-begin / upload-append / upload-finish / upload-abort`：WebView 的 `<input type="file">` 只给页面 `content://` 流、拿不到真实路径，因此由页面用 `File.slice()` 读取所选文件、按 48 KB 分块转 base64 经 `ksu.exec` 传给脚本，写入模块私有 `tmp/upload-<token>.part`；分块传完后 `upload-finish` 复用 `backup_validate()` 校验信封格式，通过后按原扩展名移入 `backups/upload-*`（与手动路径导入同一套校验与命名）；无效/截断/超版本/空文件拒绝并清理临时分块；token 仅允许 `[A-Za-z0-9_-]{1,64}`，`upload-begin` 自动清理上次异常中断遗留的分块；
  3. WebUI 导入区新增「选择备份文件并导入」主按钮（触发系统文件选择器，无需手动输入路径），上传/校验期间在 `#backupMsg` 显示「正在读取/上传 x/y」进度，成功后提示去列表点「恢复」并输入 Passphrase/口令；单文件上限 64 MB（超出提示改用手动路径导入）；原路径输入保留在「手动填写路径导入（备用）」折叠区；上传期间禁用按钮，失败自动调用 `upload-abort` 解锁并同步 toast 与状态区错误提示。
- **验证**：`sh -n` 与 JS 语法检查通过；`_research/test_upload_smoke.py` 51 项全部通过（456 B 多分块与 385 KB 真实备份分块上传字节一致、`.magpie-backup`/`.mpb` 扩展名保留与类型识别、非备份/截断/超版本/空文件拒绝并清理临时分块、abort/非法 token/会话失效/非法 base64 处理、`size_gt_2g` 边界值、代码中不再残留 `-gt 2147483648`）；`_research/smoke_backup/run_tests.sh` 原有 135 项回归全部通过；`_research/test_backup_webui.mjs` 新增 6 个选文件导入场景共 40 项断言并通过，原有 11 个场景 67 项断言无回归；`_research/test_webui.mjs` 7 条流程退出码均为 0。

#### v1.1.6：备份恢复支持官方 `.magpie-backup` 格式与恢复口令输入

- **背景**：官方 `magpie backup` / 设置页导出生成的是 JSON 信封备份（`{"format":"magpie-backup","version":1..3,"kdf":"pbkdf2-sha256","iterations":600000,"salt":...,"nonce":...,"data":...}`），载荷用口令经 PBKDF2-SHA256 派生密钥后以 AES-256-GCM 加密；官方 `magpie restore <file>` 在非终端场景下从 **stdin 第一行** 读取 Passphrase，口令错误返回 `wrong passphrase, or the file was changed`。旧版模块只接收 `.mpb` 扩展名、界面也没有恢复口令输入框，无法导入/恢复官方备份。
- **改动**：
  1. `magpie-ctl` 新增不依赖口令的 `backup_validate()`：校验 `format=magpie-backup`、`kdf=pbkdf2-sha256`、必填字段（version/iterations/salt/nonce/data）、`version` 范围（1–3，超过 3 提示先更新内核）、`iterations` 范围（100000–10000000）与文件尾部完整性；导入与恢复前都会先校验，无效文件不会进入备份列表，也不会打断正在运行的服务；
  2. `import` / `restore` / `remove-backup` / `export` 同时接受 `.mpb` 与 `.magpie-backup`；导入按内容而非扩展名校验，官方文件保留原扩展名存为 `upload-*.magpie-backup`，`backup-list` 新增类型 `official`（WebUI 显示「官方备份」标签）；
  3. 恢复流程与官方一致：非快速备份必须提供口令，口令经 base64 从 WebUI 传入脚本，再以 `printf '%s\n' "$pass" | magpie restore <file>` 从 stdin 第一行传给官方内核；快速备份仍自动使用 `BACKUP_KEY`，无需输入口令；
  4. 按官方错误语义映射中文提示：口令错误/文件被改动 →「恢复失败：口令错误或备份文件已损坏」；更新版本创建 →「恢复失败：该备份由更新版本的 magpie 创建，请先更新内核」；非备份文件 →「恢复失败：不是有效的 magpie 备份文件」；空口令/缺少 stdin 口令 →「恢复失败：未提供备份口令」；其他错误保留官方最后一行；失败时先恢复原先运行中的服务并写入 `run/error.txt`，成功后清除错误记录；
  5. WebUI 恢复官方/加密备份时弹出密码输入框（官方备份标题「恢复官方备份」、占位符「官方备份口令（Passphrase）」并说明恢复期间服务会短暂停止），新增 `#backupMsg` 状态反馈区：恢复中显示「正在恢复…」，成功显示恢复结果与官方统计详情，失败显示中文原因；导入区补充 `.magpie-backup` 示例与说明，导入/快速备份/加密备份结果同步在状态区与 toast 展示，操作期间按钮禁用并兜底解锁。
- **验证**：`sh -n` 与 JS 语法检查通过；`_research/smoke_backup/run_tests.sh` 135 项桩测试全部通过（真实官方备份样本导入与类型识别、各类损坏/超版本/缺字段/非法 KDF/非法迭代次数文件拒绝、口令缺失/非法编码/错误口令映射、快速备份与加密备份回归、删除/导出/列表忽略杂项）；真实 `magpie.com` 端到端验证（隔离 HOME 生成的官方备份经脚本恢复成功、错误口令映射中文提示、用户提供的官方 `magpie.magpie-backup` 被格式校验接受且错误口令正确映射）；`_research/test_backup_webui.mjs` 覆盖官方备份口令弹窗/成功/失败/空口令/取消、加密备份弹窗、快速备份免口令、导入校验/成功/失败、快速/加密备份共 11 个场景全部通过，原有 `_research/test_webui.mjs` 7 条流程无回归。

#### 备份 / 恢复

- **备份格式**：模块备份与官方备份使用同一套 JSON 信封（`magpie-backup` v1–3，`kdf=pbkdf2-sha256`，`iterations` 100000–10000000，AES-256-GCM），模块 `.mpb` 只是文件名/扩展名不同；因此官方 `.magpie-backup` 可直接导入并恢复，模块导出的 `.mpb` 改名为 `.magpie-backup` 也可被官方 `magpie restore` 读取。
- **快速备份**：`magpie backup --no-usage <file>`，口令为 `module.conf` 中的 `BACKUP_KEY`（自动管理，恢复无需输入）；文件名 `quick-<时间>-<pid>.mpb`，仅保留最近 `BACKUP_KEEP`（默认 5）份；
- **加密备份**：WebUI 输入口令，口令经 base64 传给脚本（避免命令行明文与特殊字符问题），文件名 `enc-<时间>-<pid>.mpb`；
- **导入**：两种方式——① WebUI 直接点「选择备份文件并导入」从系统文件选择器挑选文件，页面按 48 KB 分块 base64 上传到 `tmp/upload-<token>.part`（`upload-begin` / `upload-append` / `upload-finish`，失败或取消时 `upload-abort` 清理），传完后同一套 `backup_validate()` 校验并移入备份目录；② 命令行 `import <路径>` 或 WebUI「手动填写路径导入（备用）」按路径读取；两者都按内容校验并导入官方 `.magpie-backup` 与模块 `.mpb`（按来源保留原扩展名：`upload-<时间>-<pid>.magpie-backup` 或 `upload-<时间>-<pid>.mpb`），上限 2 GB（用 `size_gt_2g()` 规避 mksh 32 位溢出误判）；`backup-list` 类型包含 `quick`（快速）/ `official`（官方）/ `import`（外部导入）/ `enc`（加密）；
- **恢复**：先校验文件名（只允许 `[A-Za-z0-9._-]` 且 `.mpb`/`.magpie-backup`）与备份信封格式（无口令校验，失败直接报错且不打断运行中的服务）；快速备份自动使用 `BACKUP_KEY`，其余备份必须提供口令；非终端下口令从 stdin 第一行传给 `magpie restore <file>`，运行中先停止服务，恢复完成后按需重启服务；错误已映射为中文提示：
  - 口令错误/文件损坏 →「恢复失败：口令错误或备份文件已损坏」
  - 备份来自更新版本 →「恢复失败：该备份由更新版本的 magpie 创建，请先更新内核」
  - 非 magpie 备份 →「恢复失败：不是有效的 magpie 备份文件」
  - 空口令/缺少口令 →「恢复失败：未提供备份口令」或「请输入该备份的加密口令」
  - 超时（默认 180 秒，`MAGPIE_RESTORE_TIMEOUT` 可覆盖）→「恢复失败：恢复操作超时（超过 N 秒未完成）已被中断，部分数据可能已写入，请检查后重试」
  - 被系统终止（退出码 137/143）→「恢复失败：恢复进程被系统终止，部分数据可能已写入，请重试」
  - 其他 →「恢复失败：<官方最后一行错误>」
- **恢复时的插件处理（v1.1.8）**：官方 `magpie restore` 默认会在恢复 provider 后同步下载 Bun 并安装备份中的插件（网络差时会长时间无输出甚至卡死）。模块恢复时通过 `MAGPIE_BUN` 隔离插件阶段：本机已有可用 Bun 则直接传给官方使用，安装失败只在结果中告警；本机没有 Bun 则跳过插件安装（不下载），其余配置全部正常恢复并返回成功；未安装的插件会以「插件未安装（N 个）：…」列出，之后可在 magpie 插件页面重新添加（或在 magpie 中开启「国内镜像」后重试）。
- **镜像设置**：模块设置里的 `GH_MIRROR` 会作为 `MAGPIE_MIRRORS=1` + `MAGPIE_GITHUB_MIRROR` 传给官方内核（`magpie web` 与 `magpie restore` 子进程均生效）。
- **代理设置（v1.2.1）**：模块设置里的 `PROXY` 会作为 `HTTPS_PROXY` / `HTTP_PROXY` / `ALL_PROXY`（含小写）与 `NO_PROXY=127.0.0.1,localhost,::1` 传给官方内核及其子进程（`magpie web`、插件宿主 Bun、`restore` 子进程均生效）；`PROXY` 留空时自动跟随 Android 系统全局 HTTP 代理（`settings get global http_proxy`），两者都没有则清掉继承的代理变量保持直连。详见下文 v1.2.1 说明。
- **导出**：保留原扩展名复制到手机下载目录（`.mpb` 与 `.magpie-backup` 均可）。

### 6. `webroot/index.html`（KSU WebUI）

- 单文件实现，不依赖任何外部资源，离线可用；
- 调用 `sh /data/adb/modules/magpie_ksu/bin/magpie-ctl wui <子命令>`：优先走管理器**单参同步** `window.ksu.exec(cmd)`（Baka-SU 与 KernelSU 都提供，不经过 `loadUrl("javascript: ...")` 回调注入，最可靠）；返回文本是单行 `__MPB1:<退出码>:<base64>`，由 `decodePayload()` 解出完整 stdout 与退出码。启动时先用 `echo __mp_sync_probe_ok` 探测同步 exec 是否可用，不可用时才回退 `window.ksu.spawn()`（args 传 `JSON.stringify([...])`，带超时）或 `exec(cmd, options, callback)` 回调式；同步调用前会先让出一帧，避免「正在…」文案来不及绘制；
- 通过 `window.ksu_download.openExternal(url)` 作为无法 `am start` 时的浏览器跳转兜底；
- 页面内容：
  - **服务状态**：运行状态、PID、内核版本、Web 端口、Web 界面地址、AI 网关地址；主按钮在「启动服务（未安装内核时为下载内核并启动）／停止服务」之间循环切换，
    运行中另显示「打开 Web 界面」「重启」两个次级按钮；
  - **内核更新**：当前版本、最新版本、发布时间、安装包大小、上次检查/更新时间；「检查更新」「立即更新 / 下载内核 / 重装当前版本」；更新时显示进度条与下载字节；上次更新被中断时自动显示错误提示并允许重新更新；
  - **配置备份与恢复**：快速备份、口令加密备份、备份列表（恢复 / 导出 / 删除，支持官方 `.magpie-backup` 与模块 `.mpb`）、导入外部备份（「选择备份文件并导入」文件选择器分块上传，先校验格式再入列表；保留「手动填写路径导入（备用）」折叠入口）；官方/加密备份恢复时弹窗输入口令，操作状态与结果显示在备份卡片内；
  - **设置**：开机自启动、开机自动检查更新（仅提示，不自动下载）、Web 端口、GitHub 加速镜像（提供 `gh-proxy.org` / `gh-proxy.com` / `fastgit.cc` / `xsadwsd.kdns.fr` 一键填入按钮）、内核代理（可选，如 `http://127.0.0.1:7890`；留空跟随系统全局 HTTP 代理）；
  - **运行日志**：最近 150 行 `magpie.log`（v1.2.0 起内核日志在落盘时已由 `magpie-log` 换算为本机时区并带 `# magpie-log:` 标记，前端不再二次换算；旧日志仍由前端按 UTC 换算并标注）；卡片头有「自检」按钮，一键输出 `magpie-ctl diag` 的手机端诊断（含内核代理与内核运行环境代理、经代理的外网 HEAD 探测）；
  - **错误提示**：顶部横幅显示最近一次失败原因，可点「知道了」关闭；操作结果以 toast 提示。

---

## 四、权限与自启动处理

| 项目 | 处理方式 |
| --- | --- |
| 数据目录权限 | `/data/adb/magpie` 下配置/备份/临时/家目录 700，日志与便携 data 目录 755；模块以 root 运行 |
| 配置文件 | `module.conf` umask 077 创建并 chmod 600；内含 `WEB_KEY`、`BACKUP_KEY`（各 32 位随机 hex） |
| 备份文件 | 创建后 chmod 600 |
| 模块脚本 | `action.sh`、`service.sh`、`uninstall.sh`、`customize.sh`、`bin/magpie-ctl`、`bin/magpie-log` 均 chmod 755 |
| WebUI 文件 | `webroot/` 755，`index.html` 644；SELinux 上下文交由管理器安装时处理，不手动 `chcon` |
| 开机自启动 | `service.sh`（KSU 自动以 `late_start` 阶段执行）等待开机完成后后台启动；可在 WebUI 设置中关闭 `AUTOSTART` |
| 自动检查 | `AUTO_UPDATE=1` 时开机后后台检查 GitHub，24 小时内只检查一次并仅在页面提示有新版本；**不会自动下载**，用户确认后才更新（更新失败自动回滚） |
| 卸载 | `uninstall.sh` 先停止服务并结束残留的 magpie 进程，再 **彻底删除整个 `/data/adb/magpie`**（内核、配置、备份、日志、home、data、tmp 全部清除），模块不留残余；用户主动导出到 `/sdcard/Download` 的 `.mpb` / `.magpie-backup` 备份属于用户文件，不会删除 |

---

## 五、安装与使用（Baka-SU / KernelSU / Magisk）

### 安装

1. 将 `dist/Magpie-KSU-v1.2.2.zip` 传到手机；
2. 打开 **Baka-SU / KernelSU 管理器 → 模块 → 从本地安装**，选择该 zip；
3. 安装完成后**重启手机**（让 `service.sh` 生效，首次也可不重启直接点「执行」）；
4. 在模块列表中能看到「Magpie 便捷模块」。

> Magisk 用户同样可在 Magisk App → 模块 → 从本地安装，`action.sh` 的「执行」按钮在 Magisk 中可用；WebUI 需要 KernelSU / Baka-SU 管理器提供的 WebView 环境。

### 首次使用（最简流程）

1. 在管理器模块页面点 **「执行」** 按钮；
2. 安装包已内置官方 arm64 内核（安装时自动部署到 `/data/adb/magpie/magpie`），无需联网下载，直接启动服务；
3. 启动成功后自动跳转到系统浏览器打开 magpie Web 界面（`http://127.0.0.1:3430/?k=<密钥>`）；
4. 在 magpie 页面里按官方指引配置模型 API Key 即可使用。

> 也可以从模块卡片的 **WebUI** 进入图形界面：内核已就绪时主按钮为 **「启动服务」**；若使用 `--no-bundle` 构建的包或内核确实缺失，主按钮显示为 **「下载内核并启动」**，点击后先弹确认框，确认后才带进度条下载，完成后自动启动并打开浏览器。

### 模块卡片「执行」按钮的行为

| 当前状态 | 点击「执行」的结果 |
| --- | --- |
| 服务未运行、内核已装 | 启动服务并打开浏览器 |
| 服务未运行、内核未装 | 先本地部署安装包内置内核并启动；连内置内核都没有时只提示去 WebUI 下载，**不自动下载** |
| 服务运行中 | 停止服务（再点一次「执行」即可重新启动） |

> 「执行」按钮是启动 / 停止二态循环：未运行 → 启动并自动打开浏览器；运行中 → 停止服务。
> 若设备上没有可用浏览器，启动时会提示手动访问脚本输出的地址。

### WebUI 使用

- **服务卡片**：查看状态与地址；主按钮在「启动服务 ↔ 停止服务」之间循环切换（在 WebUI 内启动不会跳外部浏览器，需要浏览器点「打开 Web 界面」），运行中另显示「打开 Web 界面 / 重启」。
- **内核更新**：点「检查更新」获取最新 Release 信息；有新版时点「立即更新」并确认，进度条实时显示下载与校验；无新版时可「重装当前版本」修复内核。下载内核、更新、重装都会先弹确认框，取消则不会产生任何下载。
- **配置备份**：
  - 「快速备份」：一键完成，无需口令；恢复时直接点该备份的「恢复」并确认；
  - 「加密备份」：先在输入框设置口令（至少 6 位）再点「加密备份」；恢复时需输入当时的口令；
  - 「导入外部备份」：支持官方备份 `.magpie-backup`（magpie 设置页导出或 `magpie backup` 命令生成）与模块 `.mpb`。直接点「选择备份文件并导入」→ 在系统文件选择器里选中备份文件，页面会自动分块上传并校验格式（非法文件会提示原因并拒绝导入）→ 上方列表出现「官方备份」或「外部导入」项 → 点该备份的「恢复」，官方/加密备份需在弹窗输入 Passphrase/口令。若管理器不支持文件选择器，可展开「手动填写路径导入（备用）」，把文件放到手机「下载」目录后填写完整路径（如 `/sdcard/Download/magpie.magpie-backup`）再点「导入」；
  - 「导出」：把备份复制到手机下载目录（保留原扩展名），便于分享或长期保存；
  - 「删除」：二次确认后删除该备份。
- **设置**：开关「开机自启动」「开机自动检查更新」（仅提示，不自动下载）；修改 Web 端口（1024–65535，服务运行中会在后台自动重启到新端口并刷新状态）；填写 GitHub 加速镜像（可点推荐镜像按钮一键填入，或只填域名如 `gh-proxy.org`，保存时自动补全 `https://` 与末尾 `/`；留空为直连）；填写内核代理 `PROXY`（可只填 `127.0.0.1:7890`，保存时补全 `http://`；支持 `http://` / `https://` / `socks5://`；运行中保存会自动重启服务以应用代理）。

#### 推荐 GitHub 加速镜像

| 镜像 | 说明 |
| --- | --- |
| `https://gh-proxy.org/` | 首选，API 与下载均可用 |
| `https://gh-proxy.com/` | 备选，API 与下载均可用 |
| `https://fastgit.cc/` | 下载较快，不支持 API（自动改用重定向方式取版本号） |
| `https://xsadwsd.kdns.fr/` | 下载较快，不支持 API（同上） |
| `https://tvv.tw/` | 备用 |
| `https://github.ednovas.xyz/` | 备用 |

> `ghfast.top`、`ghproxy.cc`、`gh.llkk.cc` 等镜像当前已失效或被限流，不要再填。镜像失效时换一个即可，留空则直连 GitHub。也可手动写入 `/data/adb/magpie/conf/module.conf` 的 `GH_MIRROR=` 行。
- **运行日志**：点「刷新」查看最近运行日志，便于排查问题。

### 常见问题

| 现象 | 可能原因与处理 |
| --- | --- |
| 首次启动长时间停在下载 | 网络访问 GitHub 较慢：在 WebUI → 设置 → 点选推荐的「GitHub 加速镜像」后重试 |
| 更新过程中退出 WebUI，再进入卡住或打不开 | v1.1.0 已修复：后台更新完全脱离 WebUI 会话；若更新被系统杀掉，重新进入 WebUI 会提示「上次内核更新被中断」并可直接重新点击更新 |
| 打开 WebUI 白屏 / 很久才显示 / 页面卡住点不动 | v1.1.1 修复首帧阻塞，v1.1.2 修复 `ksu.spawn` 参数格式，v1.1.4 改为单参同步 `ksu.exec` + 单行 base64 载荷（不依赖 `loadUrl` 回调注入），并拆分 `bootDone`/`statusLoaded` 门控；v1.1.5 修复 `latest.json` 解析在 toybox `sed` 上回溯卡死。升级到 v1.1.6 即可，一般**不需要删任何文件**；如果升级后仍白屏，先强停管理器再重进，仍不行再卸载重装模块（注意：卸载会彻底删除 `/data/adb/magpie` 里的全部配置和备份，重装后需重新配置；覆盖安装升级则不会丢数据） |
| 状态三块一直不显示 / 点「启动服务」整页卡死 | v1.1.5 已修复：旧版 `status` 用回溯型 `sed` 解析 54KB 单行 `latest.json`，Android toybox `sed` 灾难性回溯导致命令永不返回，同步 `ksu.exec` 把 WebView 的 JS 线程永久占住。现改为线性解析（不再依赖 `awk`/回溯正则）、`wui` 子命令 20 秒超时兜底，并把启动/停止/重启/恢复/改端口重启改为后台执行 + 轮询。升级到 v1.1.6 即可，无需删除任何数据 |
| WebUI 一直停在「正在读取…」/ 按钮全部灰掉点不动 | v1.1.4 已修复：改用单参同步 `ksu.exec` + `__MPB1` 单行 base64 载荷，不再依赖 `loadUrl("javascript: ...")` 回调注入；读取失败也会放开按钮并在顶部横幅显示原因。升级到 v1.1.4 即可 |
| 模块卡片「执行」按钮只启动不停止 / 每次点都跳浏览器 | v1.1.2 已改为启动 ↔ 停止循环：运行中点击会停止服务；WebUI 内点启动不再自动跳浏览器 |
| 「检查更新」转圈很久 / 超时 | v1.1.4 改为后台检查 + 轮询，最长约 3.5 分钟；网络慢时在「设置」里选一个可用的 GitHub 加速镜像后重试 |
| 启动后想停止服务 | 运行中主按钮会变成「停止服务」，再点一次即停止（同一按钮循环切换）；「打开 Web 界面」在旁边的独立按钮里 |
| 提示「已有更新任务正在进行」 | 说明后台更新确实在跑，等进度条走完即可；若进程已不存在，脚本会校验 PID 并自动清理残留锁 |
| 关闭 Baka-SU / 切后台 / 锁屏后服务停止、日志突然中断或端口打不开 | v1.2.2 已修复：从 WebUI 启动的内核原先会留在管理器 App 的 cgroup 里，被 Android `PhantomProcessReaper` 当幽灵进程杀掉（App 缓存冻结时也会被冻结）。v1.2.2 起 `magpie-ctl` 启动时先把进程树移出 App cgroup 并在新会话（`setsid`）中运行内核与日志过滤器；升级模块并重启服务后生效。可在 WebUI 运行日志卡片点「自检」确认「内核 cgroup」为 `0::/`（或各层级根 cgroup）而非 `…/apps/uid_…/pid_…` |
| 启动失败：内核缺失或损坏 | 在「内核更新」点「重装当前版本」重新下载 |
| 输入口令后一直停在「正在恢复…」/ 重进 WebUI 提示「恢复失败：…plugins: Bun runtime not ready…」 | v1.1.8 已修复：旧版恢复时官方内核会同步从 GitHub 下载 Bun 运行环境（无进度输出），网络慢时长时间卡住并被系统清理，导致恢复半途失败、只恢复了一部分数据。升级到 v1.1.8 后恢复会跳过 Bun 下载（无 Bun 时仅跳过插件安装并在结果里列出未安装插件），其余配置正常恢复；升级后请**重新对同一份备份点一次「恢复」**，把上次半完成状态补齐 |
| 恢复成功但提示「插件未安装（N 个）」 | 其他数据已全部恢复；本机暂无 Bun 运行时（或插件安装失败）。恢复服务/联网后，在 magpie 的插件页面重新添加列出的插件；若用「国内镜像」可在 magpie 设置中开启后再试 |
| 恢复提示「恢复操作超时」或「恢复进程被系统终止」 | 说明恢复在限定时间内未完成或进程被系统清理，可能只写入了一部分数据；请保持屏幕/WebUI 在前台后重试。如恢复确实很慢，可在 root shell 中用 `MAGPIE_RESTORE_TIMEOUT=300 magpie-ctl restore <文件> <口令B64>` 延长超时 |
| 恢复失败：口令错误或文件损坏 | 检查口令是否正确；加密备份口令遗失无法恢复，优先使用「快速备份」 |
| 恢复失败：备份由更新版本的 magpie 创建 | 先更新内核，再恢复该备份 |
| 导入提示「备份文件超过 2GB」但文件只有几百 KB | v1.1.6 及更早版本在 Android mksh 上做 `-gt 2147483648` 比较会发生 32 位溢出导致误报，升级到 v1.1.7 即可（改用 `size_gt_2g()` 按位比较） |
| 点「选择备份文件并导入」没反应 / 文件选择器打不开 | 当前管理器 WebView 未实现文件选择回调；展开「手动填写路径导入（备用）」填路径导入，或升级管理器 |
| 提示「所选文件超过 64MB」 | WebUI 上传为避免页面内存与同步桥卡顿限制单文件 64 MB；大文件请先放到手机存储，用「手动填写路径导入（备用）」导入 |
| 导入提示「不是有效的 magpie 备份文件」/「备份文件不完整」 | 文件不是官方 `magpie-backup` 信封，或复制/传输中断导致截断、损坏；请重新从 magpie 设置页导出或 `magpie backup` 生成后再导入 |
| 导入提示「该备份由更新版本的 magpie 创建」 | 该备份的格式版本高于当前内核支持的 v1–v3，先在「内核更新」升级 magpie 后再导入/恢复 |
| 恢复官方备份提示「口令错误或备份文件已损坏」 | 官方备份恢复需要输入生成备份时设置的 Passphrase（不是 Web 访问密钥）；确认输入无误，口令遗失无法恢复 |
| 日志里的时间比手机时间早 8 小时 | v1.2.0 起 `magpie-ctl start` 会用 `bin/magpie-log` 把内核（Go）的 UTC 行首时间在落盘时换算为手机本地时区（`magpie.log` 首行有 `# magpie-log: 行首时间已换算…` 标记），WebUI 与终端 `cat /data/adb/magpie/logs/magpie.log` 看到的都是本地时间。若首行没有该标记（旧日志、或 `magpie-log` 无法执行时的降级模式），日志仍为 UTC，WebUI 显示时会自动换算并标注；可在 WebUI 运行日志卡片点「自检」确认「日志时间换算：可用」 |
| 手机浏览器里插件 / 供应商 / 设置等界面一直显示骨架/加载中，或提示 `Failed to fetch` / `同步失败` | 页面骨架是前端在等待 `/api/state` 等接口返回，不等于接口报错。升级到 v1.2.1 后，在模块 WebUI 运行日志卡片点「自检」（或 root shell 执行 `sh /data/adb/modules/magpie_ksu/bin/magpie-ctl diag`），把输出反馈：若「接口 状态/设置/插件」均 HTTP 200 而浏览器仍空白，则是浏览器侧问题（用带 `?k=` 的完整链接打开、保留 Cookie、检查 VPN/TUN 是否劫持 `127.0.0.1:3430/3425`）；若接口失败/超时，看「Bun 运行时 / 插件宿主进程 / 内核代理 / 外网连通性 / 日志时间换算 / 内核 cgroup」几行即可定位是插件宿主未就绪、代理未生效、外网不可达还是内核未响应。注意本地日志 `magpie.log` 中 `plugin: host starts with no proxy NODE_USE_SYSTEM_CA=1` 表示内核启动插件宿主时未使用代理，可在模块设置「内核代理」填写代理 App 的本地端口。 |
| 开了 VPN，「插件 → 发现」仍提示「无法连接 GitHub，下面是之前获取的列表」 | 这不代表 `api.github.com` 不通：手机实测搜索 API 直连/VPN 均 200（0.88–1.86s）。原因是内核获取社区插件目录 `tagged.json`（约 11.5 MB）对每个源只等 12 秒，实测各源只有 40–330 KB/s，必然超时（日志 `catalog: context deadline exceeded`），随后回退逐个读 GitHub 仓库信息也因慢速/中断失败。要稳定加载需让内核走一条持续 ≥1 MB/s 的线路：① 在 VPN / 代理 App 里启用本地 HTTP 或 SOCKS 端口（如 Clash 混合端口 7890、v2rayNG 的 10809/10808），在模块 WebUI「设置 → 内核代理」填 `http://127.0.0.1:7890`（或 `socks5://127.0.0.1:10808`）并保存，服务会自动重启；也可在 magpie 自己的「设置 → 代理 → 插件下载」选自定义填同一地址（以 magpie 设置为准）。② 用 `magpie-ctl diag` 确认「内核运行环境代理」有输出、外网行显示「（经代理）」。③ 若经代理仍慢，换更快的节点/线路，或等待缓存的旧列表（失败后约 1 分钟才会重试）。Android VPN 的 TUN 按 UID 路由，不保证覆盖 root（uid 0）运行的 magpie，所以不要依赖 TUN 全局模式，优先用本地代理端口显式指定。 |
| 浏览器没有自动打开 | 手动复制 WebUI 上的「Web 界面地址」到浏览器打开（地址内已含密钥） |
| Web 界面要求重新输入密钥 | 密钥保存在 `/data/adb/magpie/conf/module.conf` 的 `WEB_KEY`，正常情况无需手动输入；浏览器清除登录态后用带 `?k=` 的完整地址访问即可 |

---

## 六、已知限制

- 仅支持 **arm64（aarch64）Android** 设备（上游只发布 `magpie-cli-android-arm64`）；
- 下载的是上游 `nogui` 构建，Web 页面与 AI 网关由同一个 `magpie web --gateway` 进程提供，不包含桌面 GUI 截图等能力；
- 自动更新依赖 GitHub API 可达；API 触发频率限制时会提示稍后重试（缓存 6 小时可减少请求）；
- 默认构建会内置 magpie 内核二进制（约 105 MB，`--no-bundle` 可关闭）；未内置时首次使用或重装需在线下载并做 SHA256 校验。
- 内置内核为打包那一刻的最新 Release，之后有新版本可在 WebUI 点「检查更新 → 立即更新」升级。

---

## 七、构建（自动内置最新内核）

仓库根目录的 `build.py` 负责「拉取最新内核 → 校验 → 打包」：

```sh
python build.py              # 默认：下载/复用缓存的最新 arm64 内核并打包到 dist/Magpie-KSU-v1.2.2.zip
python build.py --offline    # 离线：只用 build_cache/ 里已下载的缓存，不访问网络
python build.py --no-bundle  # 不内置内核（安装后再在线下载）
python build.py --proxy http://127.0.0.1:2080   # 手动指定下载代理
python build.py --proxy none                    # 强制直连，不走任何代理
```

**代理自动检测**：不传 `--proxy` 时，`build.py` 按「Windows 系统代理（注册表 ProxyEnable/ProxyServer）→ 环境变量 `HTTPS_PROXY/HTTP_PROXY` → 常见本地端口 2080/7890/7897/10808/10809/1080/8889/20171 → 直连」依次探测，每个候选先测 TCP 连通、再实测能否访问 github.com，只选真正可用的那个；调用 curl 时还会剥离环境里的代理变量（避免被 IDE/沙盒注入的失效代理劫持），单个源连续 30 秒低于 20KB/s 会自动放弃并换下一个源。实测经本机 Throne（127.0.0.1:2080）下载 105MB 内核约 14 秒（~7.5MB/s）。

- 版本信息来源：`api.github.com/repos/yetone/magpie/releases/latest`，失败自动尝试镜像 API；结果缓存于 `build_cache/latest.json`；
- 内核缓存：`build_cache/<tag>/magpie` 与 `SHA256SUMS`；命中且 SHA256 一致时直接复用，不重复下载；
- 下载源优先级：直连 GitHub → `gh-proxy.org` → `gh-proxy.com` → `fastgit.cc` → `xsadwsd.kdns.fr`，逐个尝试并校验 SHA256；
- 打包：写入 `module/bin/magpie` 与 `module/kernel.version`，zip 内 `bin/magpie` 等脚本带可执行权限位，打包后自动 `testzip` 校验并打印清单。
