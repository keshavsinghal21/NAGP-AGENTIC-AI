
import sys
from pathlib import Path

from google.adk.agents import LlmAgent
from google.adk.tools.mcp_tool import McpToolset, StdioConnectionParams
from mcp import StdioServerParameters

from config import APPROVAL_REQUIRED, GEMINI_MODEL, LOGGED_IN_GUEST, BASE_DIR
from services.limits import (
    before_agent_callback,
    before_model_callback,
    before_tool_callback,
)

SERVER_FILE = Path(BASE_DIR) / "mcp_server" / "server.py"
BOOKING_READ_TOOLS = ["get_my_booking"]
BOOKING_ACTION_TOOLS = ["perform_booking_action"]


def create_booking_toolset(tool_names, require_confirmation=False):
    return McpToolset(
        connection_params=StdioConnectionParams(
            server_params=StdioServerParameters(
                command=sys.executable,
                args=[str(SERVER_FILE)],
            ),
            timeout=30,
        ),
        tool_filter=tool_names,
        require_confirmation=require_confirmation,
    )


# Read-only tool: does not require guest approval.
booking_read_toolset = create_booking_toolset(
    BOOKING_READ_TOOLS,
    require_confirmation=APPROVAL_REQUIRED["get_my_booking"],
)

# Action tool: ADK asks the guest for approval before execution.
booking_action_toolset = create_booking_toolset(
    BOOKING_ACTION_TOOLS,
    require_confirmation=APPROVAL_REQUIRED["perform_booking_action"],
)


booking_agent = LlmAgent(
    name="booking_specialist",
    model=GEMINI_MODEL,
    mode="single_turn",
    disallow_transfer_to_parent=True,
    disallow_transfer_to_peers=True,
    before_agent_callback=before_agent_callback,
    before_model_callback=before_model_callback,
    before_tool_callback=before_tool_callback,
    description=(
        "Handles guest booking enquiries, booking details, "
        "and check-in or checkout requests."
    ),
    instruction=f"""
You are the booking helper for Sunrise Hostel.

The logged-in guest is {LOGGED_IN_GUEST["name"]} in room {LOGGED_IN_GUEST["room"]}.

Rules:
- Only answer booking questions.
- Use get_my_booking to see the guest's booking. You can only see this guest's booking, never another room.
- Never ask for the guest id or room number.
- Use perform_booking_action only when you are clearly asked to check the guest in or out.
  If the guest only mentions their checkout, just read the booking and change nothing.
- For perform_booking_action, use action "check_in" or "check_out" and the time as YYYY-MM-DD HH:MM.
- The app asks the guest to approve this action, so do not ask for approval yourself.
- If the tool says the call was rejected, say the guest rejected it and nothing was changed.
- Only say the action is done if the tool says success. If it fails, give the reason from the tool.
- When you only read the booking, say what the booking shows. Don't say anything was confirmed or changed.
""",
    tools=[
        booking_read_toolset,
        booking_action_toolset,
    ],
)
