#!/usr/bin/env python3
"""Explicit local upload of a finished ixi demo to YouTube as PRIVATE.

No recorder imports, no upload on import, no credentials required for --dry-run.
"""
from __future__ import annotations

import argparse
import fcntl
import hashlib
import json
import os
import re
import subprocess
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent
SCOPES = ["https://www.googleapis.com/auth/youtube.force-ssl"]
LANGUAGES = {"en": "English", "es": "Español", "is": "Íslenska", "eu": "Euskara"}
ID_PATTERN = re.compile(r"[A-Za-z0-9_-]{11}")
RECEIPT = "youtube-upload.json"


def read_json(path, default=None):
    if not path.exists():
        return default
    return json.loads(path.read_text(encoding="utf-8"))


def write_json(path, data):
    """Atomic private state, including OAuth tokens and upload IDs."""
    path.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
    fd, name = tempfile.mkstemp(prefix=".ixi-yt-", dir=path.parent)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
            f.write("\n")
            f.flush()
            os.fsync(f.fileno())
        os.replace(name, path)
    finally:
        if os.path.exists(name):
            os.unlink(name)


def digest(path):
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def pick_video(folder, vertical):
    pattern = "*-vertical.mp4" if vertical else "*-demo-hybrid.mp4"
    found = sorted(p for p in folder.glob(pattern) if p.is_file() and p.stat().st_size)
    if len(found) != 1:
        raise ValueError(f"Expected exactly one completed {pattern} in {folder}, found {len(found)}.")
    return found[0]


def locate(app, vertical=False, folder=None, output_root=None):
    if not re.fullmatch(r"[a-z0-9][a-z0-9-]*", app):
        raise ValueError("Use a single recorder profile, e.g. clinamen or ixilang.")
    if folder is not None:
        folder = Path(folder).expanduser().resolve()
        return folder, pick_video(folder, vertical)
    base = Path(output_root or ROOT / "outputs" / ("vertical" if vertical else "")).expanduser() / app
    if not base.is_dir():
        raise ValueError(f"No recording directory: {base}. Supply --folder for a custom run.")
    for run in sorted((p for p in base.iterdir() if p.is_dir()), reverse=True):
        pattern = "*-vertical.mp4" if vertical else "*-demo-hybrid.mp4"
        if any(run.glob(pattern)):
            return run.resolve(), pick_video(run, vertical)
    raise ValueError(f"No finished video under {base}.")


def build_plan(app, vertical=False, folder=None, output_root=None, playlist=None):
    folder, video = locate(app, vertical, folder, output_root)
    text = (folder / "YouTube.txt").read_text(encoding="utf-8").strip()
    title, _, description = text.partition("\n")
    title = title.strip()
    description = re.sub(r"(?m)^Suggested visibility:[^\n]*\s*\Z", "", description).strip()
    if not title or len(title) > 100 or not description or len(description.encode("utf-8")) > 5000:
        raise ValueError("Check title and description in YouTube.txt (100 characters / 5000 UTF-8 bytes).")
    if "<" in title + description or ">" in title + description:
        raise ValueError("YouTube title/description must not contain angle brackets.")
    thumbnail = folder / "thumbnail-preview.jpg"
    if not thumbnail.is_file() or not 0 < thumbnail.stat().st_size <= 2 * 1024 * 1024:
        raise ValueError("Missing or oversized thumbnail-preview.jpg (limit 2 MB).")
    prefix = video.name.removesuffix(".mp4") if vertical else video.name.removesuffix("-hybrid.mp4")
    tracks = {lang: folder / f"{prefix}-{lang}.srt" for lang in LANGUAGES}
    required = not vertical or app == "txalaparta" or any(p.exists() for p in tracks.values())
    if required:
        for path in tracks.values():
            if not path.is_file() or not path.stat().st_size:
                raise ValueError(f"Missing subtitle track: {path}")
            if not re.search(r"\d\d:\d\d:\d\d,\d{3}\s+-->\s+\d\d:", path.read_text(encoding="utf-8")):
                raise ValueError(f"No SRT time codes found in {path}")
    else:
        tracks = {}
    language = "eu" if app == "txalaparta" else "en"
    layout = folder / "diagnostics" / "landscape-layout.json"
    if not vertical and layout.is_file():
        marker = json.loads(layout.read_text(encoding="utf-8"))
        if marker.get("layout") == "full-height-narrated-v1" and marker.get("primary_language") != language:
            raise ValueError("Unexpected narration language in landscape layout marker.")
        if marker.get("layout") == "full-height-separated-v1":
            if marker.get("primary_language") != language:
                raise ValueError("Unexpected permanent caption language in landscape layout marker.")
            # Keep all four SRTs locally, but do not upload the already
            # permanently visible language as an optional duplicate track.
            tracks.pop(language, None)
    return {"folder": folder, "video": video, "title": title, "description": description,
            "thumbnail": thumbnail, "tracks": tracks, "playlist": playlist,
            "language": language, "vertical": vertical}


