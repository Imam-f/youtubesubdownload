import json
import os
import subprocess
from datetime import datetime, timedelta, timezone
from concurrent.futures import ThreadPoolExecutor, as_completed
import re

# Settings
HISTORY_FILE = 'histori-tontonan.json'
LANG = 'en'  # Change to your preferred subtitle language

# Create output folder with today's date
output_folder = f"subtitles_{datetime.now().strftime('%Y%m%d')}"
os.makedirs(output_folder, exist_ok=True)

# Load YouTube history
with open(HISTORY_FILE, 'r', encoding='utf-8') as f:
    history = json.load(f)

now = datetime.now(timezone.utc)
two_weeks_ago = now - timedelta(weeks=2)

# Filter for recent video entries
video_entries = [
    entry for entry in history
    if entry.get('header') == 'YouTube'
    and entry.get('titleUrl', '').startswith('https://www.youtube.com/watch')
    and datetime.fromisoformat(entry['time'].replace('Z', '+00:00')) >= two_weeks_ago
]

print(f"Found {len(video_entries)} videos in the last 2 weeks.")

def sanitize_filename(title):
    # Remove invalid filename characters
    return re.sub(r'[\\/*?:"<>|]', '_', title)

def subtitle_exists(title):
    base = os.path.join(output_folder, sanitize_filename(title))
    for ext in ['.en.vtt', '.en.srt', '.vtt', '.srt']:
        if os.path.exists(base + ext):
            return True
    return False

def download_subtitle(entry):
    title = entry['title']
    url = entry['titleUrl']
    safe_title = sanitize_filename(title)
    if subtitle_exists(title):
        print(f"Subtitle already exists for: {title}")
        return
    print(f"Downloading subtitles for: {title}")
    result = subprocess.run([
        'yt-dlp',
        '--write-auto-sub',
        '--sub-lang', LANG,
        '--skip-download',
        '--output', os.path.join(output_folder, f'{safe_title}.%(ext)s'),
        url
    ], capture_output=True, text=True)
    if result.returncode != 0:
        print(f"Failed to download subtitles for: {title}\n{result.stderr}")

try:
    with ThreadPoolExecutor(max_workers=2) as executor:
        futures = [executor.submit(download_subtitle, entry) for entry in video_entries]
        for future in as_completed(futures):
            pass  # Output is handled in download_subtitle
except KeyboardInterrupt:
    print("\nDownload interrupted by user. Exiting gracefully...")
except Exception as e:
    print(f"An error occurred: {e}")

print("All downloads complete or interrupted.")