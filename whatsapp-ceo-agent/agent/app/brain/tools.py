async def execute_tool(tool_name: str, arguments: dict) -> dict:
    """Execute a tool and return result"""
    if tool_name == "schedule_meeting":
        from app.tools.calendar import create_event
        return await create_event(
            title=arguments.get("title", ""),
            datetime_iso=arguments.get("datetime_iso", ""),
            attendee_email=arguments.get("attendee_email", ""),
            duration_minutes=arguments.get("duration_minutes", 30),
        )
    elif tool_name == "create_task":
        from app.tools.tasks import create_task
        return await create_task(
            title=arguments.get("title", ""),
            due_date=arguments.get("due_date"),
            priority=arguments.get("priority", "medium"),
        )
    elif tool_name == "lookup_contact":
        from app.tools.contacts import lookup_contact
        return await lookup_contact(arguments.get("query", ""))
    else:
        return {"error": f"Unknown tool: {tool_name}"}


def get_routeway_tools() -> list[dict]:
    """Return Routeway/OpenAI-compatible tool definitions"""
    return [
        {
            "type": "function",
            "function": {
                "name": "schedule_meeting",
                "description": "Schedule a calendar event and send invite",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "title": {"type": "string", "description": "Meeting title"},
                        "datetime_iso": {"type": "string", "description": "ISO 8601 datetime"},
                        "attendee_email": {"type": "string", "description": "Attendee email"},
                        "duration_minutes": {"type": "integer", "description": "Duration in minutes"},
                    },
                    "required": ["title", "datetime_iso", "attendee_email"],
                },
            },
        },
        {
            "type": "function",
            "function": {
                "name": "create_task",
                "description": "Add a task to task manager",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "title": {"type": "string", "description": "Task title"},
                        "due_date": {"type": "string", "description": "Due date (ISO 8601)"},
                        "priority": {
                            "type": "string",
                            "enum": ["low", "medium", "high"],
                            "description": "Task priority",
                        },
                    },
                    "required": ["title"],
                },
            },
        },
        {
            "type": "function",
            "function": {
                "name": "lookup_contact",
                "description": "Look up a contact in CRM by name or phone",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "query": {"type": "string", "description": "Name, email, or phone to search"},
                    },
                    "required": ["query"],
                },
            },
        },
    ]