def validate_media(plan):
    result = subprocess.run(
        ["ffprobe", "-v", "error", "-show_streams", "-show_format", "-of", "json", str(plan["video"])],
        check=True, capture_output=True, text=True)
    data = json.loads(result.stdout)
    v = next((s for s in data["streams"] if s["codec_type"] == "video"), {})
    a = next((s for s in data["streams"] if s["codec_type"] == "audio"), {})
    expected = (1080, 1920) if plan["vertical"] else (1920, 1080)
    if (v.get("width"), v.get("height")) != expected or a.get("channels") != 2:
        raise ValueError(f"Not a completed {expected[0]}×{expected[1]} stereo demo.")
    if float(data["format"]["duration"]) <= 0:
        raise ValueError("Invalid video duration.")
    return float(data["format"]["duration"])


def show_plan(plan, seconds):
    print(f"Video:       {plan['video']} ({seconds:.1f} s)")
    print(f"Title:       {plan['title']}")
    print(f"Description: {plan['description']}")
    print(f"Thumbnail:   {plan['thumbnail'].name}")
    print(f"Subtitles:   {', '.join(plan['tracks']) or 'none (portrait performance)'}")
    print(f"Playlist:    {plan['playlist'] or 'not configured (optional)'}")
    print("Visibility:  PRIVATE — no automatic publication", flush=True)


def authorize(config_dir):
    try:
        from google.oauth2.credentials import Credentials
        from google.auth.transport.requests import Request
        from google.auth.exceptions import RefreshError
        from google_auth_oauthlib.flow import InstalledAppFlow
        from googleapiclient.discovery import build
        from googleapiclient.http import MediaFileUpload
    except ImportError as e:
        raise ValueError("Install uploader dependencies: python -m pip install -r requirements-youtube.txt") from e
    token = config_dir / "token.json"
    secret = config_dir / "client_secret.json"
    creds = Credentials.from_authorized_user_file(str(token), SCOPES) if token.is_file() else None
    if creds and creds.expired and creds.refresh_token:
        try:
            creds.refresh(Request())
        except RefreshError:
            creds = None
    if not creds or not creds.valid or not creds.has_scopes(SCOPES):
        if not secret.is_file():
            raise ValueError(f"Download your Desktop OAuth client JSON from Google Cloud to {secret}.")
        flow = InstalledAppFlow.from_client_secrets_file(str(secret), SCOPES)
        creds = flow.run_local_server(host="127.0.0.1", port=0, open_browser=True,
                                      access_type="offline", prompt="consent")
    write_json(token, json.loads(creds.to_json()))
    return build("youtube", "v3", credentials=creds, cache_discovery=False), MediaFileUpload


def get_channel(api):
    items = api.channels().list(part="id,snippet", mine=True).execute().get("items", [])
    if len(items) != 1:
        raise ValueError("Could not identify one authorized YouTube channel; check the selected Google account.")
    return items[0]["id"], items[0]["snippet"]["title"]


