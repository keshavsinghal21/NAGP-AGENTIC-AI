import unittest
from types import SimpleNamespace
from unittest.mock import patch

from services.limits import (
    before_agent_callback,
    before_model_callback,
    before_tool_callback,
    clear_request_counts,
)


class LimitTests(unittest.TestCase):
    def tearDown(self):
        clear_request_counts("limit-test")

    def _delegation_context(self, agent_name, *call_ids):
        events = [
            SimpleNamespace(
                invocation_id="limit-test",
                content=SimpleNamespace(parts=[
                    SimpleNamespace(function_call=SimpleNamespace(
                        name=agent_name,
                        id=call_id,
                    )),
                ]),
            )
            for call_id in call_ids
        ]
        return SimpleNamespace(
            agent_name=agent_name,
            invocation_id="limit-test",
            session=SimpleNamespace(events=events),
        )

    def test_model_limit_stops_agent_with_message(self):
        context = SimpleNamespace(
            agent_name="hostel_orchestrator",
            invocation_id="limit-test",
        )

        with patch("services.limits.AGENT_LIMITS", {"orchestrator": 1}):
            self.assertIsNone(before_model_callback(context, None))
            response = before_model_callback(context, None)

        self.assertIn("model-call limit", response.content.parts[0].text)

    def test_tool_limit_stops_tool_with_message(self):
        context = SimpleNamespace(invocation_id="limit-test")
        tool = SimpleNamespace(name="place_order")

        with (
            patch("services.limits.TOOL_LIMITS", {"place_order": 1}),
            patch("services.limits.APPROVAL_REQUIRED", {"place_order": False}),
        ):
            self.assertIsNone(before_tool_callback(tool, {}, context))
            response = before_tool_callback(tool, {}, context)

        self.assertFalse(response["success"])
        self.assertIn("call limit", response["message"])

    def test_specialist_limit_stops_extra_delegation(self):
        with patch(
            "services.limits.TOOL_LIMITS",
            {"booking_specialist": 1},
        ):
            first = self._delegation_context("booking_specialist", "call-1")
            self.assertIsNone(before_agent_callback(first))

            second = self._delegation_context(
                "booking_specialist", "call-1", "call-2"
            )
            response = before_agent_callback(second)

        self.assertIn("call limit", response.parts[0].text)

    def test_resuming_specialist_does_not_count_as_new_delegation(self):
        context = self._delegation_context("kitchen_specialist", "call-1")

        with patch(
            "services.limits.TOOL_LIMITS",
            {"kitchen_specialist": 1},
        ):
            self.assertIsNone(before_agent_callback(context))
            self.assertIsNone(before_agent_callback(context))

    def test_approval_gate_does_not_consume_action_tool_limit(self):
        context = SimpleNamespace(
            invocation_id="limit-test",
            tool_confirmation=None,
        )
        tool = SimpleNamespace(name="place_order")

        with (
            patch("services.limits.APPROVAL_REQUIRED", {"place_order": True}),
            patch("services.limits.TOOL_LIMITS", {"place_order": 1}),
        ):
            self.assertIsNone(before_tool_callback(tool, {}, context))
            context.tool_confirmation = SimpleNamespace(confirmed=True)
            self.assertIsNone(before_tool_callback(tool, {}, context))
            response = before_tool_callback(tool, {}, context)

        self.assertFalse(response["success"])
        self.assertIn("call limit", response["message"])


if __name__ == "__main__":
    unittest.main()