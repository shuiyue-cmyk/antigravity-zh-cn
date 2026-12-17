"""Offline Simplified Chinese switcher for a verified Antigravity Desktop build."""
import hashlib
import io
import json
import os
from pathlib import Path
import struct
import subprocess
import sys
import tempfile
from zipfile import BadZipFile, ZipFile, ZipInfo

VERSION = "2.41.2"
ORIGINAL = "e15441600d9bcd1e4237c83eed0981a77425f7ff1a51335685e08fb82e8bfe63"
PATCHED = "3e3f7b843cac777c477011a0e1955321fdda9d455b269d7e9722e7c66d7f40b1"
SERVER = "6abd0be88f7091548d910f92d66f6d258531872d4f0e8c903748818f00ef8af3"
DESKTOP = "99ae8e4ea803b43f720fd3391f0a66e7caa783d20284a4b6439be6009f298482"
BUNDLE = "655fbd8d15d82e54cceec2031809bd73b01d06891bd3e75d46508730a423ebe0"
# Accept the original compressed build when switching back from the prototype.
LEGACY = "2cdc14ed117c9e721f5604ee7ca40a4ba5be1e8cc00ce7f3d4aab442a791f544"
UI_NAME = f"ui-{VERSION}-zh-CN.zip"


class Refused(Exception):
    """The requested change is unsafe or unsupported."""


def require(ok, message):
    if not ok:
        raise Refused(message)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def digest(path):
    h = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def once(data, old, new):
    require(data.count(old) == 1, "界面结构与已验证版本不一致。")
    return data.replace(old, new)


def build_bundle(server):
    """Use the embedded ZIP range for this exact SHA-256 only. Never extract files."""
    with server.open("rb") as stream:
        stream.seek(207072609)
        source = stream.read(217198638 - 207072609)
    output = io.BytesIO()
    with ZipFile(io.BytesIO(source)) as src, ZipFile(output, "w") as dst:
        catalog = src.read("i18n/zh-CN.json")
        require(json.loads(catalog).keys() == json.loads(src.read("i18n/en.json")).keys(),
                "简体中文词条不完整。")
        # The external bundle handler can serve HTML for locale URLs. Supply
        # the packaged catalog directly to the existing localization loader.
        main = once(
            src.read("main.js"),
            b'enabled:MQe(T,()=>Y.then(vb=>vb.storageService)),appConfigLocale:window.__APP_CONFIG__?.locale||void 0',
            b'enabled:true,appConfigLocale:"zh-CN",fetchFn:async()=>({ok:true,json:async()=>('
            + catalog + b')})',
        )
        html = once(src.read("index.html"), b"main.js?v=2247c7df",
                    b"main.js?v=" + sha(main)[:8].encode())
        changes = {"index.html": html, "main.js": main}
        for name in src.namelist():
            # Fixed metadata and stored entries avoid clock and zlib differences.
            info = ZipInfo(name)
            info.create_system = 0
            info.external_attr = 0o600 << 16
            dst.writestr(info, changes[name] if name in changes else src.read(name))
    result = output.getvalue()
    require(sha(result) == BUNDLE, "生成的中文资源校验失败。")
    return result


def build_asar(data):
    """Keep ASAR entry sizes and offsets unchanged. Update the single block hash."""
    require(sha(data) == ORIGINAL, "原版资源校验失败。")
    base = 8 + struct.unpack_from("<I", data, 4)[0]
    length = struct.unpack_from("<I", data, 12)[0]
    header = json.loads(data[16:16 + length])
    entry = header["files"]["dist"]["files"]["languageServer.js"]
    start = base + int(entry["offset"])
    end = start + entry["size"]
    old = data[start:end]
    # Reclaim two comments to add arguments for the local desktop only.
    a = old.index(b"        // We need to pass the override flags")
    b = old.index(b"        const args = [", a)
    c = old.index(b"        // Point the LS", b)
    d = old.index(b"        const hasHostBridgeToken", c)
    args = b"""        if (!wsl && electron_1.app.getVersion() === '2.41.2') {
            const ui = path_1.default.join(process.resourcesPath, 'ui-2.41.2-zh-CN.zip');
            if (fs.existsSync(ui)) args.push('--web_bundle_path', ui, '--locale', 'zh-CN');
        }
"""
    new = (old[:a] + old[b:c] + args + old[d:]).ljust(len(old))
    require(len(new) == len(old) and data[:base].count(sha(old).encode()) == 2,
            "安装包结构不匹配。")
    head = data[:base].replace(sha(old).encode(), sha(new).encode())
    result = head + data[base:start] + new + data[end:]
    require(sha(result) == PATCHED, "生成的应用资源校验失败。")
    return result