def confirm(message):
    if not sys.stdin.isatty():
        raise ValueError("Interactive confirmation required. Use a terminal, or --yes after configuring channel_id.")
    if input(message + " [y/N]: ").strip().lower() not in ("y", "yes", "s", "si", "sí"):
        raise ValueError("Cancelled; nothing uploaded.")


def body_for(plan):
    return {"snippet": {"title": plan["title"], "description": plan["description"],
                        "categoryId": "10", "defaultLanguage": plan["language"]},
            "status": {"privacyStatus": "private", "selfDeclaredMadeForKids": False}}


def upload_video(api, media, plan):
    request = api.videos().insert(
        part="snippet,status", body=body_for(plan),
        media_body=media(str(plan["video"]), mimetype="video/mp4", chunksize=8 * 1024 * 1024, resumable=True),
        notifySubscribers=False)
    response = None
    while response is None:
        status, response = request.next_chunk(num_retries=5)
        if status:
            print(f"Uploading: {status.progress():.0%}", flush=True)
    video_id = response.get("id")
    if not video_id or not ID_PATTERN.fullmatch(video_id):
        raise RuntimeError("YouTube did not return a valid video ID; check Studio before retrying.")
    return video_id


def video_details(api, video_id, channel_id):
    items = api.videos().list(part="snippet,status,processingDetails", id=video_id).execute().get("items", [])
    if len(items) != 1:
        raise ValueError(f"Video {video_id} not found. Check Studio; refusing to re-upload.")
    item = items[0]
    if item["snippet"]["channelId"] != channel_id:
        raise ValueError("Existing video belongs to a different channel.")
    return item


def matching_titles(api, channel_id, title):
    """Warn about previous manual uploads or an upload from another machine.
    A title match is not a content hash; permit a deliberately revised demo.
    """
    channels = api.channels().list(part="contentDetails", id=channel_id).execute().get("items", [])
    if len(channels) != 1:
        raise ValueError("Could not check the channel's upload playlist.")
    uploads = channels[0]["contentDetails"]["relatedPlaylists"]["uploads"]
    matches = []
    token = None
    for _ in range(3):  # most recent 150 uploads
        params = dict(part="snippet,contentDetails", playlistId=uploads, maxResults=50)
        if token:
            params["pageToken"] = token
        page = api.playlistItems().list(**params).execute()
        matches.extend(x["contentDetails"]["videoId"] for x in page.get("items", [])
                       if x["snippet"].get("title") == title)
        token = page.get("nextPageToken")
        if not token:
            break
    return matches


def set_thumbnail(api, media, plan, video_id):
    api.thumbnails().set(videoId=video_id, media_body=media(str(plan["thumbnail"]),
                                                          mimetype="image/jpeg")).execute()


def add_captions(api, media, plan, video_id):
    if not plan["tracks"]:
        return
    existing = api.captions().list(part="snippet", videoId=video_id).execute().get("items", [])
    # Never overwrite manually edited subtitles; skip an existing language.
    languages = {x["snippet"]["language"] for x in existing}
    for lang, path in plan["tracks"].items():
        if lang in languages:
            print(f"Subtitles {lang}: already present")
            continue
        api.captions().insert(part="snippet",
            body={"snippet": {"videoId": video_id, "language": lang, "name": LANGUAGES[lang], "isDraft": False}},
            media_body=media(str(path), mimetype="application/octet-stream")).execute()
        print(f"Subtitles {lang}: uploaded", flush=True)


def add_playlist(api, playlist, video_id, channel_id):
    info = api.playlists().list(part="snippet", id=playlist).execute().get("items", [])
    if len(info) != 1 or info[0]["snippet"]["channelId"] != channel_id:
        raise ValueError("Playlist not found on the authorized channel; check playlist ID.")
    items = api.playlistItems().list(part="id", playlistId=playlist, videoId=video_id,
                                     maxResults=1).execute().get("items", [])
    if items:
        print("Playlist: already present")
        return
    api.playlistItems().insert(part="snippet", body={"snippet": {
        "playlistId": playlist, "resourceId": {"kind": "youtube#video", "videoId": video_id}}}).execute()
    print("Playlist: added")


