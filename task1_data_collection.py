# task1_data_collection.py

import requests
import time
import json
import os
from datetime import datetime

# Base URLs for HackerNews API
TOP_STORIES_URL = "https://hacker-news.firebaseio.com/v0/topstories.json"
ITEM_URL = "https://hacker-news.firebaseio.com/v0/item/{}.json"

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

# Function to determine category based on title
def get_category(title):
    title_lower = title.lower()
    for category, keywords in CATEGORIES.items():
        for keyword in keywords:
            if keyword in title_lower:
                return category
    return None  # ignore if no category matches


def main():
    # Step 1: Fetch top story IDs
    try:
        response = requests.get(TOP_STORIES_URL, headers=headers)
        response.raise_for_status()
        story_ids = response.json()[:500]  # first 500
    except Exception as e:
        print(f"Failed to fetch top stories: {e}")
        return

    collected_stories = []
    category_counts = {cat: 0 for cat in CATEGORIES}

    # Step 2: Loop through categories
    for category in CATEGORIES:
        print(f"Collecting {category} stories...")

        for story_id in story_ids:
            # Stop if we already have 25 stories for this category
            if category_counts[category] >= 25:
                break

            try:
                story_res = requests.get(ITEM_URL.format(story_id), headers=headers)
                story_res.raise_for_status()
                story = story_res.json()
            except Exception as e:
                print(f"Failed to fetch story {story_id}: {e}")
                continue

            # Skip invalid stories
            if not story or "title" not in story:
                continue

            # Determine category
            story_category = get_category(story["title"])

            if story_category == category:
                # Extract required fields
                data = {
                    "post_id": story.get("id"),
                    "title": story.get("title"),
                    "category": story_category,
                    "score": story.get("score", 0),
                    "num_comments": story.get("descendants", 0),
                    "author": story.get("by"),
                    "collected_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                }

                collected_stories.append(data)
                category_counts[category] += 1

        # Wait 2 seconds AFTER each category loop
        time.sleep(2)

    # Step 3: Save to JSON file
    if not os.path.exists("data"):
        os.makedirs("data")

    filename = f"data/trends_{datetime.now().strftime('%Y%m%d')}.json"

    with open(filename, "w", encoding="utf-8") as f:
        json.dump(collected_stories, f, indent=4)

    print(f"Collected {len(collected_stories)} stories. Saved to {filename}")


if __name__ == "__main__":
    main()
