from pydantic import Field, BaseModel
from typing import List


class Dialogue(BaseModel):
    speaker_id: int = Field(..., description="ID of the speaker. e.g. 1, 2. Value can not be more Conversation.participant_count")
    text: str = Field(..., description="Text of the dialogue")

class Conversation(BaseModel):
    title: str = Field(..., description="Title of the conversation")
    participant_count: int = Field(..., description="Number of participants in the conversation")
    dialogues: List[Dialogue] = Field(..., description="List of dialogues in the conversation")
