from pydantic import BaseModel, Field


class DriverProfile(BaseModel):
    current_location: str = Field(description="City, State of driver's current position")
    current_lat: float
    current_lon: float
    home_base: str = Field(description="City, State of driver's home base")
    home_lat: float
    home_lon: float
    min_rate_per_mile: float = Field(description="Minimum acceptable rate per mile in USD")
    equipment_types: list[str] = Field(description="Trailer types the driver operates")
    weight_capacity_lb: float = Field(description="Maximum load weight in pounds")