def ensure_closed():
    listing = subprocess.check_output(
        [str(Path(os.environ["SystemRoot"]) / "System32/tasklist.exe"),
         "/FI", "IMAGENAME eq Antigravity.exe", "/NH"], timeout=15)
    require(b"antigravity.exe" not in listing.lower(), "请完全退出 Antigravity 后重试。")


def write_checked(path, data, previous=None):
    """Create without clobbering, or replace a known version in one operation."""
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as out:
        temp = Path(out.name)
    try:
        temp.write_bytes(data)
        require(digest(temp) == sha(data), "写入校验失败。")
        if previous is None:
            # On Windows rename fails if the target appeared during the write.
            temp.rename(path)
        else:
            require(digest(path) == previous, "文件已变化，停止替换。")
            os.replace(temp, path)
    finally:
        temp.unlink(missing_ok=True)


class Installation:
    def __init__(self, local):
        self.root = local / "Programs/antigravity"
        res = self.root / "resources"
        self.app = res / "app.asar"
        self.server = res / "bin/language_server.exe"
        self.ui = res / UI_NAME
        self.backup = local / "Antigravity-zh-CN-backup" / VERSION / "app.asar.original"

    def inspect(self):
        require(self.app.is_file(), "未找到默认安装目录中的 Antigravity 桌面版。")
        current = digest(self.app)
        require(current in (ORIGINAL, PATCHED)
                and digest(self.root / "Antigravity.exe") == DESKTOP
                and digest(self.server) == SERVER,
                "仅支持已验证的 Windows 2.41.2 构建。文件不同或已更新。")
        return current

    def switch(self, enable):
        ensure_closed()
        current = self.inspect()
        if not enable:
            if current == ORIGINAL:
                return "当前已是原版。"
            require(self.backup.is_file(), "缺少原版备份，请使用官方安装程序修复。")
            original = self.backup.read_bytes()
            require(sha(original) == ORIGINAL, "备份校验失败，已停止还原。")
            ensure_closed()
            write_checked(self.app, original, PATCHED)
            return "已恢复原版。中文资源包和备份保留在本机。"

        if self.backup.exists():
            require(digest(self.backup) == ORIGINAL, "原版备份不匹配，拒绝覆盖。")
        else:
            require(current == ORIGINAL, "原版备份丢失，请先修复安装。")
        if self.ui.exists():
            require(digest(self.ui) in (BUNDLE, LEGACY), "发现同名未知资源包，拒绝覆盖。")
            bundle = None
        else:
            bundle = build_bundle(self.server)
        original = (self.app if current == ORIGINAL else self.backup).read_bytes()
        patched = build_asar(original)
        ensure_closed()
        require(self.inspect() == current, "应用文件已变化。")
        if not self.backup.exists():
            write_checked(self.backup, original)
        if bundle is not None:
            write_checked(self.ui, bundle)
        require(digest(self.backup) == ORIGINAL and digest(self.ui) in (BUNDLE, LEGACY),
                "备份或中文资源发生变化。")
        if current == ORIGINAL:
            ensure_closed()
            write_checked(self.app, patched, ORIGINAL)
        return "已启用简体中文。请从原快捷方式打开 Antigravity。"


def main():
    require(os.name == "nt" and sys.version_info >= (3, 10), "需要 Windows 和 Python 3.10 或更高版本。")
    app = Installation(Path(os.environ["LOCALAPPDATA"]))
    print(f"Antigravity {VERSION} · 简体中文切换工具（非官方）")
    print("当前为原版" if app.inspect() == ORIGINAL else "当前已修改界面加载设置")
    print("请先退出应用。启用时将备份并修改 app.asar，在本机生成中文资源包。")
    print("备份位置", app.backup)
    choice = input("\n  1  启用简体中文\n  2  恢复原版\n  0  退出\n\n请选择数字并按回车  ").strip()
    if choice in ("1", "2"):
        print(app.switch(choice == "1"))


if __name__ == "__main__":
    try:
        main()
    except (Refused, OSError, BadZipFile, subprocess.SubprocessError, ValueError) as error:
        print("操作停止。", error)
        sys.exit(1)
    except (EOFError, KeyboardInterrupt):
        sys.exit(1)
