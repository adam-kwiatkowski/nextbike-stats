from typing import Optional, List
from pydantic import BaseModel, ConfigDict

from ...utils import to_snake


class BaseConfigModel(BaseModel):
    model_config = ConfigDict(
        alias_generator=to_snake, populate_by_name=True, from_attributes=True
    )


class BikeType(BaseConfigModel):
    node: Optional[str] = None
    uid: int
    biketype_group: int
    formfactor_code: Optional[str] = None
    parent_biketype_id: int
    name: str
    description: Optional[str] = None
    info: Optional[str] = None
    warning: Optional[str] = None


class BikeTypesResponse(BaseConfigModel):
    server_time: int
    items: List[BikeType]
