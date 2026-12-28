# Assetto Corsa Content Manager

A Windows desktop launcher prototype built with Python and PySide6.

## Current build
- Home dashboard with session, car, track and launch areas.
- Sidebar navigation: Home, Contents, Controls, Assists, Graphics, Audio, Apps, CSP.
- CSP Settings sidebar item appears after CSP files are detected.
- Controls tabs: Input Method, Key Bindings, Steering Sensitivity.
- Graphics tabs: Display, Details, Effects, Mirrors, Rendering.
- Display supports auto-detect/custom resolution UI.
- Python/Lua app listing and basic installed car/track folder scanning.

## Important implementation status
This is an early UI foundation. Several controls are visual prototypes and do not yet write Assetto Corsa configuration files.
CSP download/install/uninstall, exact CSP version detection, CSP settings persistence, graphics/audio/assists application, and safe archive extraction are NOT implemented yet. The app does not modify game files for those actions.
The current Import Mods flow copies selected files only; it does not extract ZIP/7z/RAR archives.

## Build on GitHub (phone-friendly)
1. Create a new GitHub repository.
2. Upload the contents of this folder to the repository root.
3. Open the **Actions** tab and allow workflows if GitHub asks.
4. Run **Build Windows EXE** using **Run workflow**.
5. Download the `Assetto-Corsa-Content-Manager-Windows` artifact from the completed workflow.

The workflow builds on a Windows GitHub-hosted runner. You do not need a local Windows PC to produce the EXE.

## Local development (Windows)
```powershell
py -m pip install -r requirements.txt
py ac_content_manager.py
```
