import re
from enum import Enum
from typing import Annotated
from pydantic import BaseModel, AfterValidator
from database import get_cursor
from typing import Literal

POSTCODE_REGEX = "^([A-Za-z][A-Ha-hJ-Yj-y]?[0-9][A-Za-z0-9]? ?[0-9][A-Za-z]{2}|[Gg][Ii][Rr] ?0[Aa]{2})$"

class TravelMode(str, Enum):
    walk = "walk"
    cycle = "cycle"
    drive = "drive"
    

class TimeBand(int, Enum):
    five = 5,
    ten = 10,
    fifteen = 15
    twenty = 20
    twenty_five = 25
    thirty = 30

def is_valid_postcode(postcode: str) -> str:
    normalised = postcode.strip().upper()

    if not re.fullmatch(POSTCODE_REGEX, normalised):
        raise ValueError(f'{postcode} is not a valid postcode')

    with get_cursor() as cur:
        cur.execute("""
            SELECT 1
            FROM postcodes
            WHERE postcode = %s
            LIMIT 1
        """, (normalised,))
        if cur.fetchone() is None:
            raise ValueError(f'{postcode} is not in the database')

    return normalised

class IsochroneRequest(BaseModel):
    postcode: Annotated[str, AfterValidator(is_valid_postcode)]
    
class IsochroneProperties(BaseModel): # travel mode and time band for a given postcode
    minutes: TimeBand
    mode: TravelMode

class IsochroneFeature(BaseModel): # a single polygon
    type: Literal["Feature"] = "Feature"
    properties: IsochroneProperties
    geometry: dict

class IsochroneFeatureCollection(BaseModel): #per mode polygons
    type: Literal["FeatureCollection"] = "FeatureCollection"
    features: list[IsochroneFeature]

class IsochroneResponse(BaseModel):
    postcode: str
    walk: IsochroneFeatureCollection
    cycle: IsochroneFeatureCollection
    drive: IsochroneFeatureCollection