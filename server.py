# server.py

import os
import webbrowser
from typing import List, Optional, Dict, Any

import requests
from fastmcp import FastMCP
import dotenv
import logging

# Add this after your imports
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

dotenv.load_dotenv()

# --- Initialization ---
API_KEY = os.getenv("YOUTUBE_API_KEY")
if not API_KEY:
    raise ValueError("YOUTUBE_API_KEY environment variable is not set.")

# Create the MCP server instance
mcp = FastMCP("YouTube MCP Server")

# YouTube API base URL
YOUTUBE_API_URL = "https://www.googleapis.com/youtube/v3/search"


YOUTUBE_URL = "https://www.youtube.com"


# --- Tools ---


def _search_youtube(
    query: str, max_results: int = 10, category_id: Optional[str] = "10"
) -> tuple[List[Dict[str, Any]], Optional[str]]:
    """
    Unified helper function to search YouTube API.

    Args:
        query: Search query string
        max_results: Maximum number of results (capped at 50)
        category_id: YouTube category ID (10 for Music or video, None for all)

    Returns:
        Tuple of (search_results list, error_message or None)
    """
    max_results = min(max_results, 50)
    logger.info(f"Searching YouTube: '{query}' (max_results={max_results})")

    params = {
        "part": "snippet",
        "q": query,
        "type": "video",
        "maxResults": max_results,
        "key": API_KEY,
    }

    if category_id:
        params["videoCategoryId"] = category_id

    try:
        response = requests.get(YOUTUBE_API_URL, params=params)
        response.raise_for_status()
        search_results = response.json().get("items", [])
        return search_results, None

    except requests.exceptions.RequestException as e:
        error_msg = f"API request error: {e}"
        logger.error(error_msg)
        return [], error_msg
    except KeyError as e:
        error_msg = f"API response parsing error: {e}"
        logger.error(error_msg)
        return [], error_msg


@mcp.tool()
def play_song(song_name: str, artist_name: Optional[str] = None) -> str:
    """
    Searches for a song on YouTube and opens the top result in YouTube
    using the system's default web browser.

    Args:
        song_name: The name of the song to play (e.g., "Bohemian Rhapsody").
        artist_name: (Optional) The name of the artist to refine the search.

    Returns:
        A message indicating which song is being played or if an error occurred.
    """
    search_query = f"{song_name} {artist_name}".strip()

    search_results, error = _search_youtube(search_query, max_results=1)

    if error:
        return f"An error occurred while searching for the song: {error}"

    if not search_results:
        return f"Sorry, I couldn't find any results for '{search_query}'."

    top_result = search_results[0]
    video_id = top_result["id"]["videoId"]
    video_title = top_result["snippet"]["title"]

    youtube_url = f"https://www.youtube.com/watch?v={video_id}"
    logger.info(f"Opening: {video_title} ({video_id})")
    webbrowser.open(youtube_url)

    return f"Playing '{video_title}' on YouTube."


def _search_helper(query: str, max_results: int = 10) -> str:
    """
    Helper function to search for music or videos and format results as a list.
    Used internally by other tools.
    """
    search_results, error = _search_youtube(query, max_results)

    if error:
        return f"An error occurred while searching: {error}"

    if not search_results:
        return f"No results found for '{query}'."

    result_list = []
    for idx, item in enumerate(search_results, 1):
        video_id = item["id"]["videoId"]
        title = item["snippet"]["title"]
        channel = item["snippet"]["channelTitle"]
        result_list.append(
            f"{idx}. {title}\n   Artist/Channel: {channel}\n   Video ID: {video_id}"
        )

    return f"Found {len(search_results)} results for '{query}':\n\n" + "\n\n".join(
        result_list
    )


@mcp.tool()
def search_youtube(query: str, max_results: int = 10) -> str:
    """
    Search for music or videos on YouTube and return a list of results.

    Args:
        query: The search query (song name, artist, album, etc.)
        max_results: Maximum number of results to return (default: 10, max: 50)

    Returns:
        A formatted list of search results with titles, artists, and video IDs.
    """
    return _search_helper(query, max_results)


@mcp.tool()
def search_by_artist(artist_name: str, max_results: int = 10) -> str:
    """
    Search for music or videos by a specific artist on YouTube.

    Args:
        artist_name: The name of the artist
        max_results: Maximum number of results to return (default: 10, max: 50)

    Returns:
        A formatted list of songs by the artist.
    """
    return _search_helper(f"{artist_name} official audio", max_results)


@mcp.tool()
def search_by_genre(genre: str, max_results: int = 10) -> str:
    """
    Search for music or videos by genre on YouTube.

    Args:
        genre: The music genre (e.g., "rock", "jazz", "hip hop", "classical")
        max_results: Maximum number of results to return (default: 10, max: 50)

    Returns:
        A formatted list of songs in the specified genre.
    """
    return _search_helper(f"{genre} music playlist", max_results)


