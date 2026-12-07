
import asyncio

from google.genai import types
from google.adk.apps import App, ResumabilityConfig
from google.adk.runners import InMemoryRunner

from config import LOGGED_IN_GUEST
from agents.orchestrator_agent import orchestrator_agent
from services.limits import clear_request_counts


APP_NAME = "sunrise_hostel"
USER_ID = LOGGED_IN_GUEST["guest_id"]
SESSION_ID = "hostel-session-001"

CONFIRMATION_FUNCTION = "adk_request_confirmation"


app = App(
    name=APP_NAME,
    root_agent=orchestrator_agent,
    resumability_config=ResumabilityConfig(is_resumable=True),
)

runner = InMemoryRunner(app=app)


async def create_session(session_id=SESSION_ID):
    return await runner.session_service.create_session(
        app_name=APP_NAME,
        user_id=USER_ID,
        session_id=session_id,
    )


def display_action(original_call, hint):
    """Display the action details before asking the guest to approve."""

    tool_name = original_call.get("name", "")
    arguments = original_call.get("args", {}) or {}

    print("\n" + "=" * 45)
    print("APPROVAL REQUIRED")
    print("=" * 45)

    if hint:
        print(hint)

    if tool_name == "place_order":
        print("\nRequested food order:")
        items = arguments.get("items", [])
        if items:
            for item in items:
                print(
                    f"Item: {item.get('item_name', 'Not specified')} "
                    f"x {item.get('quantity', 'Not specified')}"
                )
        else:
            print(f"Item: {arguments.get('item_name', 'Not specified')}")
            print(f"Quantity: {arguments.get('quantity', 'Not specified')}")
        print(f"Delivery room: {LOGGED_IN_GUEST['room']}")

    elif tool_name == "perform_booking_action":
        action = arguments.get("action", "booking action")
        requested_datetime = arguments.get("requested_datetime", "")

        print(f"\nRequested action: {action.replace('_', ' ').title()}")
        print(f"Requested date/time: {requested_datetime}")

    else:
        print(f"\nRequested action: {tool_name}")
        print(f"Details: {arguments}")

    print("=" * 45)


def ask_for_approval():
    """Accept only yes or no from the guest."""

    while True:
        answer = input("Do you approve this action? (yes/no): ")
        answer = answer.strip().lower()

        if answer in ("yes", "y"):
            return True

        if answer in ("no", "n"):
            return False

        print("Please enter yes or no.")


async def run_agent_turn(session, message=None, invocation_id=None):
    """
    Run the agent and resume the same invocation if approval is requested.
    """

    active_invocation_id = invocation_id

    while True:
        if isinstance(message, str):
            content = types.Content(
                role="user",
                parts=[types.Part.from_text(text=message)],
            )
        else:
            content = message

        pending_confirmation = None
        final_texts = []

        async for event in runner.run_async(
            user_id=USER_ID,
            session_id=session.id,
            invocation_id=invocation_id,
            new_message=content,
        ):
            if event.invocation_id:
                active_invocation_id = event.invocation_id

            if not event.content or not event.content.parts:
                continue

            for part in event.content.parts:

                function_call = part.function_call

                if (
                    function_call
                    and function_call.name == CONFIRMATION_FUNCTION
                ):
                    pending_confirmation = (
                        function_call,
                        event.invocation_id,
                    )

                elif (
                    part.text
                    and event.is_final_response()
                    and event.author == "hostel_orchestrator"
                ):
                    final_texts.append(part.text)

        if pending_confirmation is None:
            clear_request_counts(active_invocation_id)
            for response_text in final_texts:
                print("\nConcierge:", response_text)
            return


        confirmation_args = confirmation_call.args or {}
        original_call = confirmation_args.get("originalFunctionCall", {})
        hint = confirmation_args.get("hint", "")

        if not original_call or not current_invocation_id:
            clear_request_counts(active_invocation_id)
            print("\nUnable to resume the approval request.")
            print("Please check the ADK event output.")
            return

        display_action(original_call, hint)

        approved = ask_for_approval()

        
        confirmation_response = types.FunctionResponse(
            id=confirmation_call.id,
            name=CONFIRMATION_FUNCTION,
            response={
                "confirmed": approved,
            },
        )

        message = types.Content(
            role="user",
            parts=[
                types.Part(
                    function_response=confirmation_response
                )
            ],
        )

        invocation_id = current_invocation_id

        print(
            "\nApproval submitted. Resuming the conversation..."
            if approved
            else "\nRejection submitted. Resuming the conversation..."
        )


async def main():
    print("\n========================================")
    print("     SUNRISE HOSTEL CONCIERGE")
    print("========================================")
    print(f"Welcome, {LOGGED_IN_GUEST['name']}!")
    print(f"Your room: {LOGGED_IN_GUEST['room']}")
    print("Type 'exit' to end the conversation.")
    print("----------------------------------------")

    session = await create_session()

    try:
        while True:
            message = input("\nYou: ").strip()

            if message.lower() in ("exit", "quit"):
                print("\nThank you for using Sunrise Hostel Concierge!")
                break

            if not message:
                continue

            try:
                await run_agent_turn(session, message)

            except Exception as error:
                print(f"\nAn error occurred: {error}")

    finally:
        await runner.close()


if __name__ == "__main__":
    asyncio.run(main())
