import re
import requests
import yt_dlp


""" yt-dlp's own __version__ (e.g. "2026.07.04") and PyPI's info.version (e.g. "2026.7.4") are
the SAME release formatted differently — comparing them as strings says they differ forever,
even right after updating. Parse into an int tuple so equal versions compare equal. """
def parse_version_tuple(version_string: str):
    return tuple(int(part) for part in re.split(r'\D+', version_string) if part != '')


""" Returns the newer yt-dlp version string available on PyPI, or None if already up to date.
Network/format errors propagate; the caller decides whether to swallow them. """
def newer_ytdlp_version(timeout=5):
    response = requests.get("https://pypi.org/pypi/yt-dlp/json", timeout=timeout)
    latestVersion = response.json()["info"]["version"]
    if parse_version_tuple(latestVersion) > parse_version_tuple(yt_dlp.version.__version__):
        return latestVersion
    return None


""" What the update notice tells the user. MP3Vault never installs anything itself: build.ps1 is the
only update path, so yt-dlp always comes from the hash-verified lock (requirements.txt) and the
.exe, the .venv and the lock never drift apart. """
def update_instructions(latest_version: str):
    return (f"yt-dlp {latest_version} is available (installed: {yt_dlp.version.__version__}).\n\n"
            "To update: close MP3Vault and run this in the project folder:\n\n"
            "    .\\build.ps1 -UpdateYtDlp\n\n"
            "It updates the lock, runs the tests and rebuilds the .exe.")