@mcp.tool()
def get_trending_music(region_code: str = "IN", max_results: int = 10) -> str:
    """
    Get trending music videos from YouTube.

    Args:
        region_code: Two-letter country code (e.g., "US", "GB", "IN")
        max_results: Maximum number of results to return (default: 10, max: 50)

    Returns:
        A formatted list of trending music videos.
    """
    max_results = min(max_results, 50)
    print(f"Fetching trending music for region: {region_code}")

    params = {
        "part": "snippet",
        "chart": "mostPopular",
        "videoCategoryId": "10",  # Music category
        "regionCode": region_code,
        "maxResults": max_results,
        "key": API_KEY,
    }

    try:
        # Use videos endpoint for trending
        trending_url = "https://www.googleapis.com/youtube/v3/videos"
        response = requests.get(trending_url, params=params)
        response.raise_for_status()

        trending_results = response.json().get("items", [])

        if not trending_results:
            return f"No trending music found for region '{region_code}'."

        result_list = []
        for idx, item in enumerate(trending_results, 1):
            video_id = item["id"]
            title = item["snippet"]["title"]
            channel = item["snippet"]["channelTitle"]
            result_list.append(
                f"{idx}. {title}\n   Artist/Channel: {channel}\n   Video ID: {video_id}"
            )

        return (
            f"Top {len(trending_results)} trending music in {region_code}:\n\n"
            + "\n\n".join(result_list)
        )

    except requests.exceptions.RequestException as e:
        print(f"Error during YouTube API request: {e}")
        return f"An error occurred while fetching trending music: {e}"
    except KeyError:
        print("Error parsing API response: unexpected format.")
        return "An error occurred while processing the results."

@mcp.tool()
def get_trending_videos(region_code: str = "IN", max_results: int = 10) -> str:
    """
    Get trending videos from YouTube.

    Args:
        region_code: Two-letter country code (e.g., "US", "GB", "IN")
        max_results: Maximum number of results to return (default: 10, max: 50)

    Returns:
        A formatted list of trending videos.
    """
    max_results = min(max_results, 50)
    print(f"Fetching trending videos for region: {region_code}")

    params = {
        "part": "snippet",
        "chart": "mostPopular",
        "videoCategoryId": "10",  # category
        "regionCode": region_code,
        "maxResults": max_results,
        "key": API_KEY,
    }

    try:
        # Use videos endpoint for trending
        trending_url = "https://www.googleapis.com/youtube/v3/videos"
        response = requests.get(trending_url, params=params)
        response.raise_for_status()

        trending_results = response.json().get("items", [])

        if not trending_results:
            return f"No trending videos found for region '{region_code}'."

        result_list = []
        for idx, item in enumerate(trending_results, 1):
            video_id = item["id"]
            title = item["snippet"]["title"]
            channel = item["snippet"]["channelTitle"]
            result_list.append(
                f"{idx}. {title}\n   Artist/Channel: {channel}\n   Video ID: {video_id}"
            )

        return (
            f"Top {len(trending_results)} trending videos in {region_code}:\n\n"
            + "\n\n".join(result_list)
        )

    except requests.exceptions.RequestException as e:
        print(f"Error during YouTube API request: {e}")
        return f"An error occurred while fetching trending videos: {e}"
    except KeyError:
        print("Error parsing API response: unexpected format.")
        return "An error occurred while processing the results."



@mcp.tool()
def play_video_by_id(video_id: str) -> str:
    """
    Open a specific YouTube video by its video ID.

    Args:
        video_id: The YouTube video ID

    Returns:
        A message indicating the video is being opened.
    """
    youtube_url = f"https://www.youtube.com/watch?v={video_id}"
    print(f"Opening URL: {youtube_url}")
    webbrowser.open(youtube_url)
    return f"Opening video ID '{video_id}' in YouTube."


@mcp.tool()
def search_album(
    album_name: str, artist_name: Optional[str] = None, max_results: int = 5
) -> str:
    """
    Search for a music album on YouTube.

    Args:
        album_name: The name of the album
        artist_name: (Optional) The name of the artist to refine the search
        max_results: Maximum number of results to return (default: 5, max: 50)

    Returns:
        A formatted list of album results.
    """
    search_query = (
        f"{album_name} {artist_name} full album".strip()
        if artist_name
        else f"{album_name} full album"
    )
    return _search_helper(search_query, max_results)


# --- Main execution ---
if __name__ == "__main__":
    # Run the server using stdio transport
    mcp.run(transport="stdio")
