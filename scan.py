from datetime import datetime
import os
import sys

from vdf import parse_vdf


DEFAULT_STEAM_PATHS = [
    r"C:\Program Files (x86)\Steam",
    r"C:\Program Files\Steam",
    os.path.expandvars(r"%LOCALAPPDATA%\Steam"),
]


def dir_size(path):
    total = 0
    if not os.path.isdir(path):
        return 0
    for root, _, files in os.walk(path):
        for fn in files:
            try:
                total += os.path.getsize(os.path.join(root, fn))
            except OSError:
                pass
    return total


def find_libraries(steam_root):
    vdf_path = os.path.join(steam_root, "steamapps", "libraryfolders.vdf")
    libs = []
    if os.path.isfile(vdf_path):
        with open(vdf_path, encoding="utf-8", errors="replace") as f:
            parsed = parse_vdf(f.read())
        root_map = parsed.get("libraryfolders") or parsed.get("LibraryFolders") or {}
        for k, val in root_map.items():
            if isinstance(val, dict) and val.get("path"):
                libs.append(os.path.normpath(val["path"]))
            elif k.isdigit() and isinstance(val, str):
                libs.append(os.path.normpath(val))
    main_apps = os.path.join(steam_root, "steamapps")
    if os.path.isdir(main_apps) and os.path.normpath(steam_root) not in libs:
        libs.insert(0, os.path.normpath(steam_root))
    return [p for p in libs if os.path.isdir(os.path.join(p, "steamapps"))]


def scan_library(lib_path):
    apps_dir = os.path.join(lib_path, "steamapps")
    games = []
    installed_ids = set()

    for fn in sorted(os.listdir(apps_dir)):
        if not (fn.startswith("appmanifest_") and fn.endswith(".acf")):
            continue
        with open(os.path.join(apps_dir, fn), encoding="utf-8", errors="replace") as f:
            data = parse_vdf(f.read())
        state = data.get("AppState") or {}
        appid = str(state.get("appid") or "")
        if appid:
            installed_ids.add(appid)
        last_ts = int(state.get("LastUpdated") or 0)
        last_str = datetime.fromtimestamp(last_ts).strftime("%Y-%m-%d") if last_ts else "-"
        games.append({
            "appid": appid,
            "name": state.get("name", fn),
            "size_gb": round(int(state.get("SizeOnDisk") or 0) / (1024**3), 2),
            "build": state.get("buildid", ""),
            "updated": last_str,
            "installdir": state.get("installdir", ""),
        })

    shade_dir = os.path.join(apps_dir, "shadercache")
    orphan_cache = []
    if os.path.isdir(shade_dir):
        for sub in os.listdir(shade_dir):
            if sub.isdigit() and sub not in installed_ids:
                sz = dir_size(os.path.join(shade_dir, sub))
                if sz > 0:
                    orphan_cache.append((sub, round(sz / (1024**2), 1)))

    return games, orphan_cache


def main():
    root = sys.argv[1] if len(sys.argv) > 1 else next((p for p in DEFAULT_STEAM_PATHS if os.path.isdir(p)), "")
    if not root or not os.path.isdir(root):
        print("не нашел папку стима, передай путь аргументом: python scan.py D:\\Steam")
        return 1

    libs = find_libraries(root)
    if not libs:
        print("библиотек не найдено в", root)
        return 1

    total_gb = 0.0
    for lib in libs:
        print(f"\n[{lib}]")
        games, orphans = scan_library(lib)
        games.sort(key=lambda g: g["size_gb"], reverse=True)
        for g in games:
            total_gb += g["size_gb"]
            print(f"  {g['appid']:>8} | {g['size_gb']:>6.2f} GB | {g['updated']} | {g['name']}")
        if orphans:
            print("  лишний shadercache от удаленных игр:")
            for aid, mb in orphans:
                print(f"    appid {aid}: {mb} MB")

    print(f"\nвсего занято играми: {total_gb:.2f} GB")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
