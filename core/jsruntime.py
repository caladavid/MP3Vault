import os

from core import ffmpeg


DENO_EXE = "deno.exe" if os.name == "nt" else "deno"


""" Absolute path of the deno to use for YouTube's JS challenges, or None. Same rule as ffmpeg:
left to itself, yt-dlp looks for deno in the .exe's folder and the CURRENT folder before PATH
(utils/_jsruntime._find_exe), so a deno.exe planted next to MP3Vault.exe would run. Only absolute
PATH entries are trusted. """
def find_deno(path_env=None):
    folder = ffmpeg.search_path(path_env, exe=DENO_EXE)
    return os.path.join(folder, DENO_EXE) if folder else None


""" yt-dlp's js_runtimes option: the trusted deno by absolute path, or no runtime at all (an empty
dict, NOT {'deno': {}}, which would make yt-dlp search for it by name again). """
def js_runtimes_option():
    deno = find_deno()
    return {'deno': {'path': deno}} if deno else {}
