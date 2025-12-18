import os
import json
import shutil
import requests
from zipfile import ZipFile
from crx3.crxfile import convert_to_zip as convert_crx_to_zip
from plyer import notification
import time
import yaml
from pathlib import Path 

with open("extensions.yaml", "r") as f:
    config = yaml.safe_load(f)

_EXTENSIONS = config["extensions"]
if config["extensions_requiring_lan_access"]:
    _EXTENSIONS.extend(config["extensions_requiring_lan_access"])

def get_extension_local_folder(extension:str):
    path = Path(extension)
    path.mkdir(parents=True, exist_ok=True)
    return str(path)

# create local folders 
EXTENSIONS = {}
for ext in _EXTENSIONS:
    EXTENSIONS[ext]=get_extension_local_folder(ext)

EXTENSION_LIST_REQUIRING_LAN_ACCESS= config["extensions_requiring_lan_access"]
FOLDER_LIST_REQUIRING_LAN = [get_extension_local_folder(ext) for ext in EXTENSION_LIST_REQUIRING_LAN_ACCESS]

CUSTOM_CSP_WITHOUT_LAN = {
    "extension_pages": (
        "default-src 'self';object-src 'self';connect-src 'self';style-src 'self' 'unsafe-inline'"
    )
}
CUSTOM_CSP_WITH_LAN = {
    "extension_pages": (
        "default-src 'self';object-src 'self';connect-src 'self' http://10.0.0.0:* http://192.168.0.0:* http://172.16.0.0:*"
    )
}
CRX_UPDATE_URL = (
    "https://clients2.google.com/service/update2/crx?"
    "response=redirect&acceptformat=crx3&x=id%3D{ext_id}%26uc"
)

# ---------------------------------------------------------
# READ LOCAL VERSION
# ---------------------------------------------------------
def read_local_version(ext_folder):
    manifest_path = os.path.join(ext_folder, "manifest.json")
    if not os.path.exists(manifest_path):
        return None
    with open(manifest_path, "r", encoding="utf-8") as f:
        return json.load(f).get("version")



# ---------------------------------------------------------
# DOWNLOAD CRX
# ---------------------------------------------------------
def download_crx(ext_id):
    base_url = "https://clients2.google.com/service/update2/crx"

    # The "response" query parameter is the key structure used by the Web Store
    # to format the request for a specific extension ID.
    payload = {
        "response": "redirect",
        "prodversion": "142.0.7444.59",  # Use a common Chrome version string
        "acceptformat": "crx3",
        "x": f"id={ext_id}&uc"  # The crucial part: id=<EXT_ID>&uc
    }

    try:
        r = requests.get(base_url, params=payload, allow_redirects=True, proxies=proxies)
        r.raise_for_status()  # Raise an exception for bad status codes (4xx or 5xx)

        with open('tmp.crx', 'wb') as f:
            f.write(r.content)
            return 'tmp.crx'
    except Exception as e:
        raise f"download failed: {e}"


# ---------------------------------------------------------
# EXTRACT ZIP OVER FOLDER
# ---------------------------------------------------------
def overwrite_folder_from_zip(zip_file, target_folder):
    """
    Extracts a zip file into target_folder.
    If zip contains a single parent folder, move the contents inside that folder
    to the top level of target_folder.
    """

    # Remove target folder and recreate
    if os.path.exists(target_folder):
        shutil.rmtree(target_folder)
    os.makedirs(target_folder, exist_ok=True)

    # Extract first into a temporary directory
    temp_dir = './temp'
    os.mkdir(temp_dir)

    zip_file.extractall(temp_dir)

    # Check if ZIP extracted into a single top-level folder
    top_entries = os.listdir(temp_dir)

    # Detect case B (one folder at top level)
    if len(top_entries) == 1:
        only_entry_path = os.path.join(temp_dir, top_entries[0])

        if os.path.isdir(only_entry_path):
            # Move contents of this folder into target_folder
            for item in os.listdir(only_entry_path):
                src = os.path.join(only_entry_path, item)
                dst = os.path.join(target_folder, item)

                if os.path.isdir(src):
                    shutil.copytree(src, dst)
                else:
                    shutil.copy2(src, dst)

            shutil.rmtree(temp_dir)
            return

    # Case A: Files directly in ZIP — move all to target_folder
    for item in top_entries:
        src = os.path.join(temp_dir, item)
        dst = os.path.join(target_folder, item)

        if os.path.isdir(src):
            shutil.copytree(src, dst)
        else:
            shutil.copy2(src, dst)

    shutil.rmtree(temp_dir)


# ---------------------------------------------------------
# APPLY CUSTOM CSP
# ---------------------------------------------------------
def apply_custom_csp(folder):
    manifest_path = os.path.join(folder, "manifest.json")
    with open(manifest_path, "r", encoding="utf-8") as f:
        manifest = json.load(f)
    if folder in FOLDER_LIST_REQUIRING_LAN:
        manifest["content_security_policy"] = CUSTOM_CSP_WITH_LAN
    else:
        manifest["content_security_policy"] = CUSTOM_CSP_WITHOUT_LAN

    with open(manifest_path, "w", encoding="utf-8") as f:
        json.dump(manifest, f, indent=2, ensure_ascii=False)


def update_extensions():
    for ext_id, folder in EXTENSIONS.items():
        print(f"\n=== Checking {ext_id} ===")
        local_ver = read_local_version(folder)
        print("Local version:", local_ver)

        crx_file = download_crx(ext_id)
        convert_crx_to_zip('./tmp.crx', './tmp.zip')

        z = ZipFile('tmp.zip')
        overwrite_folder_from_zip(z, folder)
        apply_custom_csp(folder)
        store_ver = read_local_version(folder)
        print("Store version:", store_ver)
        print(f"Updated {ext_id} to {store_ver}.")


def show_plyer_notification(title, message, timeout=20):
    """Shows a cross-platform system notification."""

    notification.notify(
        title=title,
        message=message,
        app_name='Python Notifier',  # Application name (shows in Windows Action Center)
        app_icon=None,  # Path to an icon file
        timeout=7  # Duration in seconds
    )

    # Optional: Keep the main thread alive briefly
    time.sleep(1)


if __name__ == "__main__":
    try:
        # update_extensions()
        print("Success. Remember to reload extensions.")
        show_plyer_notification(
            title="Custom Chrome Extension Update",
            message="Success. Remember to reload extensions.",
            timeout=7
        )
    except Exception as e:
        print(f"Extensions update failed: {e}")
        show_plyer_notification(
            title="Custom Chrome Extension Update",
            message=f"Extensions update failed: {e}",
            timeout=7
        )
