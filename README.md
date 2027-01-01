# Assetto Corsa Content Manager for Emulators

A lightweight, touch-friendly launcher for the original Assetto Corsa, made for running Windows games on Android through emulators that use Wine/Proton. Inspired by Content Manager, with no .NET needed.

> Unofficial fan project. Not affiliated with Kunos Simulazioni, 505 Games, or the makers of Content Manager or Custom Shaders Patch. The game is not included.

## Features

**Home**
- Car, livery, track and layout selection with previews
- Track skins (Content Manager style)
- Practice, Hot Lap, Race, Drift and Drag modes
- Session length, spawn point, AI strength and opponents
- Time, weather, grip, air and track temperature

**Content**
- Import mods and settings from ZIP, 7Z, RAR or INI
- Browse cars and tracks
- Change or restore a car's engine sound, and extract `data.acd`
- Manage Lua and Python apps

**Settings for the game**
- Controls, assists, graphics and audio

**Custom Shaders Patch**
- Install a chosen version, with notes on which is recommended or buggy
- Delete CSP
- Edit and import CSP settings

**Fix**
- Proton fix (with undo) for newer Proton when CSP fails to patch
- Font fix for the missing `segoeui.ttf` message
- Controls repair and a game file check

**App**
- UI size, theme colour, wallpaper and blur
- Log capture for bug reports

## Install

1. Download the Windows build from **Releases** and extract the whole folder.
2. Run `Assetto Corsa Content Manager.exe` inside your emulator.
3. Open **Settings → Game folder** and pick the folder that contains `acs.exe`.
4. If CSP shows an error, open **Fix**.

Keep the `.exe` with the files that came with it.

## Track skins

Put each skin in:

```
content/tracks/<track>/skins/cm_skins/<skin name>/
```

Then tap **Track skins** on Home and tick the ones you want. Turning a skin off restores the original files. CSP is expected to be needed for skins to show.

## Notes

- CSP downloads need an internet connection.
- RAR import needs an UnRAR or bsdtar tool available.
- Use the Proton fix only under Wine/Proton, not on a normal Windows PC. Undo it before changing Proton version.

## Build from source

**GitHub Actions:** open **Actions → Build Assetto Corsa Content Manager → Run workflow**, then download the artifact.

**Windows:**

```powershell
py -m pip install -r requirements.txt
py ac_content_manager.py
```

The Proton proxy DLL is compiled by the workflow (`scripts/build_fix_proxy.ps1`).

## License

Apache License 2.0. See [LICENSE](LICENSE).
