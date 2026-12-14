from pydantic import BaseModel


class ProviderInfo(BaseModel):
    id: str
    label: str
    model: str
    available: bool


class ProvidersResponse(BaseModel):
    providers: list[ProviderInfo]
    default: str
