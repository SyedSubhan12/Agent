from fastapi import APIRouter, HTTPException, Depends, Header
from pydantic import BaseModel
from app.brain.llm import process_message
from app.config import settings
from app.approval.queue import approval_queue
import logging

logger = logging.getLogger(__name__)
router = APIRouter()


class IncomingMessage(BaseModel):
    from_: str
    body: str
    timestamp: int
    isGroup: bool
    pushName: str | None = None
    messageId: str | None = None


class AgentResponse(BaseModel):
    reply: str
    requiresApproval: bool = False
    confidence: float = 0.0


class ApprovalRequest(BaseModel):
    messageId: str
    approved: bool
    to: str = ""  # WhatsApp recipient (original sender)
    reply: str = ""  # Draft reply


def verify_api_key(x_api_key: str = Header(...)) -> None:
    if x_api_key != settings.AGENT_API_KEY:
        raise HTTPException(status_code=401, detail="Invalid API key")


@router.post("/message", response_model=AgentResponse)
async def handle_message(
    msg: IncomingMessage,
    api_key: str = Depends(verify_api_key),
):
    try:
        result = await process_message(
            sender=msg.from_,
            text=msg.body,
            is_group=msg.isGroup,
            push_name=msg.pushName,
        )

        return AgentResponse(
            reply=result["reply"],
            requiresApproval=result.get("requires_approval", False),
            confidence=result.get("confidence", 0.0),
        )
    except Exception as e:
        logger.error(f"Error processing message: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/approve")
async def handle_approval(
    request: ApprovalRequest,
    api_key: str = Depends(verify_api_key),
):
    """Handle CEO approval/rejection of a shadow mode reply."""
    try:
        if request.approved:
            approval = approval_queue.approve(request.messageId)
            if not approval:
                raise HTTPException(status_code=404, detail="Approval request not found")

            return {
                "success": True,
                "messageId": request.messageId,
                "status": "approved",
                "reply": approval.reply,
                "to": approval.to,
            }
        else:
            approval = approval_queue.reject(request.messageId)
            return {
                "success": True,
                "messageId": request.messageId,
                "status": "rejected",
            }
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error processing approval: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/approvals/pending")
async def list_pending_approvals(
    api_key: str = Depends(verify_api_key),
):
    """List all pending approval requests."""
    pending = approval_queue.list_pending()
    return {"data": pending, "count": len(pending)}
