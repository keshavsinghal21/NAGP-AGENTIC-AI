
import json
import os

from config import (
    GUESTS_FILE,
    BOOKINGS_FILE,
    MENU_FILE,
    KITCHEN_HOURS_FILE,
    ORDERS_FILE
)


def read_json(file_path):
    with open(file_path, "r", encoding="utf-8") as file:
        return json.load(file)


def main():
    guests = read_json(GUESTS_FILE)
    bookings = read_json(BOOKINGS_FILE)
    menu = read_json(MENU_FILE)
    kitchen_hours = read_json(KITCHEN_HOURS_FILE)
    orders = read_json(ORDERS_FILE)

    print("Checking Sunrise Hostel data...\n")

    assert len(guests) == 5
    assert len(bookings) == 5
    assert len(menu) == 7

    assert any(
        booking["status"] == "checked-out"
        for booking in bookings
    )

    assert any(
        booking["status"] == "booked"
        for booking in bookings
    )

    assert any(
        item["stock"] == 0
        for item in menu
    )

    assert any(
        "peanuts" in item["allergens"]
        for item in menu
    )

    assert "breakfast" in kitchen_hours
    assert isinstance(orders, list)
    assert all(
        {"order_id", "guest_id", "room", "item_name", "quantity"}
        <= order.keys()
        for order in orders
    )

    print("Guests:", len(guests))
    print("Bookings:", len(bookings))
    print("Menu items:", len(menu))
    print("Kitchen hours: Available")
    print("Orders:", len(orders))

    print("\nAll data checks passed!")


if __name__ == "__main__":
    main()
