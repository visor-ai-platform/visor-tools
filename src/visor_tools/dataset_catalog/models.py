"""Pydantic models mirroring cerevi-server's /registry/specimens shape.

Reference: https://github.com/bewantbe/cerevi-web (src/types/specimen.ts).
"""
from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


SpecimenKind = Literal["specimen", "atlas"]
ImageMode = Literal["3d", "xy", "xz", "yz"]
DatasetKind = Literal["image", "region_mask"]


class Specimen(BaseModel):
    """A single registry entry. Extra fields preserved for forward-compat."""

    model_config = ConfigDict(extra="allow")

    id: str
    kind: SpecimenKind = "specimen"
    name: str
    species: str | None = None
    description: str | None = None
    atlas_reference: str | None = Field(default=None, alias="atlasReference")
    image_variants: list[str] = Field(default_factory=list, alias="imageVariants")
    region_mask_variants: list[str] = Field(default_factory=list, alias="regionMaskVariants")
    mesh_variants: list[str] = Field(default_factory=list, alias="meshVariants")


class SpecimenCandidate(BaseModel):
    """Slimmed projection used by the agent to present choices to the user."""

    id: str
    name: str
    species: str | None = None
    description: str | None = None
    image_variants: list[str] = Field(default_factory=list)
    score: float | None = None
    reason: str | None = None
