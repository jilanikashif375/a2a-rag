from pydantic import BaseModel, Field
from typing import Dict, Any, Optional
from uuid import uuid4

class A2AMessage(BaseModel):

    message_id: str = Field(default_factory=lambda: str(uuid4()))

    sender: str

    receiver: str

    task_type: str

    payload: Dict[str, Any]

    metadata: Optional[Dict[str, Any]] = {}

class A2AResponse(BaseModel):

    status: str

    sender: str

    receiver: str

    result: Dict[str, Any]