# Torrent Desk

A standalone Windows BitTorrent client with a fern backdrop and translucent glass controls. The installer includes the libtorrent engine and its runtime.

## Use

1. Download `TorrentDesk-Setup-x64.exe` from GitHub Releases and run it.
2. Choose a download folder on first launch. Use **Choose Windows defaults** to assign `.torrent` files or magnet links to Torrent Desk.
3. Double-click a `.torrent` file, drag it into the window, or paste a magnet link. Transfers start immediately with Force Start and unlimited speeds by default.

**Settings** lets you change the folder for new torrents, set speed limits, toggle Force Start, or reopen Windows default apps. Force Start bypasses the engine's active queue.

The table shows progress, transfer rates, and connected seeds and peers. Closing the window sends Torrent Desk to the system tray and transfers continue. Windows shows a notification for completed downloads when notifications are enabled. Open the tray icon to return to the window or choose **Quit** to stop transfers and save progress.

## Build on Windows x64

Install Python 3.10 x64 and NSIS 3, then run these PowerShell commands from this directory.

```powershell
py -3.10 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-build.txt
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
.\.venv\Scripts\python.exe app.py
```

Run `powershell -ExecutionPolicy Bypass -File build.ps1` to produce the installer in `release\`. If NSIS is outside PATH, pass its absolute path with `-MakeNsis`. The current Windows build is unsigned.

The code in this repository is MIT-licensed. The bundled components have their own licenses in [third_party](third_party/NOTICE.md). The [asset notes](assets/README.md) describe the wallpaper and icon.
