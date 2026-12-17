# MP3Vault

Windows desktop app that downloads YouTube audio (single videos, playlists or a queue of links) as tagged MP3, M4A, FLAC or WAV files with cover art.

<p align="center">
  <img src="https://github.com/user-attachments/assets/dc28ca26-e9b6-4765-a64e-af1ec6b53b2d" alt="MP3Vault main window"/>
</p>

Personal project, built for my own use and as a portfolio piece. Python, customtkinter and [yt-dlp](https://github.com/yt-dlp/yt-dlp).

## Features

- Single videos, whole playlists (pick which tracks) or a queue of pasted links
- MP3 / M4A / FLAC / WAV, with selectable bitrate for lossy formats
- Tags (title, artist, album, track number) and embedded cover art (except WAV); title and artist editable before downloading
- Clean file names: `Artist - Title.mp3`, without "(Official Audio)", " - Topic" and similar noise
- Skips tracks already in the destination folder; asks before overwriting a single video
- Cancel at any time, leftovers (`.part`, thumbnails) are removed
- Remembers the folder, format and quality between sessions
- Rotating log file (Logs button) and a notice when a newer yt-dlp is out

## Requirements

- **Windows** (the only supported platform)
- **[FFmpeg](https://ffmpeg.org/)**, with its folder on the `PATH` (e.g. `C:\ffmpeg`)
- **[Deno](https://deno.com/)**, with its folder on the `PATH` (`winget install DenoLand.Deno`). YouTube requires solving JavaScript challenges; yt-dlp runs them in Deno.

## Building the .exe

Requires Python 3.11 (the `py` launcher).

```powershell
.\build.ps1
```

It creates `.venv` if needed, installs the hash-locked dependencies, runs the test suite and stops if anything fails, then builds `dist\MP3Vault.exe` with PyInstaller (`MP3Vault.spec`).

### When downloads stop working

YouTube changes regularly and yt-dlp catches up within days. When MP3Vault says yt-dlp is probably out of date (or the yt-dlp notice appears in the app):

```powershell
.\build.ps1 -UpdateYtDlp
```

This bumps yt-dlp and its JS challenge solver (`yt-dlp-ejs`) in the locks, reinstalls, runs the tests and rebuilds the .exe. It is the only update path: the app never installs anything itself, so the .exe always matches the committed locks. Commit `requirements.txt` and `requirements-dev.txt` afterwards.

## Architecture

```
app.py        Main window and event wiring (customtkinter)
ui/           Dialogs, progress view, video/playlist views, theme
core/         Everything testable without a window
  downloader    single / playlist / queue downloads, cleanup after cancel or error
  ytdl          yt-dlp options, progress hook, download session
  naming        URL parsing, file name cleaning, path safety
  tagging       ID3 / MP4 / FLAC tags (mutagen); cover art is embedded by yt-dlp
  thumbnail     preview image download, size-limited against decompression bombs
  errors        maps yt-dlp exceptions to typed, user-facing errors
  ffmpeg        trusted ffmpeg lookup
  jsruntime     trusted Deno lookup
  settings      %APPDATA%\MP3Vault\settings.json
  logs          rotating log, uncaught exception hooks
  updates       yt-dlp release check (notice only)
tests/        pytest suite for core/ and ui/
```

Downloads run on worker threads. They never touch widgets: every UI update goes through a single queue drained on the Tk main thread. Errors are classified by type (`core/errors.py`), never by matching strings in the UI.

## Security decisions

- **No executables found by name.** On Windows, a program looked up by name is searched in the app's own folder and the current folder before `PATH`. A `ffmpeg.exe` or `deno.exe` dropped next to `MP3Vault.exe` (for example in Downloads) would run with your permissions. MP3Vault resolves both from absolute `PATH` entries only and passes yt-dlp the absolute location.
- **Hash-locked dependencies.** Every package, including yt-dlp's JS solver, is pinned with SHA-256 hashes ([pip-tools](https://pip-tools.readthedocs.io/)) and installed with `--require-hashes`. The solver ships inside the .exe instead of being downloaded at runtime.
- **Path safety.** Titles and channel names come from YouTube, so they are cleaned and every output path is checked to stay inside the chosen folder (`naming.safe_join`).
- **Cleanup only touches its own files.** After a cancel or error, only files this download created are removed.

## Development

```powershell
py -3.11 -m venv .venv
.venv\Scripts\activate
pip install --require-hashes -r requirements-dev.txt
python -m pytest
```

- `requirements.in` / `requirements-dev.in`: direct dependencies, edit these.
- `requirements.txt` / `requirements-dev.txt`: generated locks, don't edit by hand. The command to regenerate each is at the top of its `.in` file.
- Check the locks for known vulnerabilities: `pip-audit -r requirements.txt --require-hashes`

## Disclaimer

For personal use. Download only content you have the right to download, and respect [YouTube's Terms of Service](https://www.youtube.com/t/terms) and the rights of creators.
