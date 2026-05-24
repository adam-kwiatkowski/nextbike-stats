from typing import Optional, List, Dict
from pydantic import BaseModel, ConfigDict, Field

from ...utils import to_snake


class BaseConfigModel(BaseModel):
    model_config = ConfigDict(
        alias_generator=to_snake, populate_by_name=True, from_attributes=True
    )


class BatteryPack(BaseConfigModel):
    percentage: Optional[int] = None
    estimated_range_km: Optional[int] = None


class Bike(BaseConfigModel):
    number: Optional[str] = None
    bike_type: Optional[int] = None
    lock_types: Optional[List[str]] = None
    active: Optional[bool] = None
    state: Optional[str] = None
    electric_lock: Optional[bool] = None
    boardcomputer: Optional[int] = None
    pedelec_battery: Optional[int] = None
    battery_pack: Optional[BatteryPack] = None


class Place(BaseConfigModel):
    uid: Optional[int] = None
    lat: Optional[float] = None
    lng: Optional[float] = None
    bike: Optional[bool] = None
    name: Optional[str] = None
    address: Optional[str] = None
    spot: Optional[bool] = None
    number: Optional[int] = None
    bikes: Optional[int] = None
    booked_bikes: Optional[int] = None
    bike_racks: Optional[int] = None
    free_racks: Optional[int] = None
    maintenance: Optional[bool] = None
    terminal_type: Optional[str] = None
    bike_numbers: Optional[List[str]] = None
    bike_types: Optional[Dict[str, int]] = None
    place_type: Optional[str] = None
    rack_locks: Optional[bool] = None
    bike_list: Optional[List[Bike]] = None


class LatLng(BaseConfigModel):
    lat: float
    lng: float


class Bounds(BaseConfigModel):
    south_west: LatLng
    north_east: LatLng


class City(BaseConfigModel):
    uid: Optional[int] = None
    lat: Optional[float] = None
    lng: Optional[float] = None
    bounds: Bounds
    zoom: Optional[int] = None
    maps_icon: Optional[str] = None
    alias: Optional[str] = None
    website: Optional[str] = None
    name: Optional[str] = None
    num_places: Optional[int] = None
    refresh_rate: Optional[str] = None
    booked_bikes: Optional[int] = None
    set_point_bikes: Optional[int] = None
    available_bikes: Optional[int] = None
    return_to_official_only: Optional[bool] = None
    bike_types: Optional[Dict[str, int]] = None
    places: Optional[List[Place]] = None


class Country(BaseConfigModel):
    lat: float
    lng: float
    zoom: int
    name: str
    hotline: str
    domain: str
    language: str
    email: Optional[str] = None
    timezone: str
    currency: str
    country_calling_code: str
    system_operator_address: str
    country: str
    country_name: str
    terms: str
    policy: str
    website: str
    show_bike_types: bool
    show_bike_type_groups: bool
    show_free_racks: bool
    booked_bikes: int
    set_point_bikes: int
    available_bikes: int
    capped_available_bikes: bool
    pricing: str
    cities: List[City]
