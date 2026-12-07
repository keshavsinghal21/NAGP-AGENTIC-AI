from datetime import datetime


def open_kitchen_period(kitchen_hours, now):
    current_time = now.strftime("%H:%M")

    for period, hours in kitchen_hours.items():
        if hours["opening_time"] <= current_time < hours["closing_time"]:
            return period

    return None


def normalize_booking_action(action):
    if not isinstance(action, str):
        return action
    compact = action.strip().lower().replace("-", "").replace("_", "").replace(" ", "")
    return {"checkin": "check_in", "checkout": "check_out"}.get(compact, action)


def normalize_requested_datetime(value):
    if not isinstance(value, str):
        return value
    try:
        parsed = datetime.fromisoformat(value.strip())
    except ValueError:
        return value
    return parsed.strftime("%Y-%m-%d %H:%M")


def booking_action_error(booking, action, requested_datetime):
    if action not in ("check_in", "check_out"):
        return "Invalid action. Choose check_in or check_out."

    try:
        requested = datetime.strptime(requested_datetime, "%Y-%m-%d %H:%M")
        check_in = datetime.strptime(booking["check_in"], "%Y-%m-%d")
        check_out = datetime.strptime(booking["check_out"], "%Y-%m-%d")
    except (TypeError, ValueError, KeyError):
        return "The booking dates or requested time are invalid."

    if action == "check_in":
        if booking["status"] != "booked":
            return "Check-in is only available for a booking that has not started."
        if not check_in.date() <= requested.date() < check_out.date():
            return "The requested check-in time is outside your booking dates."
    else:
        if booking["status"] == "checked-out":
            return "You have already checked out."
        if booking["status"] != "checked-in":
            return "You must be checked in before requesting checkout."
        if not check_in.date() <= requested.date() <= check_out.date():
            return "The requested checkout time is outside your booking dates."

    return None


def prepare_order_items(menu, items):
    if not isinstance(items, list) or not items:
        return None, "Tell me which menu items you would like to order."

    quantities = {}
    selected_items = {}

    for item in items:
        if not isinstance(item, dict):
            return None, "Each order item must include a name and quantity."

        item_name = item.get("item_name")
        quantity = item.get("quantity")

        if not isinstance(item_name, str) or not item_name.strip():
            return None, "Each order item must include a name."
        if isinstance(quantity, bool) or not isinstance(quantity, int) or quantity < 1:
            return None, "Quantity must be a whole number of at least 1."

        selected = next(
            (
                menu_item for menu_item in menu
                if menu_item["name"].casefold() == item_name.strip().casefold()
            ),
            None,
        )

        if selected is None:
            return None, f"{item_name} is not available on the menu."

        selected_items[selected["name"]] = selected
        quantities[selected["name"]] = quantities.get(selected["name"], 0) + quantity

    prepared = []

    for item_name, quantity in quantities.items():
        selected = selected_items[item_name]
        if selected["stock"] < quantity:
            return None, (
                f"Only {selected['stock']} {selected['name']} item(s) "
                "are in stock."
            )
        prepared.append({"item_name": selected["name"], "quantity": quantity})

    return prepared, None