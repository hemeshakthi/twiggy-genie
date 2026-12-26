"""Pydantic schemas for auth, eval token, profiles, addresses, and personal MCP tokens."""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field, field_validator

DietType = Literal["veg", "jain", "eggetarian", "nonveg"]
AllergenType = Literal["dairy", "gluten", "peanut", "tree_nut", "soy", "egg", "shellfish"]


class EvalTokenRequest(BaseModel):
    """Exact evaluator token request shape (direct fields, no profile wrapper)."""

    diet: DietType
    allergens: list[AllergenType] = Field(default_factory=list)
    city: str = Field(min_length=1, max_length=64)
    budget: int = Field(gt=0, le=1_000_000)


class EvalTokenResponse(BaseModel):
    """Exact evaluator token response."""

    token: str


class SignupRequest(BaseModel):
    """Web account registration payload."""

    email: str = Field(min_length=3, max_length=254)
    password: str = Field(min_length=8, max_length=128)
    diet: DietType
    allergens: list[AllergenType] = Field(default_factory=list)
    city: str = Field(min_length=1, max_length=64)
    budget: int = Field(gt=0, le=1_000_000)
    address_label: str | None = Field(default=None, max_length=64)
    address_text: str | None = Field(default=None, max_length=300)
    lat: float | None = Field(default=None, ge=-90.0, le=90.0)
    lng: float | None = Field(default=None, ge=-180.0, le=180.0)

    @field_validator("email")
    @classmethod
    def validate_email_shape(cls, value: str) -> str:
        cleaned = value.strip().lower()
        if "@" not in cleaned or "." not in cleaned.split("@", 1)[-1]:
            raise ValueError("Enter a valid email address.")
        return cleaned


class LoginRequest(BaseModel):
    """Web login payload."""

    email: str = Field(min_length=3, max_length=254)
    password: str = Field(min_length=8, max_length=128)


class ProfileOut(BaseModel):
    """Authenticated user profile representation."""

    user_id: uuid.UUID
    email: str | None
    is_eval: bool
    diet: DietType
    allergens: list[str]
    city: str
    lat: float
    lng: float
    budget: int
    default_address_id: uuid.UUID | None
    require_app_approval: bool
    timezone: str
    eta_basis: str
    preview_revoked: bool = False


class AuthSessionResponse(BaseModel):
    """Response returned on web signup/login."""

    user: ProfileOut
    csrf_token: str


class ProfileUpdateRequest(BaseModel):
    """Partial profile update payload."""

    diet: DietType | None = None
    allergens: list[AllergenType] | None = None
    city: str | None = Field(default=None, min_length=1, max_length=64)
    budget: int | None = Field(default=None, gt=0, le=1_000_000)
    default_address_id: uuid.UUID | None = None
    require_app_approval: bool | None = None


class AddressCreateRequest(BaseModel):
    """Create saved delivery address."""

    label: str = Field(min_length=1, max_length=64)
    address_text: str = Field(min_length=2, max_length=300)
    city: str | None = Field(default=None, min_length=1, max_length=64)
    lat: float | None = Field(default=None, ge=-90.0, le=90.0)
    lng: float | None = Field(default=None, ge=-180.0, le=180.0)
    is_default: bool = True


class AddressOut(BaseModel):
    """Saved delivery address output."""

    id: uuid.UUID
    label: str
    address_text: str
    city: str
    lat: float
    lng: float
    is_default: bool
    created_at: datetime
    preview_revoked: bool = False


class TokenCreateRequest(BaseModel):
    """Request to mint a personal MCP bearer token."""

    label: str = Field(min_length=1, max_length=64)
    expires_in_days: int = Field(default=45, ge=1, le=90)


class TokenCreatedResponse(BaseModel):
    """Personal MCP token metadata plus copy-once raw secret."""

    id: uuid.UUID
    label: str
    prefix: str
    expires_at: datetime
    token_once: str


class TokenListItem(BaseModel):
    """Stored MCP token metadata (raw token never returned again)."""

    id: uuid.UUID
    label: str
    prefix: str
    created_at: datetime
    expires_at: datetime
    revoked_at: datetime | None
    last_used_at: datetime | None
    active: bool