def studio_url(video_id):
    return f"https://studio.youtube.com/video/{video_id}/edit"


def ledger_key(channel_id, sha):
    return channel_id + ":" + sha


def run_upload(api, media, plan, config_dir, channel_id, args):
    sha = digest(plan["video"])
    ledger_path = config_dir / "uploads.json"
    ledger = read_json(ledger_path, {})
    key = ledger_key(channel_id, sha)
    receipt = plan["folder"] / RECEIPT
    local = read_json(receipt, {})
    if local and (local.get("sha256") != sha or local.get("channel_id") != channel_id):
        raise ValueError(f"{receipt} belongs to a different video or channel; investigate before uploading.")
    entry = ledger.get(key) or local or {}
    if local and ledger.get(key) and local.get("video_id") and ledger[key].get("video_id") != local["video_id"]:
        raise ValueError("Conflicting local upload receipts; inspect them before continuing.")

    def save():
        entry.update(sha256=sha, channel_id=channel_id)
        ledger[key] = entry
        # The central ledger is written first, then a receipt next to the file.
        write_json(ledger_path, ledger)
        write_json(receipt, entry)

    video_id = entry.get("video_id")
    if args.adopt_video_id:
        if video_id and video_id != args.adopt_video_id:
            raise ValueError("This video already has a different registered YouTube ID.")
        item = video_details(api, args.adopt_video_id, channel_id)
        if item["snippet"]["title"] != plan["title"] or item["status"]["privacyStatus"] != "private":
            raise ValueError("Adoption requires a private video on your channel with the same title.")
        video_id = args.adopt_video_id
        entry.update(video_id=video_id, state="uploaded")
        save()
    elif video_id:
        print(f"Already uploaded: {studio_url(video_id)}. Completing missing metadata only.")
    else:
        if entry.get("state") == "pending":
            if not args.retry_pending:
                raise ValueError("Previous upload may have succeeded. Check Studio; use --adopt-video-id ID "
                                 "if it exists, or --retry-pending only if you confirmed it does not.")
            confirm("You checked Studio and this video does NOT exist. Retry the upload?")
        elif args.retry_pending:
            raise ValueError("--retry-pending requires a pending receipt.")
        # A manual upload or another workstation may not have a local receipt.
        matches = matching_titles(api, channel_id, plan["title"])
        if matches and not args.allow_same_title:
            raise ValueError("A recent upload has the same title: " + ", ".join(matches)
                             + ". Check Studio; use --adopt-video-id ID for an existing private video, "
                               "or --allow-same-title for an intentionally different recording.")
        # If interrupted during the API request, never silently send it again.
        entry.update(state="pending", title=plan["title"])
        save()
        video_id = upload_video(api, media, plan)
        entry.update(video_id=video_id, state="uploaded")
        save()
        print(f"Private video uploaded: {studio_url(video_id)}", flush=True)

    item = video_details(api, video_id, channel_id)
    if item["status"]["privacyStatus"] != "private":
        print("Video is no longer private (possibly published manually). No changes made.")
        return 0
    # Subtitles/playlist can be retried idempotently; keep user edits.
    errors = []
    for name, fn in (
        ("subtitles", lambda: add_captions(api, media, plan, video_id)),
        ("playlist", lambda: add_playlist(api, plan["playlist"], video_id, channel_id) if plan["playlist"] else None),
    ):
        try:
            fn()
        except Exception as exc:
            errors.append(name + ": " + str(exc))
    if not entry.get("thumbnail"):
        try:
            # Shorts custom thumbnails require processing to have finished.
            if plan["vertical"]:
                deadline = time.monotonic() + 120
                while item.get("processingDetails", {}).get("processingStatus") != "succeeded" and item["status"].get("uploadStatus") != "processed":
                    if time.monotonic() >= deadline:
                        raise RuntimeError("Still processing; rerun the same command later.")
                    if item["status"].get("uploadStatus") in ("failed", "rejected", "deleted"):
                        raise RuntimeError("Video processing failed; inspect Studio.")
                    time.sleep(5)
                    item = video_details(api, video_id, channel_id)
                if item["status"]["privacyStatus"] != "private":
                    print("Video was published manually; leaving thumbnail unchanged.")
                    return 0
            set_thumbnail(api, media, plan, video_id)
            entry["thumbnail"] = True
            save()
            print("Thumbnail: uploaded", flush=True)
        except Exception as exc:
            errors.append("thumbnail: " + str(exc))
    entry["state"] = "uploaded" if errors else "complete"
    save()
    print(f"Review in YouTube Studio: {studio_url(video_id)}")
    if errors:
        print("Some metadata still needs attention; rerun the same command (no duplicate upload):",
              *errors, sep="\n", file=sys.stderr)
        return 1
    print("Finished. The video is private; publish manually when ready.")
    return 0


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("app", help="Recording profile, e.g. clinamen")
    parser.add_argument("--vertical", action="store_true")
    parser.add_argument("--folder", type=Path, help="Specific completed recording directory")
    parser.add_argument("--output-root", type=Path, help="Custom root containing app/run directories")
    parser.add_argument("--dry-run", action="store_true", help="Check files and print plan without OAuth/network")
    parser.add_argument("--yes", action="store_true", help="Skip confirmation only with a pinned channel_id")
    parser.add_argument("--playlist", help="Existing playlist ID on your channel (optional)")
    parser.add_argument("--allow-same-title", action="store_true", help="Permit a deliberately new recording with a title already on the channel")
    parser.add_argument("--config-dir", type=Path, default=Path(os.environ.get("XDG_CONFIG_HOME", str(Path.home() / ".config"))) / "ixi-demo-recorder" / "youtube")
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--adopt-video-id", help="Explicitly associate an already uploaded PRIVATE video with the local recording")
    group.add_argument("--retry-pending", action="store_true", help="Retry uncertain upload after manually checking Studio")
    args = parser.parse_args()
    if args.folder and args.output_root:
        parser.error("--folder and --output-root are mutually exclusive")
    if args.adopt_video_id and not ID_PATTERN.fullmatch(args.adopt_video_id):
        parser.error("Expected an 11-character YouTube video ID")
    try:
        cfg_dir = args.config_dir.expanduser().resolve()
        cfg_path = cfg_dir / "config.json"
        config = read_json(cfg_path, {})
        plan = build_plan(args.app, args.vertical, args.folder, args.output_root,
                          args.playlist or config.get("playlist_id"))
        seconds = validate_media(plan)
        show_plan(plan, seconds)
        if args.dry_run:
            print("Dry run: no OAuth, network calls or uploads.")
            return 0
        cfg_dir.mkdir(parents=True, exist_ok=True, mode=0o700)
        with (cfg_dir / "upload.lock").open("a") as lock:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
            # Reload inside lock so parallel commands cannot use stale state.
            config = read_json(cfg_path, {})
            api, media = authorize(cfg_dir)
            channel_id, channel_name = get_channel(api)
            print(f"Authorized channel: {channel_name} ({channel_id})")
            if config.get("channel_id") and config["channel_id"] != channel_id:
                raise ValueError("OAuth selected a different channel than your pinned channel_id. Refusing to upload.")
            if args.yes and not config.get("channel_id"):
                raise ValueError("--yes requires a previously confirmed channel_id.")
            if not args.yes:
                confirm(f"Use PRIVATE video on channel '{channel_name}'?")
            if not config.get("channel_id"):
                config["channel_id"] = channel_id
                write_json(cfg_path, config)
            return run_upload(api, media, plan, cfg_dir, channel_id, args)
    except KeyboardInterrupt:
        print("\nInterrupted. Check Studio before retrying a pending upload.", file=sys.stderr)
        return 1
    except Exception as exc:
        print(f"Upload stopped: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
