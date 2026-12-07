import asyncio
import threading
from uuid import uuid4

import streamlit as st
from google.genai import types

from chat import CONFIRMATION_FUNCTION, USER_ID, create_session, runner
from config import LOGGED_IN_GUEST
from services.limits import clear_request_counts
from services.tool_results import describe_result, is_waiting_for_approval, read_tool_result

ACTION_TOOLS = ["place_order", "perform_booking_action"]


@st.cache_resource
def get_loop():
    loop = asyncio.new_event_loop()
    threading.Thread(target=loop.run_forever, daemon=True).start()
    return loop


def run_async(coroutine):
    future = asyncio.run_coroutine_threadsafe(coroutine, get_loop())
    return future.result(timeout=180)


def run_agent(message, invocation_id=None):
    if isinstance(message, str):
        message = types.Content(role="user", parts=[types.Part.from_text(text=message)])

    texts = []
    errors = []
    tool_results = []
    approval = None
    session_id = st.session_state.session_id

    async def read_events():
        nonlocal approval, invocation_id
        async for event in runner.run_async(
            user_id=USER_ID,
            session_id=session_id,
            invocation_id=invocation_id,
            new_message=message,
        ):
            invocation_id = event.invocation_id or invocation_id

            if event.error_message:
                errors.append(f"Model error: {event.error_code} {event.error_message}")

            if not event.content or not event.content.parts:
                continue

            for part in event.content.parts:
                if part.function_response and part.function_response.name in ACTION_TOOLS:
                    result = read_tool_result(part.function_response.response)
                    if not is_waiting_for_approval(result):
                        tool_results.append((part.function_response.name, result))

                if part.function_call and part.function_call.name == CONFIRMATION_FUNCTION:
                    approval = {
                        "call_id": part.function_call.id,
                        "tool_call": part.function_call.args["originalFunctionCall"],
                        "invocation_id": event.invocation_id,
                    }
                elif part.text and event.is_final_response() and event.author == "hostel_orchestrator":
                    texts.append(part.text)

    run_async(read_events())

    # After approval the model sometimes asks again; the real tool result is more important.
    if approval and not tool_results:
        return {"approval": approval}

    clear_request_counts(invocation_id)

    if tool_results:
        tool_name, result = tool_results[-1]
        return {"text": describe_result(tool_name, result), "error": not result.get("success")}
    if errors:
        return {"text": "\n".join(errors), "error": True}
    return {"text": "\n".join(texts), "error": False}


def add_message(text, error=False):
    st.session_state.messages.append({"role": "assistant", "content": text, "error": error})


def send_message(text):
    st.session_state.messages.append({"role": "user", "content": text})
    with st.spinner("Checking..."):
        try:
            result = run_agent(text)
        except Exception as error:
            add_message(f"{type(error).__name__}: {error}", error=True)
            return

    if "approval" in result:
        st.session_state.approval = result["approval"]
    else:
        add_message(result["text"] or "No reply from the concierge.", result["error"] or not result["text"])


def decide(approved):
    approval = st.session_state.approval
    st.session_state.approval = None

    if not approved:
        clear_request_counts(approval["invocation_id"])
        if approval["tool_call"]["name"] == "place_order":
            add_message("Your order was rejected. Nothing was ordered.")
        else:
            add_message("Your booking request was rejected. No booking changes were made.")

    reply = types.FunctionResponse(
        id=approval["call_id"],
        name=CONFIRMATION_FUNCTION,
        response={"confirmed": approved},
    )
    with st.spinner("Updating..."):
        try:
            result = run_agent(
                types.Content(role="user", parts=[types.Part(function_response=reply)]),
                approval["invocation_id"],
            )
        except Exception as error:
            if approved:
                add_message(f"{type(error).__name__}: {error}", error=True)
            return

    if approved:
        if "approval" in result:
            add_message("Approval was received but the tool did not return a result.", error=True)
        else:
            add_message(result["text"], result["error"])


def show_approval(approval):
    tool_call = approval["tool_call"]
    args = tool_call.get("args", {})

    with st.container(border=True):
        st.subheader("Approve this action?")
        if tool_call["name"] == "place_order":
            for item in args.get("items", []):
                st.write(f"{item.get('item_name')} x {item.get('quantity', 1)}")
            st.caption(f"Delivery to room {LOGGED_IN_GUEST['room']}")
        else:
            st.write(f"{args.get('action', '').replace('_', ' ').title()} at {args.get('requested_datetime', '')}")
            st.caption(f"Booking for room {LOGGED_IN_GUEST['room']}")

        col1, col2, _ = st.columns([1, 1, 4])
        if col1.button("Approve", type="primary"):
            decide(True)
            st.rerun()
        if col2.button("Reject"):
            decide(False)
            st.rerun()


st.set_page_config(page_title="Sunrise Hostel Concierge")

if "messages" not in st.session_state:
    st.session_state.messages = []
    st.session_state.approval = None
    session = run_async(create_session(session_id=f"hostel-{uuid4().hex}"))
    st.session_state.session_id = session.id

with st.sidebar:
    st.header("Hostel Concierge")
    st.write(f"Logged in as **{LOGGED_IN_GUEST['name']}**")
    st.write(f"Room {LOGGED_IN_GUEST['room']}")

st.title("Hostel Concierge")

for message in st.session_state.messages:
    with st.chat_message(message["role"]):
        if message.get("error"):
            st.error(message["content"])
        else:
            st.markdown(message["content"])

if st.session_state.approval:
    show_approval(st.session_state.approval)

prompt = st.chat_input("Ask about your booking or kitchen", disabled=bool(st.session_state.approval))
if prompt:
    send_message(prompt)
    st.rerun()
