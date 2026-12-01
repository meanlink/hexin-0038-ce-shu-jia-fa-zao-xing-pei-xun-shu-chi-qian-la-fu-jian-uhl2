from typing import Annotated, Literal

from pydantic import BaseModel, Field, StringConstraints

Code = Annotated[str, StringConstraints(pattern=r"^[A-Z0-9-]{3,20}$")]
Profile = Literal["wide", "fine"]
FiberType = Literal["straight", "wave"]
Description = Annotated[str, StringConstraints(strip_whitespace=True, min_length=2, max_length=80)]
Force = Annotated[float, Field(ge=0, le=30, allow_inf_nan=False)]
Wave = Annotated[list[Force], Field(min_length=8, max_length=8)]


class CombEntry(BaseModel):
    code: Code
    alias: Description
    teeth: Annotated[int, Field(ge=6, le=80)]
    profile: Profile


class FiberEntry(BaseModel):
    code: Code
    lot: Code
    fiber_type: FiberType
    nominal_length_mm: Annotated[int, Field(ge=150, le=400)]


class ReferenceEntry(BaseModel):
    code: Code
    profile: Profile
    fiber_type: FiberType
    force_newtons: Wave


class LessonEntry(BaseModel):
    comb_code: Code
    fiber_code: Code


class StrokeEntry(BaseModel):
    fiber_code: Code
    force_newtons: Wave


class ToothReport(BaseModel):
    tooth_number: Annotated[int, Field(ge=1, le=80)]
    finding: Literal["debris_cleared", "tooth_deformed"]
    note: Annotated[str, StringConstraints(strip_whitespace=True, min_length=5, max_length=200)]


class ControlPairingEntry(BaseModel):
    control_comb_code: Code
    test_fiber_code: Code
    control_fiber_code: Code


class ControlStrokeEntry(BaseModel):
    force_newtons: Wave
