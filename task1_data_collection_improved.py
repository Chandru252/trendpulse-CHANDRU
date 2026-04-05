import requests
import time
import json
import os
import logging
from datetime import datetime
from typing import Dict, List, Optional

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('data_collection.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

# Base URLs for HackerNews API
TOP_STORIES_URL = "https://hacker-news.firebaseio.com/v0/topstories.json"
ITEM_URL = "https://hacker-news.firebaseio.com/v0/item/{}.json"

# Configuration
REQUEST_TIMEOUT = 10
REQUEST_DELAY = 0.5  # seconds between individual requests
STORIES_PER_CATEGORY = 25
MAX_STORIES_TO_CHECK = 500

# Required headers
headers = {"User-Agent": "TrendPulse/1.0"}

# Categories and keywords (case-insensitive)
CATEGORIES = {
    "technology": ["ai", "software", "tech", "code", "computer", "data", "cloud", "api", "gpu", "llm"],
    "worldnews": ["war", "government", "country", "president", "election", "climate", "attack", "global"],
    "sports": ["nfl", "nba", "fifa", "sport", "game", "team", "player", "league", "championship"],
    "science": ["research", "study", "space", "physics", "biology", "discovery", "nasa", "genome"],
    "entertainment": ["movie", "film", "music", "netflix", "game", "book", "show", "award", "streaming"]
}


def get_category(title: str) -> Optional[str]:
    """
    Determine category based on title keywords.
    Returns first matching category or None.
    """
    title_lower = title.lower()
    for category, keywords in CATEGORIES.items():
        if any(keyword in title_lower for keyword in keywords):
            return category
    return None


def fetch_story(story_id: int) -> Optional[Dict]:
    """Fetch a single story from HackerNews API."""
    try:
        response = requests.get(
            ITEM_URL.format(story_id),
            headers=headers,
            timeout=REQUEST_TIMEOUT
        )
        response.raise_for_status()
        return response.json()
    except requests.exceptions.Timeout:
        logger.warning(f"Timeout fetching story {story_id}")
        return None
    except requests.exceptions.RequestException as e:
        logger.warning(f"Failed to fetch story {story_id}: {e}")
        return None


def validate_story(story: Dict) -> bool:
    """Validate story has required fields."""
    required_fields = ["id", "title"]
    return story and all(field in story for field in required_fields)


def extract_story_data(story: Dict, category: str) -> Dict:
    """Extract and format story data."""
    return {
        "post_id": story.get("id"),
        "title": story.get("title"),
        "category": category,
        "score": story.get("score", 0),
        "num_comments": story.get("descendants", 0),
        "author": story.get("by", "unknown"),
        "collected_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "url": story.get("url", "")
    }


def main():
    """Main data collection function."""
    logger.info("Starting TrendPulse data collection...")
    
    # Step 1: Fetch top story IDs
    try:
        logger.info(f"Fetching top {MAX_STORIES_TO_CHECK} story IDs...")
        response = requests.get(
            TOP_STORIES_URL,
            headers=headers,
            timeout=REQUEST_TIMEOUT
        )
        response.raise_for_status()
        story_ids = response.json()[:MAX_STORIES_TO_CHECK]
        logger.info(f"Fetched {len(story_ids)} story IDs")
    except requests.exceptions.RequestException as e:
        logger.error(f"Failed to fetch top stories: {e}")
        return

    collected_stories = []
    category_counts: Dict[str, int] = {cat: 0 for cat in CATEGORIES}

    # Step 2: Loop through story IDs (single pass)
    logger.info("Collecting stories by category...")
    for idx, story_id in enumerate(story_ids):
        # Check if we've collected enough for all categories
        if all(count >= STORIES_PER_CATEGORY for count in category_counts.values()):
            logger.info("Collected target number of stories for all categories")
            break

        story = fetch_story(story_id)
        
        if not validate_story(story):
            continue

        # Determine category
        story_category = get_category(story["title"])

        # Collect if category matches and we need more
        if story_category and category_counts[story_category] < STORIES_PER_CATEGORY:
            data = extract_story_data(story, story_category)
            collected_stories.append(data)
            category_counts[story_category] += 1
            logger.debug(f"Collected {story_category}: {story['title'][:50]}...")

        # Rate limiting
        time.sleep(REQUEST_DELAY)

        # Progress logging every 50 stories
        if (idx + 1) % 50 == 0:
            logger.info(f"Processed {idx + 1} stories. Current counts: {category_counts}")

    # Step 3: Save to JSON file
    if not os.path.exists("data"):
        os.makedirs("data")

    filename = f"data/trends_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"

    try:
        with open(filename, "w", encoding="utf-8") as f:
            json.dump({
                "metadata": {
                    "collected_at": datetime.now().isoformat(),
                    "total_stories": len(collected_stories),
                    "category_counts": category_counts
                },
                "stories": collected_stories
            }, f, indent=2, ensure_ascii=False)
        
        logger.info(f"✓ Collected {len(collected_stories)} stories. Saved to {filename}")
        logger.info(f"Category breakdown: {category_counts}")
    except IOError as e:
        logger.error(f"Failed to save data: {e}")
        return


if __name__ == "__main__":
    main()