"""Configuration for the LinkedIn Flyer Agent."""

import os
from dataclasses import dataclass, field


@dataclass
class LinkedInConfig:
    """LinkedIn API configuration. Set via environment variables or .env file."""

    client_id: str = field(default_factory=lambda: os.getenv("LINKEDIN_CLIENT_ID", ""))
    client_secret: str = field(
        default_factory=lambda: os.getenv("LINKEDIN_CLIENT_SECRET", "")
    )
    access_token: str = field(
        default_factory=lambda: os.getenv("LINKEDIN_ACCESS_TOKEN", "")
    )
    redirect_uri: str = field(
        default_factory=lambda: os.getenv(
            "LINKEDIN_REDIRECT_URI", "http://localhost:8080/callback"
        )
    )

    def validate(self) -> list[str]:
        errors = []
        if not self.access_token:
            if not self.client_id:
                errors.append("LINKEDIN_CLIENT_ID is required")
            if not self.client_secret:
                errors.append("LINKEDIN_CLIENT_SECRET is required")
        return errors


# --- Flyer content ---

FLYER_IMAGE_PATH = os.getenv(
    "FLYER_IMAGE_PATH",
    os.path.join(os.path.dirname(__file__), "..", "assets", "gridhack2026_flyer.png"),
)

EVENT_POST_TEXT = """GridHack 2026 - AI-Augmented Audit Competition

The Planet We Inherit, in partnership with Citizens for Climate Action, presents GridHack 2026!

Student teams compete to produce the most accurate AI-augmented building energy audit. A DHCO-Qualified Auditor's sealed findings are revealed live at the finale.

What is GridHack?
GridHack is a live audit competition where teams get a real building's energy data package and AI-augmented tools to build a BEPS compliance analysis, retrofit roadmap, and grant narrative. At the end, we open the sealed professional auditor's findings and compare them to yours.

Prize: The winning team earns paid fellowship positions in the Responsible AI Lighthouse Fellowship, worth up to $10,000 per person (up to $40,000 total for the winning team).

Date: April 24, 2026 | 12:00 - 5:00 PM
Location: bwtech SOUTH - Seminar Room
Duration: 3-hour live competition block

Every team is welcome to apply!

Register: https://luma.com/ym6184g

#GridHack2026 #AIAudit #BuildingEnergy #ClimateAction #BEPS #EnergyEfficiency #ResponsibleAI #CleanEnergy #Sustainability #GreenBuildings"""


# Target LinkedIn group categories and example group IDs.
# Replace these with real group IDs from your LinkedIn account.
TARGET_GROUPS = {
    "climate": [
        {"name": "Climate Change & Sustainability Professionals", "id": ""},
        {"name": "Climate Action Network", "id": ""},
        {"name": "Global Climate Change", "id": ""},
        {"name": "Climate Reality", "id": ""},
        {"name": "Sustainability Professionals", "id": ""},
    ],
    "energy": [
        {"name": "Energy Efficiency & Renewable Energy", "id": ""},
        {"name": "Clean Energy Professionals", "id": ""},
        {"name": "Building Energy Efficiency", "id": ""},
        {"name": "Smart Grid & Energy Storage", "id": ""},
        {"name": "Energy Auditors Network", "id": ""},
    ],
    "ai": [
        {"name": "Artificial Intelligence & Deep Learning", "id": ""},
        {"name": "AI for Good", "id": ""},
        {"name": "Responsible AI", "id": ""},
        {"name": "Machine Learning & AI", "id": ""},
        {"name": "AI in Energy & Climate", "id": ""},
    ],
}

# Keywords to search for relevant LinkedIn groups
GROUP_SEARCH_KEYWORDS = {
    "climate": [
        "climate change",
        "climate action",
        "sustainability",
        "climate policy",
        "environmental sustainability",
    ],
    "energy": [
        "energy efficiency",
        "building energy",
        "clean energy",
        "renewable energy",
        "energy audit",
        "BEPS",
        "green buildings",
    ],
    "ai": [
        "artificial intelligence",
        "AI for good",
        "responsible AI",
        "machine learning sustainability",
        "AI climate",
    ],
}
