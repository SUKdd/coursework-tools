# -*- coding: utf-8 -*-
"""汇总通信原理实验 1-8 的 PPT 到单一目录，并把 8 个文件放进系统剪贴板。"""
import os
import shutil
import hashlib
import struct
import datetime

H = r"C:\Users\SKDD.I5-14600KF-SKDD"
WX = H + r"\OneDrive\Documents\xwechat_files\wxid_mep1eyaj0jz332_e79e\msg\file"
DST = r"E:\通信原理PPT_实验1-8"
WS = os.path.join(H, "Desktop", "workbuddy workspace", "通信原理PPT")

# 源文件名（微信收到的原名）、目标文件名（对齐老师发送清单，去掉微信重复后缀）、发送日
ITEMS = [
    ("2026-10", "实验1 数字基带信号产生与码型变换实验.ppt",
     "实验1 数字基带信号产生与码型变换实验.ppt", "10-14"),
    ("2026-10", "实验2 HDB3编译码及位同步提取实验.ppt",
     "实验2 HDB3编译码及位同步提取实验.ppt", "10-14"),
    ("2026-10", "实验3 脉冲幅度调制（PAM）及抽样定理实验.ppt",
     "实验3 脉冲幅度调制（PAM）及抽样定理实验.ppt", "10-21"),
    ("2026-10", "实验4 PCM编译码及TDM时分复用实验 (1)(1).ppt",
     "实验4 PCM编译码及TDM时分复用实验.ppt", "10-28"),
    ("2026-10", "实验5 2ASK、2FSK调制解调实验.ppt",
     "实验5 2ASK、2FSK调制解调实验.ppt", "10-21"),
    ("2026-10", "实验6  2DPSK调制解调实验(1).ppt",
     "实验6 2DPSK调制解调实验.ppt", "10-28"),
    ("2026-11", "实验7  M序列发生及眼图观测实验(1).ppt",
     "实验7 M序列发生及眼图观测实验.ppt", "11-04"),
    ("2026-11", "实验8  频带传输通信系统实验new(1).ppt",
     "实验8 频带传输通信系统实验new.ppt", "11-04"),
]


