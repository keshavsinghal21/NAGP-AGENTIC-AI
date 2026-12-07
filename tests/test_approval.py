import json
import tempfile
import unittest
from datetime import datetime as DateTime
from pathlib import Path
from unittest.mock import patch

from services import approval


class FixedDateTime(DateTime):
    @classmethod
    def now(cls):
        return cls(2026, 11, 29, 8, 0)


def write_json(path, value):
    path.write_text(json.dumps(value), encoding="utf-8")


class ApprovalTests(unittest.TestCase):
    def test_approved_booking_updates_status(self):
        with tempfile.TemporaryDirectory() as temporary_directory:
            folder = Path(temporary_directory)
            pending_file = folder / "pending.json"
            bookings_file = folder / "bookings.json"
            booking_requests_file = folder / "booking_requests.json"
            write_json(bookings_file, [{
                "guest_id": approval.LOGGED_IN_GUEST["guest_id"],
                "room": approval.LOGGED_IN_GUEST["room"],
                "check_in": "2026-11-27",
                "check_out": "2026-11-30",
                "status": "checked-in",
            }])

            with (
                patch.object(approval, "PENDING_FILE", pending_file),
                patch.object(approval, "BOOKINGS_FILE", bookings_file),
                patch.object(
                    approval,
                    "BOOKING_REQUESTS_FILE",
                    booking_requests_file,
                ),
            ):
                pending = approval.create_pending_action(
                    "booking",
                    {
                        "action": "check_out",
                        "requested_datetime": "2026-11-30 07:00",
                    },
                )
                result = approval.approve_pending_action(
                    pending["request"]["request_id"]
                )

            bookings = json.loads(bookings_file.read_text(encoding="utf-8"))
            self.assertTrue(result["success"])
            self.assertEqual(bookings[0]["status"], "checked-out")

    def test_approved_multi_item_order_updates_files_together(self):
        with tempfile.TemporaryDirectory() as temporary_directory:
            folder = Path(temporary_directory)
            pending_file = folder / "pending.json"
            menu_file = folder / "menu.json"
            orders_file = folder / "orders.json"
            hours_file = folder / "hours.json"

            write_json(menu_file, [
                {"name": "Veg Sandwich", "price": 80, "stock": 3},
                {"name": "Coffee", "price": 40, "stock": 4},
            ])
            write_json(orders_file, [])
            write_json(hours_file, {
                "breakfast": {
                    "opening_time": "07:00",
                    "closing_time": "10:30",
                },
            })

            with (
                patch.object(approval, "PENDING_FILE", pending_file),
                patch.object(approval, "MENU_FILE", menu_file),
                patch.object(approval, "ORDERS_FILE", orders_file),
                patch.object(approval, "KITCHEN_HOURS_FILE", hours_file),
                patch.object(approval, "datetime", FixedDateTime),
            ):
                pending = approval.create_pending_action(
                    "food_order",
                    {
                        "items": [
                            {"item_name": "Veg Sandwich", "quantity": 1},
                            {"item_name": "Coffee", "quantity": 1},
                        ],
                    },
                )
                result = approval.approve_pending_action(
                    pending["request"]["request_id"]
                )

            self.assertTrue(result["success"])
            orders = json.loads(orders_file.read_text(encoding="utf-8"))
            menu = json.loads(menu_file.read_text(encoding="utf-8"))
            self.assertEqual(len(orders), 2)
            self.assertEqual([item["stock"] for item in menu], [2, 3])


if __name__ == "__main__":
    unittest.main()