"""User-owned saved delivery addresses (`GET/POST/DELETE /api/addresses`)."""

from __future__ import annotations

import uuid

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import AuthContext, get_auth_context
from app.db.session import get_db
from app.schemas.auth import AddressCreateRequest, AddressOut
from app.services.auth_service import create_address, delete_address, list_addresses

router = APIRouter(prefix="/api/addresses", tags=["addresses"])


@router.get("", response_model=list[AddressOut])
async def get_my_addresses(
    ctx: AuthContext = Depends(get_auth_context),
    db: AsyncSession = Depends(get_db),
) -> list[AddressOut]:
    return await list_addresses(db, ctx.user.id)


@router.post("", status_code=201, response_model=AddressOut)
async def add_my_address(
    payload: AddressCreateRequest,
    ctx: AuthContext = Depends(get_auth_context),
    db: AsyncSession = Depends(get_db),
) -> AddressOut:
    return await create_address(db, ctx.user, ctx.profile, payload)


@router.delete("/{address_id}")
async def remove_my_address(
    address_id: uuid.UUID,
    ctx: AuthContext = Depends(get_auth_context),
    db: AsyncSession = Depends(get_db),
) -> dict[str, bool]:
    revoked = await delete_address(db, ctx.user, ctx.profile, address_id)
    return {"ok": True, "preview_revoked": revoked}
