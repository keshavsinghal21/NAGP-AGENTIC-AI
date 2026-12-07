# Sunrise Hostel Concierge


Git Repo link - https://github.com/keshavsinghal21/NAGP-AGENTIC-AI

A muti agent system. Rahul in room 305 is the logged-in guest. This is set in config.py.

## Files

- agents/orchestrator_agent.py - talks to the guest and route request to correct agent.
- agents/booking_agent.py - Handle guest and booking related queries, has its own tools.
- agents/kitchen_agent.py - Handle kitchen related queries, has its own tools.
- mcp_server/server.py - the MCP server with the tools (get_my_booking, perform_booking_action, get_kitchen_info, place_order).
- services/ - buiness logic. approval handling, booking and kitchen rules, and the call limits.
- data/ - the mock JSON data.
- streamlit_app.py - the chat UI.

## Command to run

Install the packages in requirements.txt. Put GOOGLE_API_KEY in .env file, then run:

```powershell
venv\Scripts\python.exe -m streamlit run streamlit_app.py
```

The app asks approval before it changes a booking or places an order.

## Output

The output for R1 to R7 is in prompt-response.txt file. There is also an R8 where the orchestrator limit is set to 1 to show a limit stopping the request. To run them again:

```powershell
venv\Scripts\python.exe scripts\run_reference_prompts.py
```

## Mock Data

Approved orders and booking changes are saved in data/ folder.

## Limits

The limits are in config.py. 'AGENT_LIMITS' is how many model calls each agent can make per request, and 'TOOL_LIMITS' is how many times each tool or helper can run per request.

## Tests

```powershell
venv\Scripts\python.exe -m unittest discover -s tests -v
```

The tests do not call Gemini. They check the call limits, tool lists, room access, booking rules, kitchen rules and an approved order using temporary files. check_data.py checks the mock data.