def md5(p):
    h = hashlib.md5()
    with open(p, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


os.makedirs(DST, exist_ok=True)
os.makedirs(WS, exist_ok=True)

copied = []
for sub, src_name, dst_name, sent in ITEMS:
    src = os.path.join(WX, sub, src_name)
    dst = os.path.join(DST, dst_name)
    if not os.path.isfile(src):
        print("源缺失:", src)
        continue
    if os.path.isfile(dst) and os.path.getsize(dst) == os.path.getsize(src) \
            and md5(dst) == md5(src):
        action = "已存在且一致"
    else:
        shutil.copy2(src, dst)
        action = "已复制"
    ok = os.path.getsize(dst) == os.path.getsize(src) and md5(dst) == md5(src)
    copied.append({
        "src": src, "dst": dst, "name": dst_name, "sent": sent,
        "size": os.path.getsize(dst), "md5": md5(dst), "ok": ok,
        "action": action,
    })
    print("%s  %-9s  %7.2f MB  MD5 %s  %s" % (
        "OK" if ok else "校验失败", action, os.path.getsize(dst) / 2 ** 20,
        md5(dst)[:12], dst_name))

# ---- 清单 ----
L = [
    "# 通信原理实验 PPT 汇总清单",
    "",
    "生成时间：%s" % datetime.datetime.now().strftime("%Y-%m-%d %H:%M"),
    "",
    "共 %d 份，来源为微信接收目录；目标目录 `%s`。" % (len(copied), DST),
    "目标文件名对齐老师发送清单，去掉了微信自动添加的 `(1)` 重复后缀，文件内容未改动。",
    "",
    "| 实验 | 文件名 | 大小 | 发送日 | MD5 | 校验 |",
    "|---|---|---:|---|---|---|",
]
for i, c in enumerate(copied, 1):
    L.append("| %d | `%s` | %.2f MB | %s | `%s` | %s |" % (
        i, c["name"], c["size"] / 2 ** 20, c["sent"], c["md5"][:12],
        "一致" if c["ok"] else "不一致"))
L += [
    "",
    "## 来源与目标路径",
    "",
]
for i, c in enumerate(copied, 1):
    L.append("%d. 源 `%s`" % (i, c["src"]))
    L.append("   目标 `%s`" % c["dst"])
L += [
    "",
    "## 说明",
    "",
    "- 8 份文件已同时放入系统剪贴板（CF_HDROP 文件列表格式），可直接粘贴到文件夹或聊天窗口。",
    "- 另有 WPS 缓存副本 2 份（实验1、实验7），内容与微信原件一致，未纳入。",
    "- 通信原理实验报告模板为 .docx，不属于 PPT，未纳入。",
    "",
]
LIST = os.path.join(DST, "_清单.md")
with open(LIST, "w", encoding="utf-8") as fh:
    fh.write("\n".join(L))
print("清单:", LIST)

# ---- 剪贴板 CF_HDROP ----
import time
import ctypes
from ctypes import wintypes

CF_HDROP = 15
GMEM_MOVEABLE = 0x0002
paths = [c["dst"] for c in copied if c["ok"]]
u32 = ctypes.windll.user32
k32 = ctypes.windll.kernel32
k32.GlobalAlloc.restype = wintypes.HGLOBAL
k32.GlobalAlloc.argtypes = [wintypes.UINT, ctypes.c_size_t]
k32.GlobalLock.restype = ctypes.c_void_p
k32.GlobalLock.argtypes = [wintypes.HGLOBAL]
k32.GlobalUnlock.argtypes = [wintypes.HGLOBAL]
u32.OpenClipboard.argtypes = [wintypes.HWND]
u32.OpenClipboard.restype = wintypes.BOOL
u32.EmptyClipboard.restype = wintypes.BOOL
u32.SetClipboardData.argtypes = [wintypes.UINT, wintypes.HANDLE]
u32.SetClipboardData.restype = wintypes.HANDLE
u32.CloseClipboard.restype = wintypes.BOOL


def open_clipboard(retries=12):
    for _ in range(retries):
        if u32.OpenClipboard(None):
            return True
        time.sleep(0.25)
    return False


def set_native():
    """自行构造 DROPFILES + GMEM_MOVEABLE 句柄，绕过 pywin32 的封装。"""
    files = "\0".join(paths) + "\0\0"
    buf = struct.pack("<IiiII", 20, 0, 0, 0, 1) + files.encode("utf-16-le")
    h = k32.GlobalAlloc(GMEM_MOVEABLE, len(buf))
    if not h:
        return False, "GlobalAlloc 失败"
    ptr = k32.GlobalLock(h)
    ctypes.memmove(ptr, buf, len(buf))
    k32.GlobalUnlock(h)
    if not open_clipboard():
        return False, "剪贴板被其他进程占用"
    try:
        u32.EmptyClipboard()
        ret = u32.SetClipboardData(CF_HDROP, h)
        if not ret:
            return False, "SetClipboardData 失败 %s" % ctypes.get_last_error()
        h = None  # 成功后所有权交给系统，不能 GlobalFree
        return True, None
    finally:
        u32.CloseClipboard()


result, err = set_native()
print("剪贴板写入:", "成功" if result else "失败", err or "")

# 读回验证
try:
    import win32clipboard
    got = None
    fmts = []
    for _ in range(12):
        try:
            win32clipboard.OpenClipboard()
            try:
                f = 0
                fmts = []
                while True:
                    f = win32clipboard.EnumClipboardFormats(f)
                    if not f:
                        break
                    fmts.append(f)
                if CF_HDROP in fmts:
                    got = win32clipboard.GetClipboardData(CF_HDROP)
            finally:
                win32clipboard.CloseClipboard()
            break
        except Exception:
            time.sleep(0.25)
    print("剪贴板格式:", fmts)
    print("CF_HDROP = 15 在剪贴板中:", CF_HDROP in fmts)
    print("读回文件数:", len(got) if got else 0)
    for p in (got or []):
        print("   ", p)
except Exception as e:
    print("读回验证失败:", type(e).__name__, e)
