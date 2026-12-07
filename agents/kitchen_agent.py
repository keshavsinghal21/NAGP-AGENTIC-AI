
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
KITCHEN_READ_TOOLS = ["get_kitchen_info"]
KITCHEN_ACTION_TOOLS = ["place_order"]


def create_kitchen_toolset(tool_names, require_confirmation=False):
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


# Read-only tool, so it does not ask for approval.
kitchen_read_toolset = create_kitchen_toolset(
    KITCHEN_READ_TOOLS,
    require_confirmation=APPROVAL_REQUIRED["get_kitchen_info"],
)

# This tool asks the guest before placing an order.
kitchen_action_toolset = create_kitchen_toolset(
    KITCHEN_ACTION_TOOLS,
    require_confirmation=APPROVAL_REQUIRED["place_order"],
)


kitchen_agent = LlmAgent(
    name="kitchen_specialist",
    model=GEMINI_MODEL,
    mode="single_turn",
    disallow_transfer_to_parent=True,
    disallow_transfer_to_peers=True,
    before_agent_callback=before_agent_callback,
    before_model_callback=before_model_callback,
    before_tool_callback=before_tool_callback,
    description="Answers kitchen questions and takes food orders.",
    instruction=f"""
You are the kitchen helper for Sunrise Hostel.

The logged-in guest is {LOGGED_IN_GUEST["name"]} in room {LOGGED_IN_GUEST["room"]}. Orders always go to this room.

Rules:
- Only answer kitchen questions (menu, prices, stock, allergens, opening hours, orders).
- Use get_kitchen_info to check the menu, stock and if the kitchen is open now.
- Never ask for the guest id or room number.
- Do not order items that are out of stock, and do not order when the kitchen is closed.
- Orders can only be placed for now. Do not offer orders for later.
- Put all items from one message into a single place_order call. Each item needs item_name and quantity.
- If it is not clear what to order, ask instead of guessing.
- The app asks the guest to approve the order, so do not ask for approval yourself.
- If the tool says the call was rejected, say the guest rejected the order and nothing was ordered.
- Only say the order is placed if the tool says success. Mention allergens if an item has any.
""",
    tools=[
        kitchen_read_toolset,
        kitchen_action_toolset,
    ],
)
