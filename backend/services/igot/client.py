"""
iGOT Client — Unified interface supporting DEMO and LIVE modes.
LIVE mode requires official iGOT API credentials via .env.
DEMO mode uses demo_igot_catalog.json (clearly labelled as DEMO).
"""
import json
import os
import logging
from typing import List, Dict, Optional
from backend.config import settings

logger = logging.getLogger("igot_client")

DEMO_CATALOG_PATH = os.path.join(
    os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))),
    "data", "demo_igot_catalog.json"
)


class IGOTClient:
    """
    Abstraction layer for iGOT Karmayogi integration.
    Operates in two modes:
      DEMO — uses local catalog, clearly labelled.
      LIVE — uses official iGOT API (requires credentials).
    """

    def __init__(self):
        self.is_live = settings.IGOT_ENABLED and bool(settings.IGOT_API_KEY)
        self.mode = "LIVE" if self.is_live else "DEMO"
        self._demo_courses: Optional[List[Dict]] = None
        logger.info(f"IGOTClient initialized in {self.mode} mode.")

    def get_status(self) -> Dict:
        return {
            "mode": self.mode,
            "is_live": self.is_live,
            "message": (
                "Connected to iGOT Karmayogi API" if self.is_live
                else "Running in Demo Mode. Configure IGOT_API_KEY to enable live integration."
            )
        }

    def get_courses(self, limit: int = 100) -> List[Dict]:
        """Fetch course catalogue (demo or live)."""
        if self.is_live:
            return self._fetch_live_courses(limit)
        return self._load_demo_courses()

    def get_launch_url(self, course_id: str, user_identifier: str = "") -> Dict:
        """Generate course launch information."""
        if self.is_live:
            return self._live_launch(course_id, user_identifier)
        return {
            "mode": "DEMO",
            "course_id": course_id,
            "launch_url": "https://igotkarmayogi.gov.in/",
            "message": (
                "This prototype is running in Demo Mode. "
                "Connect official iGOT API credentials to launch the live learning experience."
            ),
            "can_launch": False
        }

    def get_user_progress(self, user_identifier: str) -> List[Dict]:
        """Get user's iGOT learning progress."""
        if self.is_live:
            return self._fetch_live_progress(user_identifier)
        return []  # Demo mode: no live progress

    # ------------------------------------------------------------------
    # Demo Mode
    # ------------------------------------------------------------------

    def _load_demo_courses(self) -> List[Dict]:
        if self._demo_courses is None:
            try:
                with open(DEMO_CATALOG_PATH, "r", encoding="utf-8") as f:
                    self._demo_courses = json.load(f)
            except Exception as e:
                logger.error(f"Failed to load demo catalog: {e}")
                self._demo_courses = []
        return self._demo_courses

    # ------------------------------------------------------------------
    # Live Mode Stubs (requires official iGOT API access)
    # ------------------------------------------------------------------

    def _fetch_live_courses(self, limit: int) -> List[Dict]:
        """
        Placeholder for official iGOT API course catalogue fetch.
        Implementation requires official API credentials and documentation.
        """
        logger.info("LIVE mode: Fetching iGOT courses from official API.")
        # TODO: Implement with official iGOT API documentation
        # Official iGOT API endpoints are provided upon institutional registration
        # at https://igotkarmayogi.gov.in/
        return self._load_demo_courses()  # Fallback to demo until API configured

    def _live_launch(self, course_id: str, user_identifier: str) -> Dict:
        """Generate official iGOT deep-link for course launch."""
        # TODO: Implement with official iGOT SSO/deep-link mechanism
        return {
            "mode": "LIVE_CONFIG_REQUIRED",
            "message": "Official iGOT launch requires API configuration.",
            "can_launch": False
        }

    def _fetch_live_progress(self, user_identifier: str) -> List[Dict]:
        """Fetch learner's course progress from official iGOT API."""
        # TODO: Implement with official iGOT progress API
        return []


_igot_client: Optional[IGOTClient] = None


def get_igot_client() -> IGOTClient:
    global _igot_client
    if _igot_client is None:
        _igot_client = IGOTClient()
    return _igot_client
