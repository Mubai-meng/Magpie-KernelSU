#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""构建 Magpie 便捷模块安装包：自动下载最新发行版 magpie 内核并内置进 zip。

用法（在任务工作区根目录执行）：
    python build.py                # 下载最新发行版内核 + 打包
    python build.py --no-bundle    # 不内置内核（首次启动时在线下载）
    python build.py --offline      # 只用 build_cache 里已下载的内核打包
    python build.py --proxy http://127.0.0.1:2080   # 手动指定下载代理
    python build.py --proxy none   # 强制直连，不走任何代理

代理自动检测顺序（不传 --proxy 时）：Windows 系统代理（代理软件开启系统代理时写入注册表）
> 环境变量 HTTPS_PROXY/HTTP_PROXY > 常见本地端口（2080/7890/7897/10809/10808/1080…）> 直连。
每个候选都会先测 TCP 连通、再实测能否访问 github.com，只选用真正可用的那个，
避免环境里注入的失效代理把下载拖慢。
"""

import argparse
import hashlib
import json
import os
import re
import shutil
import socket
import subprocess
import sys
import time
import zipfile

ROOT = os.path.dirname(os.path.abspath(__file__))
MODULE = os.path.join(ROOT, "module")
CACHE = os.path.join(ROOT, "build_cache")
DIST = os.path.join(ROOT, "dist")
REPO = "yetone/magpie"
ASSET = "magpie-cli-android-arm64"
SUMS = "SHA256SUMS"
API = "https://api.github.com/repos/%s/releases/latest" % REPO
GH = "https://github.com/%s/releases/download" % REPO

# 与模块 WebUI 中推荐的加速镜像保持一致（按顺序尝试）
MIRRORS = [
    "https://gh-proxy.org/",
    "https://gh-proxy.com/",
    "https://fastgit.cc/",
    "https://xsadwsd.kdns.fr/",
]


def log(msg):
    print("[build] %s" % msg, flush=True)


def read_module_prop():
    props = {}
    with open(os.path.join(MODULE, "module.prop"), "rb") as f:
        text = f.read().decode("utf-8")
    for line in text.replace("\r\n", "\n").split("\n"):
        if "=" in line:
            k, v = line.split("=", 1)
            props[k.strip()] = v.strip()
    return props


def find_curl():
    """优先使用 Git 自带的 curl（Windows 自带的 System32\\curl.exe 配代理时可能卡住）。"""
    cands = [
        os.environ.get("CURL_BIN", ""),
        "E:/WorkBuddy_All/Git/mingw64/bin/curl.exe",
        "/usr/bin/curl",
        "/mingw64/bin/curl",
    ]
    for c in cands:
        if c and os.path.isfile(c):
            return c
    return shutil.which("curl") or "curl"


CURL_BIN = find_curl()

# 调用 curl 时剥离这些环境变量：代理只通过 -x 显式指定，避免被环境里注入的失效代理
# （例如 IDE / 沙盒设置的 HTTP_PROXY）悄悄劫持下载，导致速度极慢或直接 502。
_PROXY_ENV_KEYS = ("HTTP_PROXY", "HTTPS_PROXY", "ALL_PROXY", "http_proxy", "https_proxy", "all_proxy")
CURL_ENV = {k: v for k, v in os.environ.items() if k not in _PROXY_ENV_KEYS}


def curl(url, out=None, proxy=None, timeout=30, low_speed=False):
    cmd = [CURL_BIN, "-fsSL", "--connect-timeout", "10", "--max-time", str(timeout),
           "--retry", "2", "--retry-delay", "1"]
    if low_speed:
        # 连续 30 秒低于 20KB/s 就放弃当前源，换下一个（直连/镜像）
        cmd += ["--speed-limit", "20480", "--speed-time", "30"]
    if proxy:
        cmd += ["-x", proxy]
    else:
        cmd += ["--noproxy", "*"]
    if out:
        cmd += ["-o", out]
    else:
        cmd += ["-sS"]
    cmd.append(url)
    r = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, env=CURL_ENV)
    return r.returncode, r.stdout, r.stderr


def get_system_proxy():
    """读取 Windows 系统代理（HKCU Internet Settings），非 Windows 返回 None。"""
    try:
        import winreg
    except Exception:
        return None
    try:
        key = winreg.OpenKey(winreg.HKEY_CURRENT_USER,
                             r"Software\Microsoft\Windows\CurrentVersion\Internet Settings")
        enable, _ = winreg.QueryValueEx(key, "ProxyEnable")
        server, _ = winreg.QueryValueEx(key, "ProxyServer")
        if not enable or not server:
            return None
        s = str(server).strip()
        if "=" in s:
            parts = dict(p.split("=", 1) for p in s.split(";") if "=" in p)
            s = parts.get("https") or parts.get("http") or ""
        return normalize_proxy(s)
    except Exception:
        return None


def normalize_proxy(p):
    p = (p or "").strip()
    if not p or p.lower() in ("none", "off", "direct", "0", "false"):
        return None
    if "://" not in p:
        p = "http://" + p
    return p.rstrip("/")


def probe_proxy(proxy):
    """探测代理是否可用：TCP 可连 + 实际能访问 github.com。返回 (ok, 说明)。"""
    if proxy:
        hostport = proxy.split("://", 1)[-1].split("/", 1)[0]
        host, _, port = hostport.rpartition(":")
        host = host or "127.0.0.1"
        try:
            port = int(port)
        except ValueError:
            return False, "地址格式不正确"
        try:
            socket.create_connection((host, port), timeout=1.5).close()
        except OSError as e:
            return False, "端口不通（%s）" % e
        cmd = [CURL_BIN, "-sS", "-o", os.devnull, "-x", proxy, "--connect-timeout", "5",
               "--max-time", "10", "-w", "%{http_code}", "https://github.com/"]
    else:
        cmd = [CURL_BIN, "-sS", "-o", os.devnull, "--noproxy", "*", "--connect-timeout", "5",
               "--max-time", "10", "-w", "%{http_code}", "https://github.com/"]
    try:
        r = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                           env=CURL_ENV, timeout=15)
    except Exception as e:
        return False, str(e)
    code = r.stdout.decode("utf-8", "ignore").strip()
    if r.returncode == 0 and code[:1] in ("2", "3"):
        return True, "HTTP %s" % code
    return False, code or r.stderr.decode("utf-8", "ignore").strip()[:80]


COMMON_PROXY_PORTS = [2080, 7890, 7897, 10808, 10809, 1080, 8889, 20171]


def resolve_proxy(explicit):
    """决定下载用代理：显式参数 > 系统代理 > 环境变量 > 常见本地端口 > 直连。"""
    if explicit is not None and explicit.strip() != "":
        p = normalize_proxy(explicit)
        if p is None:
            log("按参数指定：不使用代理（直连）")
            return None
        ok, info = probe_proxy(p)
        if ok:
            log("使用指定代理：%s（%s）" % (p, info))
            return p
        log("指定代理 %s 不可用（%s），改为自动检测" % (p, info))
    cands = []
    sp = get_system_proxy()
    if sp:
        cands.append(("Windows 系统代理", sp))
    for k in ("HTTPS_PROXY", "https_proxy", "HTTP_PROXY", "http_proxy"):
        v = normalize_proxy(os.environ.get(k))
        if v:
            cands.append(("环境变量 %s" % k, v))
    for port in COMMON_PROXY_PORTS:
        cands.append(("本地端口 %d" % port, "http://127.0.0.1:%d" % port))
    seen = set()
    for name, p in cands:
        if p in seen:
            continue
        seen.add(p)
        ok, info = probe_proxy(p)
        if ok:
            log("检测到可用代理：%s（%s，%s）" % (p, name, info))
            return p
        log("  跳过不可用代理：%s（%s，%s）" % (p, name, info))
    log("未检测到可用代理，将直连 GitHub（若下载很慢，请确认代理软件已开启并用 --proxy 指定端口）")
    return None


def fetch_json(proxy, offline):
    """按 直连 -> 镜像 顺序获取最新 Release 的 JSON。"""
    if offline:
        p = os.path.join(CACHE, "latest.json")
        if os.path.isfile(p):
            return json.load(open(p, "r", encoding="utf-8"))
        raise SystemExit("离线模式：缺少 build_cache/latest.json")
    urls = [API] + ["%s%s" % (m, API) for m in MIRRORS]
    last_err = ""
    for u in urls:
        rc, out, err = curl(u, proxy=proxy, timeout=25)
        if rc == 0:
            try:
                data = json.loads(out.decode("utf-8"))
                if data.get("tag_name"):
                    os.makedirs(CACHE, exist_ok=True)
                    with open(os.path.join(CACHE, "latest.json"), "wb") as f:
                        f.write(out)
                    log("版本信息来自 %s" % u)
                    return data
            except Exception as e:
                last_err = str(e)
        else:
            last_err = err.decode("utf-8", "ignore").strip()[:120]
        log("获取版本信息失败，换下一个源：%s" % u.split("/https://")[0])
    raise SystemExit("无法获取 magpie Release 信息：%s" % last_err)


def pick_asset_url(release, name):
    for a in release.get("assets", []):
        if a.get("name") == name:
            return a.get("browser_download_url") or ""
    return ""


def sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        while True:
            chunk = f.read(1024 * 1024)
            if not chunk:
                break
            h.update(chunk)
    return h.hexdigest()


def download_with_fallback(urls, out, proxy):
    for i, u in enumerate(urls):
        part = out + ".part"
        if os.path.exists(part):
            os.remove(part)
        log("下载 %s（源 %d/%d）" % (u.split("/https://")[0], i + 1, len(urls)))
        t0 = time.time()
        rc, _, err = curl(u, out=part, proxy=proxy, timeout=1800, low_speed=True)
        if rc == 0 and os.path.isfile(part) and os.path.getsize(part) > 0:
            os.replace(part, out)
            dt = max(time.time() - t0, 0.1)
            log("  完成：%.1f MB，用时 %.0fs（%.0f KB/s）" % (
                os.path.getsize(out) / 1048576.0, dt, os.path.getsize(out) / 1024.0 / dt))
            return True
        log("  失败或过慢（<20KB/s 持续 30s 自动放弃）：%s" % err.decode("utf-8", "ignore").strip()[:120])
        if os.path.exists(part):
            os.remove(part)
    return False


def prepare_kernel(proxy, offline):
    """下载/校验最新内核，返回 (tag, asset_path)。"""
    release = fetch_json(proxy, offline)
    tag = release["tag_name"]
    tag_dir = os.path.join(CACHE, tag)
    os.makedirs(tag_dir, exist_ok=True)
    kernel = os.path.join(tag_dir, "magpie")
    sums_path = os.path.join(tag_dir, "sums.txt")
    asset_url = pick_asset_url(release, ASSET) or "%s/%s/%s" % (GH, tag, ASSET)
    sums_url = pick_asset_url(release, SUMS) or "%s/%s/%s" % (GH, tag, SUMS)

    # 1) 校验文件 SHA256SUMS
    expected = None
    if os.path.isfile(sums_path):
        for line in open(sums_path, "r", encoding="utf-8", errors="ignore"):
            m = re.match(r"^([0-9a-fA-F]{64})\s+(\S+)$", line.strip())
            if m and m.group(2).endswith(ASSET):
                expected = m.group(1).lower()
                break
    if offline and expected is None:
        raise SystemExit("离线模式：缺少 build_cache/%s/sums.txt" % tag)
    if expected is None:
        urls = [sums_url] + ["%s%s" % (m, sums_url) for m in MIRRORS]
        if not download_with_fallback(urls, sums_path, proxy):
            raise SystemExit("无法下载 SHA256SUMS")
        for line in open(sums_path, "r", encoding="utf-8", errors="ignore"):
            m = re.match(r"^([0-9a-fA-F]{64})\s+(\S+)$", line.strip())
            if m and m.group(2).endswith(ASSET):
                expected = m.group(1).lower()
                break
    if expected is None:
        raise SystemExit("SHA256SUMS 中未找到 %s 的校验值" % ASSET)

    # 2) 内核二进制（缓存命中且哈希一致则跳过下载）
    if os.path.isfile(kernel):
        actual = sha256_file(kernel)
        if actual == expected:
            log("使用缓存内核：%s（%s）" % (tag, os.path.getsize(kernel)))
            return tag, kernel
        os.remove(kernel)
    if offline:
        raise SystemExit("离线模式：build_cache/%s/magpie 不存在或校验失败" % tag)
    urls = [asset_url] + ["%s%s" % (m, asset_url) for m in MIRRORS]
    if not download_with_fallback(urls, kernel, proxy):
        raise SystemExit("无法下载内核 %s" % asset_url)
    actual = sha256_file(kernel)
    if actual != expected:
        os.remove(kernel)
        raise SystemExit("内核 SHA256 校验失败：期望 %s，实际 %s" % (expected, actual))
    log("SHA256 校验通过：%s" % actual)
    return tag, kernel


EXEC_FILES = {"customize.sh", "action.sh", "service.sh", "uninstall.sh", "bin/magpie-ctl", "bin/magpie-log", "bin/magpie"}


def build_zip(props, kernel_path=None, tag=None):
    os.makedirs(DIST, exist_ok=True)
    version = props.get("version", "v1.0.0")
    out = os.path.join(DIST, "Magpie-KSU-%s.zip" % version)

    # 清理上一次打包遗留的内置内核
    for f in ("bin/magpie", "kernel.version"):
        p = os.path.join(MODULE, f)
        if os.path.isfile(p):
            os.remove(p)

    files = [
        "module.prop", "customize.sh", "action.sh", "service.sh", "uninstall.sh",
        "bin/magpie-ctl", "bin/magpie-log", "webroot/index.html",
    ]
    if kernel_path:
        shutil.copyfile(kernel_path, os.path.join(MODULE, "bin/magpie"))
        with open(os.path.join(MODULE, "kernel.version"), "wb") as f:
            f.write((tag + "\n").encode("utf-8"))
        files += ["bin/magpie", "kernel.version"]

    if os.path.exists(out):
        os.remove(out)
    log("开始打包 %s（压缩中，内置内核约 105MB，请稍候）…" % os.path.basename(out))
    t0 = time.time()
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED, compresslevel=6) as zf:
        for rel in files:
            src = os.path.join(MODULE, rel)
            if not os.path.isfile(src):
                raise SystemExit("缺少文件：%s" % src)
            data = open(src, "rb").read()
            zi = zipfile.ZipInfo(rel, date_time=time.localtime()[:6])
            zi.compress_type = zipfile.ZIP_DEFLATED
            mode = 0o100755 if rel in EXEC_FILES else 0o100644
            zi.external_attr = mode << 16
            zf.writestr(zi, data)
    log("打包完成，用时 %.0fs" % (time.time() - t0))
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--no-bundle", action="store_true", help="不内置内核，仅打包脚本与 WebUI")
    ap.add_argument("--offline", action="store_true", help="使用 build_cache 中已下载的版本")
    ap.add_argument("--proxy", default=None,
                    help="下载代理，如 http://127.0.0.1:2080；不传则自动检测系统代理/常见端口；传 none 强制直连")
    args = ap.parse_args()
    proxy = resolve_proxy(args.proxy)
    log("下载代理：%s" % (proxy or "不使用（直连）"))
    props = read_module_prop()
    log("模块：%s %s（作者：%s）" % (props.get("name"), props.get("version"), props.get("author")))

    kernel_path = None
    tag = None
    if not args.no_bundle:
        tag, kernel_path = prepare_kernel(proxy, args.offline)
        log("内置内核版本：%s" % tag)

    out = build_zip(props, kernel_path, tag)
    log("产物：%s（%.1f MB）" % (out, os.path.getsize(out) / 1048576.0))
    with zipfile.ZipFile(out) as z:
        bad = z.testzip()
        if bad:
            raise SystemExit("zip 校验失败：%s" % bad)
        for i in z.infolist():
            log("  %-22s %10d bytes  mode=%s" % (i.filename, i.file_size, oct(i.external_attr >> 16)))
        log("zip CRC 校验通过")


if __name__ == "__main__":
    main()
