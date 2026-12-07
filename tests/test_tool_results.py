import unittest

from services.tool_results import (
    describe_result,
    is_waiting_for_approval,
    read_tool_result,
)


def mcp_response(text, is_error=False):
    return {"content": [{"type": "text", "text": text}], "isError": is_error}


class ToolResultTests(unittest.TestCase):
    def test_reads_json_text_from_mcp_response(self):
        result = read_tool_result(mcp_response('{"success": false, "message": "Kitchen is closed."}'))
        self.assertEqual(result, {"success": False, "message": "Kitchen is closed."})

    def test_reads_mcp_error_text(self):
        result = read_tool_result(mcp_response("Connection refused", is_error=True))
        self.assertEqual(result, {"success": False, "message": "Connection refused"})

    def test_approval_message_is_not_an_error(self):
        result = read_tool_result({"error": "This tool call requires confirmation, please approve or reject."})
        self.assertTrue(is_waiting_for_approval(result))

    def test_failed_booking_shows_real_message(self):
        result = read_tool_result(mcp_response(
            '{"success": false, "message": "The requested checkout time is outside your booking dates."}'
        ))
        self.assertEqual(
            describe_result("perform_booking_action", result),
            "Tool error (perform_booking_action): The requested checkout time is outside your booking dates.",
        )

    def test_successful_order_lists_items(self):
        result = {
            "success": True,
            "request": {"details": {"items": [
                {"item_name": "Veg Sandwich", "quantity": 1},
                {"item_name": "Coffee", "quantity": 1},
            ]}},
        }
        self.assertEqual(
            describe_result("place_order", result),
            "Your order was placed: Veg Sandwich x 1, Coffee x 1.",
        )

    def test_missing_result_is_not_reported_as_success(self):
        self.assertIn("did not return a result", describe_result("place_order", read_tool_result({})))


if __name__ == "__main__":
    unittest.main()
