import inspect
import unittest
from datetime import datetime

from agents.booking_agent import booking_action_toolset, booking_read_toolset
from agents.kitchen_agent import kitchen_action_toolset, kitchen_read_toolset
from config import APPROVAL_REQUIRED, LOGGED_IN_GUEST
from mcp_server.server import get_my_booking
from services.rules import (
    booking_action_error,
    normalize_booking_action,
    normalize_requested_datetime,
    open_kitchen_period,
    prepare_order_items,
)


class AssignmentRuleTests(unittest.TestCase):
    def test_specialists_have_separate_mcp_tool_allow_lists(self):
        booking_tools = set(
            booking_read_toolset.tool_filter + booking_action_toolset.tool_filter
        )
        kitchen_tools = set(
            kitchen_read_toolset.tool_filter + kitchen_action_toolset.tool_filter
        )

        self.assertTrue(booking_tools.isdisjoint(kitchen_tools))
        self.assertEqual(
            booking_tools,
            {"get_my_booking", "perform_booking_action"},
        )
        self.assertEqual(
            kitchen_tools,
            {"get_kitchen_info", "place_order"},
        )
        self.assertEqual(
            booking_action_toolset._require_confirmation,
            APPROVAL_REQUIRED["perform_booking_action"],
        )
        self.assertEqual(
            kitchen_action_toolset._require_confirmation,
            APPROVAL_REQUIRED["place_order"],
        )

    def test_booking_tool_cannot_be_given_another_room(self):
        self.assertEqual(list(inspect.signature(get_my_booking).parameters), [])
        result = get_my_booking()

        self.assertTrue(result["success"])
        self.assertEqual(result["room"], LOGGED_IN_GUEST["room"])

    def test_booking_action_must_match_status_and_dates(self):
        booking = {
            "check_in": "2026-11-27",
            "check_out": "2026-11-30",
            "status": "checked-in",
        }

        self.assertIsNotNone(
            booking_action_error(booking, "check_in", "2026-11-29 09:00")
        )
        self.assertIsNone(
            booking_action_error(booking, "check_out", "2026-11-30 07:00")
        )
        self.assertIsNotNone(
            booking_action_error(booking, "check_out", "2026-12-01 07:00")
        )

    def test_booking_inputs_are_normalised(self):
        self.assertEqual(normalize_booking_action("checkout"), "check_out")
        self.assertEqual(normalize_booking_action("Check-In"), "check_in")
        self.assertEqual(normalize_booking_action("cancel"), "cancel")
        self.assertEqual(
            normalize_requested_datetime("2026-11-30 07:00:00"),
            "2026-11-30 07:00",
        )
        self.assertEqual(
            normalize_requested_datetime("2026-11-30T19:30"),
            "2026-11-30 19:30",
        )

    def test_closed_kitchen_period_is_not_open(self):
        hours = {
            "breakfast": {
                "opening_time": "07:00",
                "closing_time": "10:30",
            },
            "lunch": {
                "opening_time": "12:00",
                "closing_time": "15:00",
            },
        }

        self.assertEqual(
            open_kitchen_period(hours, datetime(2026, 11, 29, 8, 0)),
            "breakfast",
        )
        self.assertIsNone(
            open_kitchen_period(hours, datetime(2026, 11, 29, 11, 0))
        )

    def test_multiple_order_items_are_checked_together(self):
        menu = [
            {"name": "Veg Sandwich", "stock": 2},
            {"name": "Coffee", "stock": 2},
            {"name": "Fresh Juice", "stock": 0},
        ]

        prepared, error = prepare_order_items(
            menu,
            [
                {"item_name": "veg sandwich", "quantity": 1},
                {"item_name": "Coffee", "quantity": 1},
            ],
        )
        self.assertIsNone(error)
        self.assertEqual(len(prepared), 2)

        prepared, error = prepare_order_items(
            menu,
            [{"item_name": "Fresh Juice", "quantity": 1}],
        )
        self.assertIsNone(prepared)
        self.assertIn("in stock", error)


if __name__ == "__main__":
    unittest.main()