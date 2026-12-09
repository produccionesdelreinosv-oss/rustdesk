import os
import re
import glob
import shutil
from PIL import Image

APP_NAME = "PDR Soporte Remoto"
RENDEZVOUS_SERVER = os.environ.get("RENDEZVOUS_SERVER", "").strip()
RS_PUB_KEY = os.environ.get("RS_PUB_KEY", "").strip()

def inject_server_config():
    # Buscar en src/common.rs y libs/hbb_common/src/config.rs
    targets = ["src/common.rs", "libs/hbb_common/src/config.rs"]
    for path in targets:
        if not os.path.exists(path):
            continue
        with open(path, "r", encoding="utf-8") as f:
            content = f.read()

        changed = False
        if RENDEZVOUS_SERVER:
            new_content = re.sub(
                r'pub const RENDEZVOUS_SERVERS:\s*&\[&str\]\s*=\s*&\[.*?\];',
                f'pub const RENDEZVOUS_SERVERS: &[&str] = &["{RENDEZVOUS_SERVER}"];',
                content,
                flags=re.DOTALL,
            )
            if new_content != content:
                content = new_content
                changed = True
                print(f"OK: RENDEZVOUS_SERVER inyectado en {path} -> {RENDEZVOUS_SERVER}")

        if RS_PUB_KEY:
            new_content = re.sub(
                r'pub const RS_PUB_KEY:\s*&str\s*=\s*".*?";',
                f'pub const RS_PUB_KEY: &str = "{RS_PUB_KEY}";',
                content,
            )
            if new_content != content:
                content = new_content
                changed = True
                print(f"OK: RS_PUB_KEY inyectado en {path}")

        if changed:
            with open(path, "w", encoding="utf-8") as f:
                f.write(content)

def find_custom_logo():
    # Busca cualquier logo personalizado que hayas subido en res/ o .github/
    candidates = [
        ".github/logo.png",
        ".github/icon.png",
        "res/logo_pdr.png",
        "res/512x512.png",
        "res/1024x1024.png",
        "res/1024x1024-.png",
    ]
    for c in candidates:
        if os.path.exists(c):
            return c
    return None

def replace_icons():
    logo_path = find_custom_logo()
    if not logo_path:
        print("WARN: No se encontro imagen base para iconos")
        return

    print(f"Usando imagen base: {logo_path}")
    img = Image.open(logo_path).convert("RGBA")

    # 1. Generar .ico multi-resolucion real para Windows
    ico_targets = [
        "res/icon.ico",
        "res/tray-icon.ico",
        "res/app_icon.ico",
        "flutter/windows/runner/resources/app_icon.ico",
    ]
    for target in ico_targets:
        if os.path.exists(os.path.dirname(target)):
            img.save(target, format="ICO", sizes=[(16, 16), (32, 32), (48, 48), (64, 64), (128, 128), (256, 256)])
            print(f"OK: ICO generado -> {target}")

    # 2. PNGs en res/ y flutter/assets/
    png_targets = [
        ("res/icon.png", (512, 512)),
        ("res/128x128@2x.png", (256, 256)),
        ("res/128x128.png", (128, 128)),
        ("res/64x64.png", (64, 64)),
        ("res/32x32.png", (32, 32)),
        ("flutter/assets/icon.png", (512, 512)),
    ]
    for target, size in png_targets:
        if os.path.exists(os.path.dirname(target)):
            img.resize(size, Image.Resampling.LANCZOS).save(target, format="PNG")
            print(f"OK: PNG generado -> {target}")

    # 3. Android mipmaps
    android_sizes = {
        "mipmap-mdpi": (48, 48),
        "mipmap-hdpi": (72, 72),
        "mipmap-xhdpi": (96, 96),
        "mipmap-xxhdpi": (144, 144),
        "mipmap-xxxhdpi": (192, 192),
    }
    for folder, size in android_sizes.items():
        folder_path = os.path.join("flutter/android/app/src/main/res", folder)
        if os.path.exists(folder_path):
            for fname in os.listdir(folder_path):
                if fname.endswith(".png"):
                    img.resize(size, Image.Resampling.LANCZOS).save(os.path.join(folder_path, fname), format="PNG")
            print(f"OK: Android iconos -> {folder_path}")

def update_app_names():
    # 1. Windows ventana principal (main.cpp)
    main_cpp = "flutter/windows/runner/main.cpp"
    if os.path.exists(main_cpp):
        with open(main_cpp, "r", encoding="utf-8", errors="ignore") as f:
            txt = f.read()
        txt = txt.replace('L"RustDesk"', f'L"{APP_NAME}"')
        txt = txt.replace('"RustDesk"', f'"{APP_NAME}"')
        with open(main_cpp, "w", encoding="utf-8") as f:
            f.write(txt)
        print("OK: Windows main.cpp actualizado")

    # 2. Windows Runner.rc
    runner_rc = "flutter/windows/runner/Runner.rc"
    if os.path.exists(runner_rc):
        with open(runner_rc, "r", encoding="utf-8", errors="ignore") as f:
            txt = f.read()
        txt = txt.replace('"RustDesk"', f'"{APP_NAME}"')
        with open(runner_rc, "w", encoding="utf-8") as f:
            f.write(txt)
        print("OK: Windows Runner.rc actualizado")

    # 3. Flutter UI consts.dart y main.dart
    for dart_file in ["flutter/lib/consts.dart", "flutter/lib/main.dart"]:
        if os.path.exists(dart_file):
            with open(dart_file, "r", encoding="utf-8") as f:
                txt = f.read()
            txt = txt.replace("'RustDesk'", f"'{APP_NAME}'")
            txt = txt.replace('"RustDesk"', f'"{APP_NAME}"')
            with open(dart_file, "w", encoding="utf-8") as f:
                f.write(txt)
            print(f"OK: Flutter {dart_file} actualizado")

    # 4. AndroidManifest.xml
    manifest = "flutter/android/app/src/main/AndroidManifest.xml"
    if os.path.exists(manifest):
        with open(manifest, "r", encoding="utf-8") as f:
            txt = f.read()
        txt = re.sub(r'android:label="[^"]+"', f'android:label="{APP_NAME}"', txt, count=1)
        with open(manifest, "w", encoding="utf-8") as f:
            f.write(txt)
        print("OK: AndroidManifest.xml actualizado")

    # 5. Linux .desktop
    for desktop_file in ["res/rustdesk.desktop", "res/rustdesk-link.desktop"]:
        if os.path.exists(desktop_file):
            with open(desktop_file, "r", encoding="utf-8") as f:
                txt = f.read()
            txt = re.sub(r'^Name=.*$', f'Name={APP_NAME}', txt, flags=re.MULTILINE)
            with open(desktop_file, "w", encoding="utf-8") as f:
                f.write(txt)
            print(f"OK: {desktop_file} actualizado")

if __name__ == "__main__":
    print(f"Iniciando personalizacion: {APP_NAME}")
    print(f"RENDEZVOUS_SERVER presente: {bool(RENDEZVOUS_SERVER)}")
    print(f"RS_PUB_KEY presente: {bool(RS_PUB_KEY)}")
    inject_server_config()
    replace_icons()
    update_app_names()
    print("=== MARCA PDR SOPORTE REMOTO APLICADA CON EXITO ===")
