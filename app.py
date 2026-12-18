import os
import re
import tempfile
from pathlib import Path
from urllib.parse import urlparse

from flask import Flask, after_this_request, jsonify, render_template, request, send_file
import yt_dlp

BASE_DIR = Path(__file__).resolve().parent
app = Flask(__name__, template_folder=str(BASE_DIR / "templates"), static_folder=str(BASE_DIR / "static"))
app.config["MAX_CONTENT_LENGTH"] = 2 * 1024 * 1024
ALLOWED_HOSTS = {"tiktok.com", "www.tiktok.com", "m.tiktok.com", "vm.tiktok.com", "vt.tiktok.com"}


def valid_tiktok_url(value: str) -> bool:
    try:
        parsed = urlparse(value.strip())
        host = (parsed.hostname or "").lower()
        return parsed.scheme in {"http", "https"} and (host in ALLOWED_HOSTS or host.endswith(".tiktok.com"))
    except Exception:
        return False


def ydl_options(**extra):
    options = {
        "quiet": True,
        "no_warnings": True,
        "noplaylist": True,
        "extract_flat": False,
        "socket_timeout": 25,
        "retries": 2,
        "http_headers": {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/124.0.0.0 Safari/537.36"},
    }
    options.update(extra)
    return options


@app.get("/")
def home():
    return render_template("index.html")


@app.get("/health")
def health():
    return jsonify({"status": "ok", "service": "Astri TT Downloader"})


@app.post("/api/info")
def info():
    data = request.get_json(silent=True) or {}
    url = str(data.get("url", "")).strip()
    if not valid_tiktok_url(url):
        return jsonify({"error": "Please enter a valid TikTok video URL."}), 400
    try:
        with yt_dlp.YoutubeDL(ydl_options(skip_download=True)) as ydl:
            item = ydl.extract_info(url, download=False)
        return jsonify({
            "id": item.get("id"),
            "title": item.get("title") or "TikTok video",
            "creator": item.get("uploader") or item.get("creator") or "TikTok creator",
            "thumbnail": item.get("thumbnail"),
            "duration": item.get("duration"),
            "views": item.get("view_count"),
            "description": (item.get("description") or "")[:300],
        })
    except Exception as exc:
        return jsonify({"error": clean_error(exc)}), 422


def clean_error(exc):
    message = str(exc).replace("\\n", " ")
    message = re.sub(r"\x1b\[[0-9;]*m", "", message)
    return message[-450:] or "Unable to process this TikTok link. Try again later."


@app.post("/api/download")
def download():
    data = request.get_json(silent=True) or {}
    url = str(data.get("url", "")).strip()
    mode = str(data.get("mode", "video")).lower()
    if not valid_tiktok_url(url):
        return jsonify({"error": "Please enter a valid TikTok video URL."}), 400
    if mode not in {"video", "audio"}:
        mode = "video"

    temp_dir = tempfile.mkdtemp(prefix="astri-tt-")
    output = str(Path(temp_dir) / "%(title).80s-%(id)s.%(ext)s")
    opts = ydl_options(outtmpl=output, format=("bestaudio/best" if mode == "audio" else "best[ext=mp4]/best"))
    if mode == "audio":
        # Keep the original audio container when ffmpeg is unavailable.
        opts["format"] = "bestaudio[ext=m4a]/bestaudio/best"
    try:
        with yt_dlp.YoutubeDL(opts) as ydl:
            info_data = ydl.extract_info(url, download=True)
            filepath = Path(ydl.prepare_filename(info_data))
            if not filepath.exists():
                candidates = [p for p in Path(temp_dir).iterdir() if p.is_file()]
                if not candidates:
                    raise RuntimeError("The download completed but no file was produced.")
                filepath = candidates[0]
        @after_this_request
        def cleanup_download(response):
            import shutil
            shutil.rmtree(temp_dir, ignore_errors=True)
            return response

        return send_file(filepath, as_attachment=True, download_name=filepath.name, conditional=True)
    except Exception as exc:
        import shutil
        shutil.rmtree(temp_dir, ignore_errors=True)
        return jsonify({"error": clean_error(exc)}), 422


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 10000)))
