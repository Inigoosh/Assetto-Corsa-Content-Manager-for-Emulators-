UPDATED ASSETTO CORSA CONTENT MANAGER FILES

Files in this package:
- ac_content_manager.py: newer UI retained; Fix installer and safe archive importer merged.
- session_watcher.py: detached helper used by the manager's --session-watcher mode.
- requirements.txt: Python dependencies.
- .github/workflows/build-windows.yml: GitHub Actions build workflow.

IMPORTANT: Keep your existing repository assets too:
- scripts/build_fix_proxy.ps1
- fix_source/proxy.cpp
- fix_package/fonts/system/segoeui.ttf
- fix_package/fonts/system/verdana.ttf
- fix_package/fonts/system/verdanai.ttf

The workflow compiles fix_package/dbghelp.dll from the existing C++ source. Do not add a placeholder DLL.
RAR extraction needs an UnRAR or bsdtar backend available at runtime; ZIP and 7Z use their Python libraries.
The CSP download button opens https://acstuff.club/app/. In-app CSP installation and CSP settings writing are still not implemented.
The Proton version detector can only report a version when the runtime exposes Proton environment variables; otherwise it correctly reports Unable to detect.

The Windows executable is not included; GitHub Actions builds it. Keep your previous working build until the new artifact is tested.
