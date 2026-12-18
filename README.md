# Astri TT Downloader

A responsive TikTok link downloader powered by Flask and yt-dlp. Includes the uploaded bgutil-ytdlp-pot-provider source under `provider/` for reference; that project is a YouTube PO-token provider and is not required for TikTok downloads.

## Run locally

```bash
python -m venv .venv
# Windows: .venv\\Scripts\\activate
# macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
python app.py
```

Open http://localhost:10000.

## Deploy to Render

1. Push this folder to a GitHub repository.
2. In Render, choose **New + → Blueprint** and select the repository (or create a Python Web Service).
3. Render reads `render.yaml`; the service starts with Gunicorn and binds through Render's `PORT` environment.
4. Health endpoint: `/health`.

## Notes

- Uses yt-dlp's TikTok extractor; availability depends on TikTok's current response and regional/network restrictions.
- Some videos may require cookies or may be unavailable. This starter does not collect or store user credentials/cookies.
- Audio mode downloads the available audio stream/container. MP3 conversion requires FFmpeg, which is not installed by default in this Render blueprint.
- Only download content you own or have permission to save, and respect creators' rights and platform terms.
- Render free instances use ephemeral storage; downloaded files are temporary.
