from google.adk.models.llm_response import LlmResponse
from google.genai import types

from config import AGENT_LIMITS, APPROVAL_REQUIRED, TOOL_LIMITS

# counts[(invocation_id, name)] = how many times it ran in this request
counts = {}


def add_count(invocation_id, name):
    key = (invocation_id, name)
    counts[key] = counts.get(key, 0) + 1
    return counts[key]


def clear_request_counts(invocation_id):
    for key in list(counts):
        if key[0] == invocation_id:
            del counts[key]


def stop_message(text):
    return types.Content(role="model", parts=[types.Part.from_text(text=text)])


def before_model_callback(context, request):
    """Stops an agent when it has used all its model calls for this request."""
    name = "orchestrator" if context.agent_name == "hostel_orchestrator" else context.agent_name
    limit = AGENT_LIMITS.get(name)

    if limit and add_count(context.invocation_id, "model:" + name) > limit:
        return LlmResponse(
            content=stop_message(f"The {name.replace('_', ' ')} model-call limit was reached."),
            turn_complete=True,
        )
    return None


def before_agent_callback(context):
    """Stops a specialist when the orchestrator has called it too many times."""
    limit = TOOL_LIMITS.get(context.agent_name)
    if not limit:
        return None

    # Count the orchestrator's calls to this specialist. Resuming after an approval
    # runs the specialist again without a new call, so it must not count twice.
    call_ids = set()
    for event in context.session.events:
        if event.invocation_id == context.invocation_id and event.content:
            for part in event.content.parts or []:
                if part.function_call and part.function_call.name == context.agent_name:
                    call_ids.add(part.function_call.id)

    if len(call_ids) > limit:
        return stop_message(
            f"The {context.agent_name.replace('_', ' ')} call limit was reached for this request."
        )
    return None


def before_tool_callback(tool, arguments, context):
    """Stops an MCP tool when it has run too many times in this request."""
    limit = TOOL_LIMITS.get(tool.name)
    if not limit:
        return None

    # The first call of an approval tool only asks for approval, so it is not counted.
    if APPROVAL_REQUIRED.get(tool.name) and context.tool_confirmation is None:
        return None

    if add_count(context.invocation_id, "tool:" + tool.name) > limit:
        return {"success": False, "message": f"The {tool.name} call limit was reached for this request."}
    return None
