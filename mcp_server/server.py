import json
import sys
from datetime import datetime
from pathlib import Path

# Add the project root to Python's module search path.
PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from mcp.server.mcpserver import MCPServer

from config import (
    LOGGED_IN_GUEST,
    BOOKINGS_FILE,
    MENU_FILE,
    KITCHEN_HOURS_FILE,
    ORDERS_FILE,
    DATA_DIR,
)

from services.approval import (
    create_pending_action,
    approve_pending_action,
)
from services.rules import (
    booking_action_error,
    normalize_booking_action,
    normalize_requested_datetime,
    open_kitchen_period,
    prepare_order_items,
)


# Create the MCP server.
mcp = MCPServer("Sunrise Hostel MCP Server")

# This is the logged-in guest supplied by the application.
# The guest cannot change this by typing a different ID or room in chat.
GUEST_ID = LOGGED_IN_GUEST["guest_id"]
GUEST_ROOM = LOGGED_IN_GUEST["room"]

BOOKING_REQUESTS_FILE = Path(DATA_DIR) / "booking_requests.json"


def read_json(file_path):
    """Read data from a JSON file."""
    with open(file_path, "r", encoding="utf-8") as file:
        return json.load(file)


def write_json(file_path, data):
    """Save data to a JSON file."""
    with open(file_path, "w", encoding="utf-8") as file:
        json.dump(data, file, indent=4)


def get_logged_in_booking():
    """Find the booking belonging to the logged-in guest."""
    bookings = read_json(BOOKINGS_FILE)

    for booking in bookings:
        if (
            booking["guest_id"] == GUEST_ID
            and booking["room"] == GUEST_ROOM
        ):
            return booking

    return None


@mcp.tool()
def get_my_booking() -> dict:
    """
    View the booking of the currently logged-in guest.
    Does not allow searching for another guest or room.
    """
    booking = get_logged_in_booking()

    if booking is None:
        return {
            "success": False,
            "message": "No booking was found for your logged-in account."
        }

    return {
        "success": True,
        "guest_name": LOGGED_IN_GUEST["name"],
        "room": booking["room"],
        "check_in": booking["check_in"],
        "check_out": booking["check_out"],
        "status": booking["status"],
    }


@mcp.tool()
def perform_booking_action(
    action: str,
    requested_datetime: str
) -> dict:
    """
    Create a check-in or checkout request for the logged-in guest.
    The request remains pending until the guest approves it.
    """
    action = normalize_booking_action(action)
    requested_datetime = normalize_requested_datetime(requested_datetime)
    booking = get_logged_in_booking()

    if booking is None:
        return {
            "success": False,
            "message": "No booking was found for your logged-in account."
        }

    error = booking_action_error(booking, action, requested_datetime)
    if error:
        return {
            "success": False,
            "message": error,
        }

    pending_result = create_pending_action(
        "booking",
        {
            "action": action,
            "requested_datetime": requested_datetime,
        },
    )

    if not pending_result["success"]:
        return pending_result

    request_id = pending_result["request"]["request_id"]

    return approve_pending_action(request_id)    


@mcp.tool()
def get_kitchen_info() -> dict:
    """
    View the kitchen menu, item stock, allergens, opening hours,
    and whether the kitchen is currently open.
    """
    menu = read_json(MENU_FILE)
    kitchen_hours = read_json(KITCHEN_HOURS_FILE)

    now = datetime.now()
    current_time = now.strftime("%H:%M")

    open_period = open_kitchen_period(kitchen_hours, now)

    menu_items = []

    for item in menu:
        menu_items.append({
            "name": item["name"],
            "price": item["price"],
            "allergens": item["allergens"],
            "stock": item["stock"],
            "available": item["stock"] > 0,
        })

    return {
        "success": True,
        "kitchen_open": open_period is not None,
        "current_period": open_period,
        "current_time": current_time,
        "opening_hours": kitchen_hours,
        "menu": menu_items,
    }


@mcp.tool()
def place_order(items: list[dict]) -> dict:
    """
    Create one order with one or more items for the logged-in guest.
    The order remains pending until the guest approves it.
    """
    kitchen_hours = read_json(KITCHEN_HOURS_FILE)
    if open_kitchen_period(kitchen_hours, datetime.now()) is None:
        return {
            "success": False,
            "message": "The kitchen is closed right now, so I cannot place this order."
        }

    menu = read_json(MENU_FILE)
    prepared_items, error = prepare_order_items(menu, items)
    if error:
        return {
            "success": False,
            "message": error,
        }

    pending_result = create_pending_action(
        "food_order",
        {
            "items": prepared_items,
        },
    )

    if not pending_result["success"]:
        return pending_result

    request_id = pending_result["request"]["request_id"]

    return approve_pending_action(request_id)    


if __name__ == "__main__":
    # MCP uses standard input/output for communication.
    # Do not add print statements here because they can interfere
    # with the MCP communication channel.
    mcp.run(transport="stdio")