from pydantic import BaseModel, Field

class SemanticVectorWrite(BaseModel):
    point_id: int = Field(ge=0)
    vector: list[float] = Field(min_length=1)
