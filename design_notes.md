# Design Note

## Why use an orchestrator?

The guest talks to one agent, the orchestrator. It sends booking questions to the Booking helper and kitchen questions to the Kitchen helper. If a question is about both, it asks both and combines their answers.

One agent could probably handle this project, but then all the tools and rules would be together. With two helpers, Booking only gets booking tools and Kitchen only gets kitchen tools. This keeps their jobs separate and helps stop one from using the other's tools and have clear separation.

## Approval and tool access

The helpers get their tools from the MCP server. Their separate tool lists are set in `agents/booking_agent.py` and `agents/kitchen_agent.py`; a test checks that the lists do not overlap. `APPROVAL_REQUIRED` in `config.py` says which tools need approval. The app shows the action, waits for the guest's choice, then resumes the same request.

The server checks the logged-in guest, booking dates, kitchen hours and stock before it acts. These code checks matter because a model can misunderstand a prompt. Model and tool calls are also limited for each request.

## Testing

The unit tests do not call Gemini. They check that another room cannot be looked up, booking actions fit the dates and status, and orders are refused when the kitchen is closed or an item is out of stock. They also check tool access and call limits. The approval test uses temporary files so it does not change the sample data. The saved traces for R1 to R7 and a request stopped by a limit are mentioned.