import json


def read_tool_result(response):
    """Turn the response of an MCP tool into a normal dict like {"success": ..., "message": ...}."""
    if not isinstance(response, dict):
        return {}

    # ADK puts approval and rejection messages in "error".
    if "error" in response:
        return {"success": False, "message": response["error"]}

    if "success" in response:
        return response

    try:
        text = response["content"][0]["text"]
    except (KeyError, IndexError, TypeError):
        return {}

    if response.get("isError"):
        return {"success": False, "message": text}

    try:
        return json.loads(text)
    except json.JSONDecodeError:
        return {}


def is_waiting_for_approval(result):
    return "requires confirmation" in str(result.get("message", ""))


def describe_result(tool_name, result):
    if not result.get("success"):
        message = result.get("message", "the tool did not return a result.")
        return f"Tool error ({tool_name}): {message}"

    details = result.get("request", {}).get("details", {})

    if tool_name == "place_order":
        items = ", ".join(
            f"{item['item_name']} x {item['quantity']}"
            for item in details.get("items", [])
        )
        return f"Your order was placed: {items}."

    action = details.get("action", "booking").replace("_", " ")
    return f"Your {action} was completed successfully."
