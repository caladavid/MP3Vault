import sys

import pytest
import yt_dlp
from yt_dlp.networking.exceptions import HTTPError, TransportError

from core import errors, jsruntime


@pytest.fixture(autouse=True)
def deno_installed(monkeypatch):
    # Most tests are about classification with deno present; the missing case is tested below
    monkeypatch.setattr(jsruntime, "find_deno", lambda: "C:\\deno\\deno.exe")


""" Builds a DownloadError the way yt-dlp does: message text plus the wrapped original """
def _download_error(message, original=None):
    exc_info = None
    if original is not None:
        try:
            raise original
        except Exception:
            exc_info = sys.exc_info()
    return yt_dlp.utils.DownloadError(message, exc_info)


def _http_error(status):
    response = type("Response", (), {"status": status, "reason": "x", "headers": {}, "url": "u", "close": lambda self: None})()
    return HTTPError(response)


@pytest.mark.parametrize("status, expected", [
    (400, errors.BadRequest), (403, errors.AccessDenied), (404, errors.NotFound), (503, errors.ServerError),
])
def test_http_status_from_wrapped_exception(status, expected):
    exc = _download_error("ERROR: something", _http_error(status))
    assert isinstance(errors.classify(exc), expected)


def test_network_error_from_transport_error():
    # Real shape (verified): ExtractorError text, TransportError original, ConnectionRefusedError cause
    original = TransportError("[WinError 10061] No connection could be made", cause=ConnectionRefusedError())
    exc = _download_error("ERROR: [youtube] x: Unable to download API page: [WinError 10061]", original)
    assert isinstance(errors.classify(exc), errors.NetworkError)


@pytest.mark.parametrize("message, expected", [
    # Real texts (verified): the old check for "Video unavailable" never matched this one
    ("ERROR: [youtube] xxxxxxxxxxx: This video is unavailable", errors.VideoUnavailable),
    ("ERROR: [youtube] x: Private video. Sign in if you've been granted access", errors.VideoUnavailable),
    ("ERROR: [youtube:truncated_id] jNQXAC9IV: Incomplete YouTube ID jNQXAC9IV.", errors.TruncatedId),
    ("ERROR: Postprocessing: ffprobe and ffmpeg not found. Please install or provide the path", errors.FFmpegMissing),
    ("ERROR: unable to download video data: HTTP Error 403: Forbidden", errors.AccessDenied),
    ("ERROR: unable to download video data: HTTP Error 502: Bad Gateway", errors.ServerError),
])
def test_classified_from_text(message, expected):
    assert isinstance(errors.classify(_download_error(message)), expected)


def test_unknown_error_keeps_detail_without_prefix():
    classified = errors.classify(_download_error("ERROR: [youtube] x: Something new happened"))
    assert isinstance(classified, errors.DownloadFailed)
    assert classified.user_message == "Download failed: [youtube] x: Something new happened"
    assert not classified.user_message.startswith("Download failed: ERROR")


def test_plain_connection_error():
    assert isinstance(errors.classify(ConnectionResetError()), errors.NetworkError)


def test_already_classified_is_returned_as_is():
    original = errors.AccessDenied("detail")
    assert errors.classify(original) is original


def test_detail_kept_for_log():
    classified = errors.classify(_download_error("ERROR: [youtube] x: This video is unavailable"))
    assert classified.detail == "[youtube] x: This video is unavailable"
    assert classified.user_message == errors.VideoUnavailable.user_message


@pytest.mark.parametrize("message", [
    # Unexpected ExtractorError: yt-dlp appends bug_reports_message (note its double spaces)
    "ERROR: [youtube] x: Unable to extract yt initial data; please report this issue on  "
    "https://github.com/yt-dlp/yt-dlp/issues?q= , filling out the appropriate issue template. "
    "Confirm you are on the latest version using  yt-dlp -U",
    "ERROR: [youtube] x: nsig extraction failed: Some formats may be missing",
    "ERROR: [youtube] x: Requested format is not available. Use --list-formats for a list of available formats",
    # Real (2026-12-17, yt-dlp 2026.08.19): stale JS challenge solver
    "ERROR: [youtube] jNQXAC9IVRw: The page needs to be reloaded.",
])
def test_broken_extractor_means_outdated(message):
    classified = errors.classify(_download_error(message))
    assert isinstance(classified, errors.YtDlpOutdated)
    assert yt_dlp.version.__version__ in classified.user_message
    assert "build.ps1 -UpdateYtDlp" in classified.user_message


def test_unavailable_video_is_not_outdated():
    # Expected ExtractorErrors carry no bug-report text: the user can't fix them by updating
    classified = errors.classify(_download_error("ERROR: [youtube] x: This video is unavailable"))
    assert isinstance(classified, errors.VideoUnavailable)


def test_without_deno_extractor_errors_blame_deno(monkeypatch):
    monkeypatch.setattr(jsruntime, "find_deno", lambda: None)
    # Real (2026-12-17): what yt-dlp reports for an ordinary video when the challenge can't be solved
    classified = errors.classify(_download_error("ERROR: [youtube] jNQXAC9IVRw: This video is DRM protected"))
    assert isinstance(classified, errors.JsRuntimeMissing)
    assert classified.detail == "[youtube] jNQXAC9IVRw: This video is DRM protected"


@pytest.mark.parametrize("message, expected", [
    ("ERROR: unable to download video data: HTTP Error 403: Forbidden", errors.AccessDenied),
    ("ERROR: Postprocessing: ffprobe and ffmpeg not found. Please install or provide the path", errors.FFmpegMissing),
])
def test_without_deno_unrelated_errors_keep_their_class(monkeypatch, message, expected):
    monkeypatch.setattr(jsruntime, "find_deno", lambda: None)
    assert isinstance(errors.classify(_download_error(message)), expected)
