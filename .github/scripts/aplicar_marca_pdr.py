import os
import re
import glob
from PIL import Image

APP_NAME = "PDR Soporte Remoto"
RENDEZVOUS_SERVER = os.environ.get("RENDEZVOUS_SERVER", "").strip()
RS_PUB_KEY = os.environ.get("RS_PUB_KEY", "").strip()

def inject_rust_config():
    targets = ["libs/hbb_common/src/config.rs", "src/common.rs", "src/flutter_ffi.rs"]
    for path in targets:
        if not os.path.exists(path):
            continue
        with open(path, "r", encoding="utf-8") as f:
            content = f.read()

        changed = False

        # 1. Cambiar APP_NAME maestro en Rust (soporta const, static o lazy_static)
        new_content = re.sub(
            r'((?:pub\s+)?(?:const|static(?:\s+ref)?)\s+APP_NAME\s*:\s*(?:&str|String)\s*=\s*(?:String::from\()?\s*)"RustDesk"',
            rf'\1"{APP_NAME}"',
            content,
        )
        if new_content != content:
            content = new_content
            changed = True
            print(f"OK: APP_NAME maestro actualizado en {path} -> {APP_NAME}")

        # 2. Inyectar servidor ID/Relay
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
                print(f"OK: RENDEZVOUS_SERVER inyectado en {path}")

        # 3. Inyectar llave publica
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

def replace_icons():
    logo_path = "res/512x512.png" if os.path.exists("res/512x512.png") else "res/1024x1024-.png"
    if not os.path.exists(logo_path):
        print("WARN: No se encontro imagen base para iconos")
        return

    img = Image.open(logo_path).convert("RGBA")

    for target in [
        "res/icon.ico",
        "res/tray-icon.ico",
        "res/app_icon.ico",
        "flutter/windows/runner/resources/app_icon.ico",
    ]:
        if os.path.exists(os.path.dirname(target)):
            img.save(target, format="ICO", sizes=[(16, 16), (32, 32), (48, 48), (64, 64), (128, 128), (256, 256)])

    for target, size in [
        ("res/icon.png", (512, 512)),
        ("res/128x128@2x.png", (256, 256)),
        ("res/128x128.png", (128, 128)),
        ("res/64x64.png", (64, 64)),
        ("res/32x32.png", (32, 32)),
        ("flutter/assets/icon.png", (512, 512)),
    ]:
        if os.path.exists(os.path.dirname(target)):
            img.resize(size, Image.Resampling.LANCZOS).save(target, format="PNG")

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
    print("OK: Todos los iconos generados")

def update_app_names():
    # 1. Windows ventana nativa, recursos y CMakeLists
    for win_file in [
        "flutter/windows/runner/main.cpp",
        "flutter/windows/runner/Runner.rc",
        "flutter/windows/CMakeLists.txt",
    ]:
        if os.path.exists(win_file):
            with open(win_file, "r", encoding="utf-8", errors="ignore") as f:
                txt = f.read()
            txt = txt.replace('L"RustDesk"', f'L"{APP_NAME}"').replace('"RustDesk"', f'"{APP_NAME}"')
            with open(win_file, "w", encoding="utf-8") as f:
                f.write(txt)
            print(f"OK: Nombre actualizado en {win_file}")

    # 2. Constantes y textos de interfaz en Dart / Flutter
    for dart_file in glob.glob("flutter/lib/**/*.dart", recursive=True):
        with open(dart_file, "r", encoding="utf-8", errors="ignore") as f:
            txt = f.read()
        new_txt = txt
        # Reemplaza constantes directas: const appName = 'RustDesk' o "RustDesk"
        new_txt = re.sub(
            r"((?:const|final|String)\s+\w*[aA]pp[nN]ame\w*\s*=\s*['\"])RustDesk(['\"])",
            rf"\1{APP_NAME}\2",
            new_txt,
        )
        # Reemplaza textos visibles en idiomas y widgets (sin tocar imports ni rutas)
        if "import " not in new_txt or "/langs/" in dart_file.replace("\\", "/"):
            new_txt = re.sub(r"(:\s*['\"][^'\"]*?)RustDesk([^'\"]*?['\"])", rf"\1{APP_NAME}\2", new_txt)
        else:
            lines = []
            for line in new_txt.splitlines(keepends=True):
                if not line.lstrip().startswith(("import ", "export ", "part ")):
                    line = re.sub(r"(['\"][^'\"]*?)RustDesk([^'\"]*?['\"])", rf"\1{APP_NAME}\2", line)
                lines.append(line)
            new_txt = "".join(lines)

        if new_txt != txt:
            with open(dart_file, "w", encoding="utf-8") as f:
                f.write(new_txt)
    print("OK: Textos y constantes de interfaz Flutter actualizados")

    # 3. AndroidManifest.xml
    manifest = "flutter/android/app/src/main/AndroidManifest.xml"
    if os.path.exists(manifest):
        with open(manifest, "r", encoding="utf-8") as f:
            txt = f.read()
        txt = re.sub(r'android:label="[^"]+"', f'android:label="{APP_NAME}"', txt, count=1)
        with open(manifest, "w", encoding="utf-8") as f:
            f.write(txt)

    # 4. macOS y Linux .desktop
    mac_cfg = "flutter/macos/Runner/Configs/AppInfo.xcconfig"
    if os.path.exists(mac_cfg):
        with open(mac_cfg, "r", encoding="utf-8") as f:
            txt = f.read()
        txt = re.sub(r'^PRODUCT_NAME\s*=.*$', f'PRODUCT_NAME = {APP_NAME}', txt, flags=re.MULTILINE)
        with open(mac_cfg, "w", encoding="utf-8") as f:
            f.write(txt)

    for desktop_file in ["res/rustdesk.desktop", "res/rustdesk-link.desktop"]:
        if os.path.exists(desktop_file):
            with open(desktop_file, "r", encoding="utf-8") as f:
                txt = f.read()
            txt = re.sub(r'^Name=.*$', f'Name={APP_NAME}', txt, flags=re.MULTILINE)
            with open(desktop_file, "w", encoding="utf-8") as f:
                f.write(txt)

if __name__ == "__main__":
    print(f"Iniciando personalizacion: {APP_NAME}")
    inject_rust_config()
    replace_icons()
    update_app_names()
    print("=== MARCA PDR SOPORTE REMOTO APLICADA CON EXITO ===")
