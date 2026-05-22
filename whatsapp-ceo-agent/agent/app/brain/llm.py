import json
import logging
import httpx
from app.config import settings
from app.brain.persona import get_system_prompt
from app.brain.tools import get_routeway_tools, execute_tool
from app.memory.context import get_context, save_context
from app.escalation.detector import check_escalation
from app.escalation.notifier import send_escalation

logger = logging.getLogger(__name__)


async def process_message(
    sender: str,
    text: str,
    is_group: bool = False,
    push_name: str | None = None,
) -> dict:
    """Main message processing pipeline"""

    # Skip group messages unless mentioned
    if is_group:
        return {"reply": "", "confidence": 0.0}

    provider = getattr(settings, "LLM_PROVIDER", "routeway").lower()
    if provider != "routeway":
        logger.warning(f"Unsupported LLM_PROVIDER '{provider}', using routeway.")

    # Get conversation context from memory (ensure it includes recent messages)
    context = get_context(sender, n=settings.MEMORY_CONTEXT_SIZE)

    # Build system prompt
    system_prompt = get_system_prompt()

    # Determine if tools are likely needed
    lowered = text.lower()
    needs_tools = any(
        kw in lowered
        for kw in (
            "schedule",
            "meeting",
            "calendar",
            "appointment",
            "task",
            "todo",
            "remind",
            "contact",
            "lookup",
        )
    )
    
    # Structure messages for optimal context usage
    messages = [{"role": "system", "content": system_prompt}]
    
    # Add historical context
    for msg in context:
        role = "assistant" if msg["role"] == "assistant" else "user"
        messages.append({"role": role, "content": msg["content"]})
    
    # Add the latest user message
    messages.append({"role": "user", "content": text})

    # Optimization: If context is very long, the LLM still needs to see the current goal
    # No changes needed to messages structure, but we've clarified the intent.

    tools_spec = get_routeway_tools() if needs_tools else None

    api_key = settings.ROUTEWAY_API_KEY
    model = settings.ROUTEWAY_MODEL
    base_url = settings.ROUTEWAY_BASE_URL
    if not api_key or not model:
        logger.error("Routeway configuration missing: API key or model is empty")
        return {
            "reply": "Model provider is not configured correctly. Please contact the administrator.",
            "confidence": 0.0,
            "requires_approval": True,
        }

    endpoint = base_url.rstrip("/") + "/chat/completions"
    headers = {"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"}
    payload = {
        "model": model,
        "messages": messages,
        "temperature": settings.LLM_TEMPERATURE,
        "max_tokens": settings.LLM_MAX_OUTPUT_TOKENS,
    }
    if tools_spec:
        payload["tools"] = tools_spec

    try:
        with httpx.Client(timeout=settings.LLM_TIMEOUT, trust_env=False) as client:
            resp = client.post(endpoint, headers=headers, json=payload)
            resp.raise_for_status()
            data = resp.json()
    except Exception as e:
        logger.error(f"Routeway API request failed: {e}", exc_info=True)
        error_reply = "I'm having trouble processing your message right now. Please try again in a moment."
        await send_escalation("system", f"Routeway API failed: {e}", ["AI service outage"])
        return {
            "reply": error_reply,
            "confidence": 0.0,
            "requires_approval": False,
        }

    choice = (data.get("choices") or [{}])[0]
    message = choice.get("message") or {}
    reply_content = (message.get("content") or "").strip()

    # If the model returns no content and no tool calls, it's a fallback situation
    tool_calls = message.get("tool_calls") or []
    if not reply_content and not tool_calls:
        logger.warning("Routeway LLM returned an empty response.")
        return {
            "reply": "I'm sorry, I'm not sure how to respond to that right now. Could you please clarify?",
            "confidence": 0.0,
            "requires_approval": False,
        }

    if tool_calls:
        for tool_call in tool_calls:
            fn = (tool_call.get("function") or {})
            name = fn.get("name")
            raw_args = fn.get("arguments") or "{}"
            try:
                args = json.loads(raw_args)
            except Exception:
                args = {}
            try:
                result = await execute_tool(name, args)
                messages.append({"role": "assistant", "tool_calls": [tool_call]})
                messages.append(
                    {
                        "role": "tool",
                        "tool_call_id": tool_call.get("id"),
                        "content": json.dumps({"result": result}),
                    }
                )
            except Exception as e:
                logger.error(f"Tool execution failed: {e}", exc_info=True)
                messages.append(
                    {
                        "role": "tool",
                        "tool_call_id": tool_call.get("id"),
                        "content": json.dumps({"error": str(e)}),
                    }
                )

        try:
            followup_payload = {
                "model": model,
                "messages": messages,
                "temperature": settings.LLM_TEMPERATURE,
                "max_tokens": settings.LLM_MAX_OUTPUT_TOKENS,
            }
            if tools_spec:
                followup_payload["tools"] = tools_spec
            with httpx.Client(timeout=settings.LLM_TIMEOUT, trust_env=False) as client:
                resp2 = client.post(endpoint, headers=headers, json=followup_payload)
                resp2.raise_for_status()
                data2 = resp2.json()
                choice2 = (data2.get("choices") or [{}])[0]
                final_msg = choice2.get("message") or {}
                final_text = (final_msg.get("content") or "").strip()
                if final_text:
                    reply_content = final_text
                else:
                    # If tool followup returned nothing, try to use previous content if it exists
                    # otherwise we're still empty
                    logger.warning("Routeway tool follow-up returned no content.")
                    if not reply_content:
                        reply_content = "I've processed that for you, but I don't have anything further to add. Is there anything else you need?"
        except Exception as e:
            logger.error(f"Routeway request after tools failed: {e}", exc_info=True)

    # Check for escalation
    requires_escalation = "[ESCALATE]" in reply_content
    if requires_escalation:
        reply_content = reply_content.replace("[ESCALATE]", "").strip()

    # Run proactive escalation detection (VIP, urgency, financial patterns)
    escalation_result = check_escalation(sender, text)
    if escalation_result["requires_escalation"]:
        requires_escalation = True
        logger.info(
            {"sender": sender, "reasons": escalation_result["reasons"]},
            "Escalation detected by pattern matching"
        )
        # Send escalation notification asynchronously
        await send_escalation(sender, text, escalation_result["reasons"])

    # Determine if approval is needed
    requires_approval = settings.AGENT_MODE == "shadow" or requires_escalation

    # Estimate confidence
    confidence = estimate_confidence(reply_content, text)

    # Save to memory
    save_context(sender, text, reply_content)

    return {
        "reply": reply_content,
        "confidence": confidence,
        "requires_approval": requires_approval,
    }


def estimate_confidence(response: str, user_message: str) -> float:
    """Simple confidence estimation based on response characteristics"""
    confidence = 0.8  # Base confidence

    # Lower confidence for very short responses
    if len(response) < 20:
        confidence -= 0.2

    # Lower confidence for uncertain language
    uncertain_phrases = ["i'm not sure", "i don't know", "maybe", "perhaps", "i think"]
    if any(phrase in response.lower() for phrase in uncertain_phrases):
        confidence -= 0.3

    # Lower confidence if response contains apologies
    if "sorry" in response.lower() or "apologize" in response.lower():
        confidence -= 0.1

    return max(0.0, min(1.0, confidence))
