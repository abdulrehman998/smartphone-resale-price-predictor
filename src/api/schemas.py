from pydantic import BaseModel, Field


class PredictionInput(BaseModel):
    display_height_px: float = Field(..., json_schema_extra={"example": 2340.0})
    storage_gb: float = Field(..., json_schema_extra={"example": 128.0})
    ram_capacity: float = Field(..., json_schema_extra={"example": 8.0})
    release_year: float = Field(..., json_schema_extra={"example": 2024.0})
    display_width_px: float = Field(..., json_schema_extra={"example": 1080.0})
    main_camera_mp: float = Field(..., json_schema_extra={"example": 50.0})
    display_size_inches: float = Field(..., json_schema_extra={"example": 6.5})
    battery_mah: float = Field(..., json_schema_extra={"example": 5000.0})
    mah_per_inches: float = Field(..., json_schema_extra={"example": 769.2})
    is_jv: int = Field(..., json_schema_extra={"example": 0})
    hardware_repaired: int = Field(..., json_schema_extra={"example": 0})
    pta_approved: int = Field(..., json_schema_extra={"example": 1})
    os_family: str = Field(..., json_schema_extra={"example": "Android"})
    condition: str = Field(..., json_schema_extra={"example": "used"})
    make: str = Field(..., json_schema_extra={"example": "samsung"})
    city: str = Field(..., json_schema_extra={"example": "Karachi"})
    chipset: str = Field(..., json_schema_extra={"example": "Exynos 1380"})
