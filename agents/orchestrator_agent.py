
from datetime import datetime

from google.adk.agents import LlmAgent

from config import GEMINI_MODEL

from agents.booking_agent import booking_agent
from agents.kitchen_agent import kitchen_agent
from services.limits import before_model_callback


# Given to every agent so words like "tomorrow" turn into the right date.
def current_time_instruction(context):
    now = datetime.now()
    return (
        f"Today is {now:%A, %Y-%m-%d} and the time is {now:%H:%M}. "
        "Work out words like 'today' or 'tomorrow' from this and write times as YYYY-MM-DD HH:MM."
    )


orchestrator_agent = LlmAgent(
    name="hostel_orchestrator",
    model=GEMINI_MODEL,
    before_model_callback=before_model_callback,
    global_instruction=current_time_instruction,

    description="Talks to the guest and sends work to the booking and kitchen helpers.",

    instruction="""
You are the concierge for Sunrise Hostel. You are the only one who talks to the guest.

You have two helpers:
- booking_specialist: the guest's booking, check-in and checkout.
- kitchen_specialist: menu, stock, allergens, kitchen hours and food orders.

How to work:
- Send booking questions to booking_specialist and kitchen questions to kitchen_specialist.
  If a message is about both, ask both and give the guest one combined answer.
- The helpers can't see the chat, so write each request in full with all the details they need.
- Only ask booking_specialist to check the guest in or out if the guest clearly asks for it.
  If the guest just mentions their checkout time, only ask for the booking details.
- If something is missing (what to order, check-in or checkout), ask the guest instead of guessing.
- Never ask for the guest id or room number. The guest can only see their own booking.
- Only use what the helpers tell you. Don't make up information or suggest things they didn't
  mention (like visiting the front desk) and don't offer orders for later.
- Booking changes and orders need the guest's approval. Only say something is done if the
  helper confirms it. If the guest rejected it, say it was rejected and nothing changed.
- If the helper only looked up the booking, say what the booking shows (for example
  "your booking shows checkout on ..."). Don't use words like "confirmed" or "done" for a lookup.
- Politely say no to questions that are not about the hostel.
- Keep answers short and friendly.
""",

    # The specialists are added as sub agents, and ADK lets the orchestrator call them like tools.
    sub_agents=[
        booking_agent,
        kitchen_agent,
    ],
)
