
import os
from dotenv import load_dotenv


load_dotenv()

GOOGLE_API_KEY = os.getenv("GOOGLE_API_KEY")
GEMINI_MODEL = os.getenv("GEMINI_MODEL", "gemini-2.5-flash")

# guest info.
LOGGED_IN_GUEST = {
    "guest_id": "G003",
    "name": "Rahul",
    "room": "305"
}

APPROVAL_REQUIRED = {
    "get_my_booking": False,
    "perform_booking_action": True,
    "get_kitchen_info": False,
    "place_order": True
}

# Model call limit
AGENT_LIMITS = {
    "orchestrator": 5,
    "booking_specialist": 3,
    "kitchen_specialist": 3
}

# Tool call limit
TOOL_LIMITS = {
    "booking_specialist": 1,
    "kitchen_specialist": 1,
    "get_my_booking": 2,
    "perform_booking_action": 1,
    "get_kitchen_info": 2,
    "place_order": 1
}


BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.path.join(BASE_DIR, "data")

GUESTS_FILE = os.path.join(DATA_DIR, "guests.json")
BOOKINGS_FILE = os.path.join(DATA_DIR, "bookings.json")
MENU_FILE = os.path.join(DATA_DIR, "menu.json")
KITCHEN_HOURS_FILE = os.path.join(DATA_DIR, "kitchen_hours.json")
ORDERS_FILE = os.path.join(DATA_DIR, "orders.json")


def check_configuration():
    if not GOOGLE_API_KEY:
        raise ValueError(
            "Google API key is missing. Please add GOOGLE_API_KEY "
            "to your .env file."
        )
