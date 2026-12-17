import yt_dlp
from yt_dlp.networking.exceptions import HTTPError, TransportError

from core import jsruntime


""" Base of every error MP3Vault reports to the user. `user_message` is what the UI shows;
`detail` keeps yt-dlp's original text for the log. The UI decides by TYPE, never by searching
error strings, so yt-dlp rewording a message can only affect classify() below. """
class MP3VaultError(Exception):
    user_message = "Something went wrong."

    def __init__(self, detail: str = ""):
        super().__init__(detail or self.user_message)
        self.detail = detail


class BadRequest(MP3VaultError):
    user_message = "Bad request (Error 400). Please check the URL."


class AccessDenied(MP3VaultError):
    user_message = "Access denied by YouTube (Error 403). Try again later or update yt-dlp (build.ps1 -UpdateYtDlp)."


class NotFound(MP3VaultError):
    user_message = "Video not found (Error 404)."


class ServerError(MP3VaultError):
    user_message = "YouTube server error. Please try again later."


class TruncatedId(MP3VaultError):
    user_message = "The YouTube video ID is incomplete or truncated."


class VideoUnavailable(MP3VaultError):
    user_message = "This video is unavailable (deleted, private or blocked)."


class NetworkError(MP3VaultError):
    user_message = "Network error. Please check your internet connection."


class FFmpegMissing(MP3VaultError):
    # Deliberately NOT "put ffmpeg.exe next to MP3Vault": that folder (often Downloads) is where a
    # planted ffmpeg.exe would sit, so it is not trusted (see core.ffmpeg)
    user_message = "FFmpeg was not found. Install FFmpeg and add its folder to the PATH, then try again."


""" YouTube changed something the installed yt-dlp can't handle. The fix is never on the user's
side of the URL: rebuild with a newer yt-dlp (build.ps1 -UpdateYtDlp), the only update path, so
the hash-verified lock stays the single source of truth. """
class YtDlpOutdated(MP3VaultError):
    @property
    def user_message(self):
        return (f"YouTube changed something and yt-dlp {yt_dlp.version.__version__} can no longer "
                "read it. yt-dlp is probably out of date: close MP3Vault and run "
                "build.ps1 -UpdateYtDlp in the project folder.")


""" No trusted deno found (see core.jsruntime): YouTube's JS challenges can't be solved, so formats
go missing and the errors yt-dlp then reports are misleading (seen: "This video is DRM protected"
on an ordinary video). Without deno, any extractor failure is reported as this instead. """
class JsRuntimeMissing(MP3VaultError):
    user_message = ("Deno was not found. YouTube now requires it to download: install it "
                    "(winget install DenoLand.Deno), make sure its folder is on the PATH, and restart MP3Vault.")


""" Anything not recognized: shows yt-dlp's own text, without its "ERROR:" prefix """
class DownloadFailed(MP3VaultError):
    @property
    def user_message(self):
        return f"Download failed: {self.detail}" if self.detail else "Download failed."


HTTP_STATUS_ERRORS = {400: BadRequest, 403: AccessDenied, 404: NotFound}

# Texts that mean the extractor itself broke. yt-dlp appends "Confirm you are on the latest version
# using yt-dlp -U" to every UNEXPECTED ExtractorError (utils.bug_reports_message), which is exactly
# the "YouTube changed, yt-dlp hasn't caught up" case; the others are its usual symptoms.
OUTDATED_MARKERS = (
    "confirm you are on the latest version",
    "nsig extraction failed",
    "unable to extract",
    "requested format is not available",
    "the page needs to be reloaded",
)

# Classes that say nothing about deno: the cause is the URL, the network or ffmpeg
NOT_JS_RELATED = (BadRequest, AccessDenied, NotFound, ServerError, TruncatedId, NetworkError, FFmpegMissing)


def _clean(text: str):
    text = text.strip()
    return text[len("ERROR:"):].strip() if text.startswith("ERROR:") else text


""" Translates any exception from yt-dlp (or the network) into an MP3VaultError subclass.
Prefers the ORIGINAL exception yt-dlp wraps (DownloadError.exc_info and its .cause) over the
message text; the text checks below are the fallback for errors yt-dlp only reports as text
(verified on real errors: unavailable/truncated -> ExtractorError, no network -> TransportError). """
def classify(exc: BaseException) -> MP3VaultError:
    if isinstance(exc, MP3VaultError):
        return exc
    classified = _classify(exc)
    if not isinstance(classified, NOT_JS_RELATED) and jsruntime.find_deno() is None:
        return JsRuntimeMissing(classified.detail)
    return classified


def _classify(exc: BaseException) -> MP3VaultError:

    detail = _clean(str(exc))
    candidates = [exc]
    if isinstance(exc, yt_dlp.utils.DownloadError) and exc.exc_info and exc.exc_info[1] is not None:
        candidates.append(exc.exc_info[1])
    candidates += [getattr(c, "cause", None) for c in list(candidates)]

    for candidate in candidates:
        if isinstance(candidate, HTTPError):
            if candidate.status in HTTP_STATUS_ERRORS:
                return HTTP_STATUS_ERRORS[candidate.status](detail)
            if candidate.status >= 500:
                return ServerError(detail)
        if isinstance(candidate, (TransportError, ConnectionError, TimeoutError)):
            return NetworkError(detail)

    lower = detail.lower()
    if "ffmpeg not found" in lower or "ffprobe and ffmpeg not found" in lower:
        return FFmpegMissing(detail)
    if "youtube:truncated_id" in lower or "incomplete youtube id" in lower:
        return TruncatedId(detail)
    for status, errorClass in HTTP_STATUS_ERRORS.items():
        if f"http error {status}" in lower:
            return errorClass(detail)
    if "http error 5" in lower:
        return ServerError(detail)
    if any(marker in lower for marker in OUTDATED_MARKERS):
        return YtDlpOutdated(detail)
    if "unavailable" in lower or "private video" in lower:
        return VideoUnavailable(detail)
    return DownloadFailed(detail)
