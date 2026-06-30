from pydantic import BaseModel

class QueryRequest(BaseModel):
    query: str

class RetrievalResponse(BaseModel):
    context: str

class FinalResponse(BaseModel):
    answer: str