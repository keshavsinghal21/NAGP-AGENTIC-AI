
import json
from datetime import datetime
from pathlib import Path
from uuid import uuid4

from config import (
    LOGGED_IN_GUEST,
    BOOKINGS_FILE,
    MENU_FILE,
    KITCHEN_HOURS_FILE,
    ORDERS_FILE,
    DATA_DIR,
)
from services.rules import (
    booking_action_error,
    open_kitchen_period,
    prepare_order_items,
)

PENDING_FILE = Path(DATA_DIR) / "pending_actions.json"
BOOKING_REQUESTS_FILE = Path(DATA_DIR) / "booking_requests.json"


def read_json(file_path):
    with open(file_path, "r", encoding="utf-8") as file:
        return json.load(file)


def write_json(file_path, data):
    with open(file_path, "w", encoding="utf-8") as file:
        json.dump(data, file, indent=4)


def create_pending_action(action_type, details):
    """Create a pending request. This function does not execute it."""
    if PENDING_FILE.exists():
        pending_actions = read_json(PENDING_FILE)
    else:
        pending_actions = []

    request = {
        "request_id": "REQ-" + uuid4().hex[:8].upper(),
        "guest_id": LOGGED_IN_GUEST["guest_id"],
        "room": LOGGED_IN_GUEST["room"],
        "action_type": action_type,
        "details": details,
        "status": "pending",
        "created_at": datetime.now().isoformat(timespec="seconds"),
    }

    pending_actions.append(request)
    write_json(PENDING_FILE, pending_actions)

    return {
        "success": True,
        "approval_required": True,
        "message": "Guest approval is required before this action can be executed.",
        "request": request,
    }


def approve_pending_action(request_id):
    """Execute a pending action after the application receives guest approval."""
    pending_actions = read_json(PENDING_FILE)

    request = next(
        (
            item for item in pending_actions
            if item["request_id"] == request_id
        ),
        None,
    )

    if request is None:
        return {"success": False, "message": "Approval request not found."}

    if request["status"] != "pending":
        return {
            "success": False,
            "message": f"This request is already {request['status']}.",
        }

    # Never allow a request to act on a different guest or room.
    if (
        request["guest_id"] != LOGGED_IN_GUEST["guest_id"]
        or request["room"] != LOGGED_IN_GUEST["room"]
    ):
        return {"success": False, "message": "Guest context validation failed."}

    if request["action_type"] == "booking":
        details = request["details"]
        bookings = read_json(BOOKINGS_FILE)
        booking = next(
            (
                item for item in bookings
                if item["guest_id"] == request["guest_id"]
                and item["room"] == request["room"]
            ),
            None,
        )

        if booking is None:
            return {"success": False, "message": "No booking was found for this guest."}

        error = booking_action_error(
            booking,
            details["action"],
            details["requested_datetime"],
        )
        if error:
            return {"success": False, "message": error}

        booking["status"] = (
            "checked-in" if details["action"] == "check_in" else "checked-out"
        )
        write_json(BOOKINGS_FILE, bookings)

        if BOOKING_REQUESTS_FILE.exists():
            booking_requests = read_json(BOOKING_REQUESTS_FILE)
        else:
            booking_requests = []

        booking_requests.append({
            "request_id": request["request_id"],
            "guest_id": request["guest_id"],
            "room": request["room"],
            "action": details["action"],
            "requested_datetime": details["requested_datetime"],
            "status": "approved",
        })

        write_json(BOOKING_REQUESTS_FILE, booking_requests)

    elif request["action_type"] == "food_order":
        kitchen_hours = read_json(KITCHEN_HOURS_FILE)
        if open_kitchen_period(kitchen_hours, datetime.now()) is None:
            return {
                "success": False,
                "message": "The kitchen is closed right now, so the order was not placed.",
            }

        menu = read_json(MENU_FILE)
        orders = read_json(ORDERS_FILE)
        details = request["details"]
        requested_items = details.get("items")
        if requested_items is None:
            requested_items = [{
                "item_name": details.get("item_name"),
                "quantity": details.get("quantity"),
            }]

        prepared_items, error = prepare_order_items(menu, requested_items)
        if error:
            return {"success": False, "message": error}

        created_at = datetime.now().isoformat(timespec="seconds")
        for item in prepared_items:
            selected_item = next(
                menu_item for menu_item in menu
                if menu_item["name"] == item["item_name"]
            )
            quantity = item["quantity"]
            orders.append({
                "order_id": f"ORD{len(orders) + 1:03d}",
                "guest_id": request["guest_id"],
                "room": request["room"],
                "item_name": selected_item["name"],
                "quantity": quantity,
                "unit_price": selected_item["price"],
                "total_price": selected_item["price"] * quantity,
                "status": "placed",
                "created_at": created_at,
            })
            selected_item["stock"] -= quantity

        write_json(ORDERS_FILE, orders)
        write_json(MENU_FILE, menu)

    else:
        return {"success": False, "message": "Unknown action type."}

    request["status"] = "approved"
    request["approved_at"] = datetime.now().isoformat(timespec="seconds")
    write_json(PENDING_FILE, pending_actions)

    return {
        "success": True,
        "message": "The guest approved the request. The action was executed.",
        "request": request,
    }


def reject_pending_action(request_id):
    """Reject a pending request without executing it."""
    pending_actions = read_json(PENDING_FILE)

    request = next(
        (
            item for item in pending_actions
            if item["request_id"] == request_id
        ),
        None,
    )

    if request is None:
        return {"success": False, "message": "Approval request not found."}

    if request["status"] != "pending":
        return {
            "success": False,
            "message": f"This request is already {request['status']}.",
        }

    if (
        request["guest_id"] != LOGGED_IN_GUEST["guest_id"]
        or request["room"] != LOGGED_IN_GUEST["room"]
    ):
        return {"success": False, "message": "Guest context validation failed."}

    request["status"] = "rejected"
    request["rejected_at"] = datetime.now().isoformat(timespec="seconds")
    write_json(PENDING_FILE, pending_actions)

    return {
        "success": True,
        "message": "The request was rejected. No action was executed.",
        "request": request,
    }
