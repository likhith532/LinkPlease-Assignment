"""Pydantic schemas for request/response validation."""
from pydantic import BaseModel, Field
from typing import Optional
from datetime import datetime


# Rule schemas
class RuleCreate(BaseModel):
    keyword: str = Field(..., min_length=1, max_length=255)
    dm_message: str = Field(..., min_length=1)


class RuleResponse(BaseModel):
    rule_id: str
    keyword: str
    dm_message: str
    
    class Config:
        from_attributes = True


# Webhook schemas
class WebhookUser(BaseModel):
    user_id: str
    username: str


class WebhookCommentData(BaseModel):
    comment_id: str
    post_id: Optional[str] = None
    text: Optional[str] = None
    created_at: Optional[str] = None
    from_: Optional[WebhookUser] = Field(None, alias="from")


class WebhookPayload(BaseModel):
    event_id: str
    event_type: str
    sent_at: str
    data: WebhookCommentData


# Stats schemas
class StatsResponse(BaseModel):
    sent: int
    failed: int
    queued: int
    duplicates_blocked: int


# PseudoGram API schemas
class DMSendRequest(BaseModel):
    recipient_user_id: str
    message: str
    comment_id: str


class DMSendResponse(BaseModel):
    dm_id: str
    status: str


class DMStatusResponse(BaseModel):
    dm_id: str
    status: str
    recipient_user_id: str
    updated_at: str
