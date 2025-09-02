#!/usr/bin/env python3
import argparse
import sys
import os
from typing import List

try:
    from yt_dlp import YoutubeDL
except ImportError:
    print("yt-dlp is required. Install with: pip install yt-dlp", file=sys.stderr)
    sys.exit(1)


DEFAULT_QUERY = "Trending news now in the world"


def is_relevant_title(video_title: str) -> bool:
    if not video_title:
        return False
    title = video_title.lower()
    must_keywords = ["news"]
    bonus_keywords = [
        "world",
        "breaking",
        "today",
        "now",
        "update",
        "headlines",
        "live",
        "global",
        "international",
        "latest",
        "this hour",
        "this morning",
        "this evening",
    ]
    if not any(k in title for k in must_keywords):
        return False
    if any(k in title for k in bonus_keywords):
        return True
    # If it contains 'news' but none of the bonus terms, be conservative
    return False


def search_youtube_video_links(query: str, max_results: int) -> List[str]:
    ydl_opts = {
        "quiet": True,
        "no_warnings": True,
        "skip_download": True,
        "extract_flat": "in_playlist",
    }
    with YoutubeDL(ydl_opts) as ydl:
        search_term = f"ytsearch{max_results}:{query}"
        result = ydl.extract_info(search_term, download=False)
    entries = result.get("entries", []) if isinstance(result, dict) else []

    links: List[str] = []
    for entry in entries:
        if not isinstance(entry, dict):
            continue
        title = entry.get("title") or ""
        if not is_relevant_title(title):
            continue
        url = entry.get("url") or entry.get("webpage_url")
        if not url:
            continue
        # When extract_flat is used, url may be a bare video ID
        if len(url) == 11 and not url.startswith("http"):
            url = f"https://www.youtube.com/watch?v={url}"
        if "youtube.com" in url or "youtu.be" in url:
            links.append(url)
    return links


def download_videos(links: List[str], output_dir: str) -> None:
    if not links:
        return
    os.makedirs(output_dir, exist_ok=True)
    ydl_opts = {
        "quiet": True,
        "no_warnings": True,
        "outtmpl": os.path.join(output_dir, "%(title).200s-%(id)s.%(ext)s"),
        "format": "bestvideo+bestaudio/best",
        "merge_output_format": "mp4",
        "postprocessors": [
            {"key": "FFmpegVideoConvertor", "preferedformat": "mp4"},
        ],
        # Be resilient to transient errors
        "retries": 3,
        "fragment_retries": 3,
        "concurrent_fragment_downloads": 3,
    }
    with YoutubeDL(ydl_opts) as ydl:
        for url in links:
            try:
                ydl.download([url])
            except Exception:
                # Continue on failure
                continue


def main() -> int:
    parser = argparse.ArgumentParser(
        description=(
            "Search YouTube for trending world news, print only video links, "
            "and optionally download them."
        )
    )
    parser.add_argument(
        "--query",
        type=str,
        default=DEFAULT_QUERY,
        help=f"Search query (default: '{DEFAULT_QUERY}')",
    )
    parser.add_argument(
        "--max-results",
        type=int,
        default=25,
        help="Maximum number of search results to consider (default: 25)",
    )
    parser.add_argument(
        "--print-only",
        action="store_true",
        help="Print only the links (one per line) and exit",
    )
    parser.add_argument(
        "--download",
        action="store_true",
        help="Download the found videos to --output-dir",
    )
    parser.add_argument(
        "--output-dir",
        type=str,
        default="downloads",
        help="Directory to write downloads (default: downloads)",
    )

    args = parser.parse_args()

    links = search_youtube_video_links(args.query, args.max_results)

    # Always print the links when --print-only is specified
    if args.print_only:
        for link in links:
            print(link)
        return 0

    # If not print-only, still adhere to the user's requirement when parsing output
    # by printing only links when stdout is expected to be parsed. If downloading,
    # we keep stdout clean and silent.
    if not args.download:
        for link in links:
            print(link)

    if args.download and links:
        download_videos(links, args.output_dir)

    return 0


if __name__ == "__main__":
    sys.exit(main())

