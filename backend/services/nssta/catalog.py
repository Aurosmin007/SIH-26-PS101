# NSSTA Catalog Service
import json, os, logging
from typing import List, Dict

logger = logging.getLogger("nssta")
CATALOG_PATH = os.path.join(
    os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))),
    "data", "nssta_catalog.json"
)

def get_nssta_catalog() -> List[Dict]:
    try:
        with open(CATALOG_PATH) as f:
            return json.load(f)
    except Exception as e:
        logger.error(f"Failed to load NSSTA catalog: {e}")
        return []

def get_recommendations_for_gaps(gaps: List[Dict], role_name: str = "", top_n: int = 4) -> List[Dict]:
    catalog = get_nssta_catalog()
    scored = []
    for prog in catalog:
        score = 0.0
        for gap in gaps[:5]:
            if gap["competency_name"] in prog.get("competency_tags", []):
                score += gap["gap"] / 100.0
            if role_name and role_name in prog.get("target_roles", []):
                score += 0.3
        if score > 0:
            scored.append({"programme": prog, "score": min(1.0, round(score, 3))})
    scored.sort(key=lambda x: -x["score"])
    return scored[:top_n]
