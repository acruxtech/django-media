from pydantic import BaseModel, Field


class PresignedFields(BaseModel):
    key: str
    x_amz_algorithm: str = Field(..., alias="x-amz-algorithm")
    x_amz_credential: str = Field(..., alias="x-amz-credential")
    x_amz_date: str = Field(..., alias="x-amz-date")
    x_amz_signature: str = Field(..., alias="x-amz-signature")
    policy: str = Field(..., alias="policy")

    class Config:
        populate_by_name = True
        validate_by_alias = True
