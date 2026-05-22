from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from typing import Optional
from app.escalation.detector import sync_vip_list

router = APIRouter()

# In-memory storage (use Redis in production)
autonomous_mode = False
vip_list = []
stats = {
    "total_messages": 0,
    "autonomous_replies": 0,
    "escalations": 0,
}


class ModeUpdate(BaseModel):
    enabled: bool


class VIPEntry(BaseModel):
    phone: str
    name: str


@router.get("/mode")
async def get_mode():
    return {"autonomous": autonomous_mode}


@router.post("/mode")
async def update_mode(update: ModeUpdate):
    global autonomous_mode
    autonomous_mode = update.enabled
    return {"success": True, "autonomous": autonomous_mode}


@router.get("/vip")
async def get_vip_list():
    return vip_list


@router.post("/vip")
async def add_vip(vip: VIPEntry):
    global vip_list
    vip_list.append(vip.dict())
    sync_vip_list([v["phone"] for v in vip_list])
    return {"success": True}


@router.delete("/vip/{phone}")
async def remove_vip(phone: str):
    global vip_list
    vip_list = [v for v in vip_list if v["phone"] != phone]
    sync_vip_list([v["phone"] for v in vip_list])
    return {"success": True}


@router.get("/stats")
async def get_stats():
    return stats
