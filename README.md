# The security issues for Chrome extensions
Some Chrome/Chromium-based extensions are fine at first, attracting users, before suddenly injecting malicious code to steal your sensitive browser info and uploading to malicious servers. See [link1](https://www.techradar.com/pro/security/this-google-chrome-extension-has-been-silently-stealing-every-ai-prompt-its-users-enter) and [link2](https://thehackernews.com/2025/12/shadypanda-turns-popular-browser.html).

# Goal
Chrome itself does not provide a way for users to block Internet access for extensions. The goal of this repo is to block Internet access for Chrome extensions, while retaining the ability to easily update the extensions to new versions.

# How does it work
The script `secure_chrome_extension_manager.py` modifies the `manifest.json` of extensions, blocking Internet access by adding the following content security policy configuration:
```
"extension_pages": (
        "default-src 'self';object-src 'self';connect-src 'self';style-src 'self' 'unsafe-inline'")
```
The content security policy for extensions requiring only LAN access is similar.

The script downloads and unpacks the extensions to local folders, modifies the manifest.json files by adding the above CSP.

# How to use 
Find out the extension IDs of Chrome extensions (chrome://extensions/), backup config files, and remove them from your browser. Turn on the developer mode in the extensions page of Chrome.

Clone the repo, and install requirements by
`pip install crx3 plyer`.

Modify the config file `extensions.yaml`. Put the extension ID of extensions to the `extensions` section, and optionally put the IDs of extensions that require only LAN access to the `extensions_requiring_lan_access` section.


`python secure_chrome_extension_manager.py`  

You can use cron (Linux) or Task Scheduler (Windows) to periodically run the above command, so that updates to the extensions are automatically handled.

Go to the extensions page of Chrome, load unpacked extensions.

**Attention**: after updating extensions, you need to go to the extensions page again and reload the extensions. You can also use extensions like [chrome-extensions-reloader](https://github.com/arikw/chrome-extensions-reloader) to simplify this task.

**Caution**: This code is not fully tested, but works on my computers and extensions. Use it with caution.
