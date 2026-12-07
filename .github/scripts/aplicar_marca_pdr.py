import os
import re
import shutil
from PIL import Image

APP_NAME = "PDR Soporte Remoto"
APP_SLUG = "PDR-Soporte-Remoto"

RENDEZVOUS_SERVER = os.environ.get("RENDEZVOUS_SERVER", "").strip()
RS_PUB_KEY = os.environ.get("RS_PUB_KEY", "").strip()

def inject_server_config():
    common_rs = "src/common.rs"
    if not os.path.exists(common_rs):
        print("WARN: src/common.rs no encontrado")
        return

    with open(common_rs, "r", encoding="utf-8") as f:
        content = f.read()

    if RENDEZVOUS_SERVER:
        content = re.sub(
            r'pub const RENDEZVOUS_SERVERS:\s*&\[&str\]\s*=\s*&\[.*?\];',
            f'pub const RENDEZVOUS_SERVERS: &[&str] = &["{RENDEZVOUS_SERVER}"];',
            content,
            flags=re.DOTALL,
        )
        print(f"OK: RENDEZVOUS_SERVER inyectado -> {RENDEZVOUS_SERVER}")

    if RS_PUB_KEY:
        content = re.sub(
            r'pub const RS_PUB_KEY:\s*&str\s*=\s*".*?";',
            f'pub const RS_PUB_KEY: &str = "{RS_PUB_KEY}";',
            content,
        )
        print("OK: RS_PUB_KEY inyectado")

    with open(common_rs, "w", encoding="utf-8") as f:
        f.write(content)

def replace_icons():
    src_png = "res/1024x1024-.png" if os.path.exists("res/1024x1024-.png") else "res/512x512.png"
    src_ico = "res/app_icon.ico" if os.path.exists("res/app_icon.ico") else "res/icon.ico"

    if os.path.exists(src_ico):
        for target_ico in [
            "res/icon.ico",
            "res/tray-icon.ico",
            "flutter/windows/runner/resources/app_icon.ico",
        ]:
            if os.path.exists(os.path.dirname(target_ico)):
                shutil.copyfile(src_ico, target_ico)
                print(f"OK: ICO copiado a {target_ico}")

    if not os.path.exists(src_png):
        print("WARN: No se encontro PNG base en res/")
        return

    base_img = Image.open(src_png).convert("RGBA")

    # 1. Linux icons en res/
    linux_icons = {
        "res/icon.png": (512, 512),
        "res/128x128@2x.png": (256, 256),
        "res/128x128.png": (128, 128),
        "res/64x64.png": (64, 64),
        "res/32x32.png": (32, 32),
    }
    for path, size in linux_icons.items():
        base_img.resize(size, Image.Resampling.LANCZOS).save(path, "PNG")
        print(f"OK: Icono Linux generado -> {path}")

    # 2. Android mipmap icons
    android_res = "flutter/android/app/src/main/res"
    android_sizes = {
        "mipmap-mdpi": 48,
        "mipmap-hdpi": 72,
        "mipmap-xhdpi": 96,
        "mipmap-xxhdpi": 144,
        "mipmap-xxxhdpi": 192,
    }
    for folder, px in android_sizes.items():
        folder_path = os.path.join(android_res, folder)
        if os.path.exists(folder_path):
            for fname in os.listdir(folder_path):
                if fname.endswith(".png"):
                    out_file = os.path.join(folder_path, fname)
                    base_img.resize((px, px), Image.Resampling.LANCZOS).save(out_file, "PNG")
            print(f"OK: Iconos Android actualizados en {folder_path}")

    # 3. macOS AppIcon.appiconset
    macos_iconset = "flutter/macos/Runner/Assets.xcassets/AppIcon.appiconset"
    if os.path.exists(macos_iconset):
        for fname in os.listdir(macos_iconset):
            if fname.endswith(".png"):
                fpath = os.path.join(macos_iconset, fname)
                try:
                    with Image.open(fpath) as orig:
                        w, h = orig.size
                    base_img.resize((w, h), Image.Resampling.LANCZOS).save(fpath, "PNG")
                except Exception:
                    pass
        print("OK: Iconos macOS actualizados en AppIcon.appiconset")

def update_app_names():
    # AndroidManifest.xml
    manifest = "flutter/android/app/src/main/AndroidManifest.xml"
    if os.path.exists(manifest):
        with open(manifest, "r", encoding="utf-8") as f:
            txt = f.read()
        txt = re.sub(r'android:label="[^"]+"', f'android:label="{APP_NAME}"', txt, count=1)
        with open(manifest, "w", encoding="utf-8") as f:
            f.write(txt)
        print("OK: Nombre Android actualizado")

    # Linux .desktop
    desktop_file = "res/rustdesk.desktop"
    if os.path.exists(desktop_file):
        with open(desktop_file, "r", encoding="utf-8") as f:
            txt = f.read()
        txt = re.sub(r'^Name=.*$', f'Name={APP_NAME}', txt, flags=re.MULTILINE)
        with open(desktop_file, "w", encoding="utf-8") as f:
            f.write(txt)
        print("OK: Nombre Linux .desktop actualizado")

    # Windows Runner.rc
    runner_rc = "flutter/windows/runner/Runner.rc"
    if os.path.exists(runner_rc):
        with open(runner_rc, "r", encoding="utf-8", errors="ignore") as f:
            txt = f.read()
        txt = txt.replace('"RustDesk"', f'"{APP_NAME}"')
        with open(runner_rc, "w", encoding="utf-8") as f:
            f.write(txt)
        print("OK: Nombre Windows Runner.rc actualizado")

if __name__ == "__main__":
    inject_server_config()
    replace_icons()
    update_app_names()
    print("=== MARCA PDR SOPORTE REMOTO APLICADA CON EXITO ===")
