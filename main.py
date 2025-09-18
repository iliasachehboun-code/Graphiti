import asyncio
import json
import logging
import os
from datetime import datetime, timedelta, timezone

from graphiti_core import Graphiti
from graphiti_core.nodes import EpisodeType
from dotenv import load_dotenv
load_dotenv()


logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
)
logger = logging.getLogger(__name__)

NEO4J_URI      = os.environ.get("NEO4J_URI", "bolt://localhost:7687")
NEO4J_USER     = os.environ.get("NEO4J_USER", "neo4j")
NEO4J_PASSWORD = os.environ.get("NEO4J_PASSWORD", None)

if not NEO4J_URI or not NEO4J_USER or not NEO4J_PASSWORD:
    raise ValueError("❗️ You must set NEO4J_URI, NEO4J_USER, and NEO4J_PASSWORD")

def iso_timestamp_days_ago(days: int) -> str:
    return (datetime.now(timezone.utc) - timedelta(days=days)).isoformat()

def create_sample_episodes():
    episodes = []

    content_a1 = {
        "user": "john_doe",
        "activity_id": "activity_a1",
        "activity_type": "running",
        "distance_km": 6,
        "duration_min": 35,
        "timestamp": iso_timestamp_days_ago(7),
    }
    episodes.append({
        "name": "Fitness Event A1",
        "body": json.dumps(content_a1),
        "type": EpisodeType.json,
        "description": "7 days ago: John ran 6 km",
    })

    content_a2 = {
        "user": "john_doe",
        "activity_id": "activity_a2",
        "activity_type": "cycling",
        "distance_km": 20,
        "duration_min": 60,
        "timestamp": iso_timestamp_days_ago(3),
    }
    episodes.append({
        "name": "Fitness Event A2",
        "body": json.dumps(content_a2),
        "type": EpisodeType.json,
        "description": "3 days ago: John cycled 20 km",
    })

    content_a3 = {
        "user": "john_doe",
        "activity_id": "activity_a3",
        "activity_type": "running",
        "distance_km": 4,
        "duration_min": 25,
        "timestamp": iso_timestamp_days_ago(2),
    }
    episodes.append({
        "name": "Fitness Event A3",
        "body": json.dumps(content_a3),
        "type": EpisodeType.json,
        "description": "2 days ago: John ran 4 km",
    })

    return episodes

async def query_recent_activities(graphiti: Graphiti, user: str, days: int):
    since_time = iso_timestamp_days_ago(days)
    query_text = f"{user} activity since {since_time}"
    logger.info(f"🔍 Querying recent activities: \"{query_text}\"")
    results = await graphiti.search(query=query_text)
    return results

async def query_running_over_distance(graphiti: Graphiti, user: str, min_distance: float, days: int):
    since_time = iso_timestamp_days_ago(days)
    query_text = f"{user} running distance > {min_distance} since {since_time}"
    logger.info(f"🔍 Querying running > {min_distance} km: \"{query_text}\"")
    results = await graphiti.search(query=query_text)
    return results

async def query_monthly_progress(graphiti: Graphiti, user: str):
    since_time = iso_timestamp_days_ago(30)
    query_text = f"{user} activity since {since_time}"
    logger.info(f"🔍 Querying monthly progress: \"{query_text}\"")
    results = await graphiti.search(query=query_text)
    return results

async def main():

    graphiti = Graphiti(NEO4J_URI, NEO4J_USER, NEO4J_PASSWORD)

    try:
    
        await graphiti.build_indices_and_constraints()
        logger.info("✔ Indices and constraints built.")

        sample_episodes = create_sample_episodes()
        for ep in sample_episodes:
            await graphiti.add_episode(
                name=ep["name"],
                episode_body=ep["body"],
                source=ep["type"],
                source_description=ep["description"],
                reference_time=datetime.now(timezone.utc),
            )
            logger.info(f"✔ Added episode: {ep['name']}")

        
        recent_results = await query_recent_activities(graphiti, "john_doe", days=5)
        print("\n--- Activities in the last 5 days ---")
        for r in recent_results:
            print(f"• UUID: {r.uuid} | Fact: {r.fact} | Time: {r.valid_at or r.ingested_at}")

        
        running_results = await query_running_over_distance(graphiti, "john_doe", min_distance=5, days=7)
        print("\n--- Running > 5 km in the last 7 days ---")
        for r in running_results:
            print(f"• UUID: {r.uuid} | Fact: {r.fact} | Time: {r.valid_at or r.ingested_at}")

 
        monthly_results = await query_monthly_progress(graphiti, "john_doe")
        print("\n--- Activities in the last 30 days ---")
        for r in monthly_results:
            print(f"• UUID: {r.uuid} | Fact: {r.fact} | Time: {r.valid_at or r.ingested_at}")

    finally:
        await graphiti.close()
        logger.info("✔ Graphiti connection closed.")


if __name__ == "__main__":
    asyncio.run(main())
