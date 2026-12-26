"""Eight typed MCP tools backed by the shared Twiggy commerce services and policy engine."""

from __future__ import annotations

import json
import uuid
from typing import Any, Literal

from mcp.server.fastmcp import FastMCP
from mcp.server.fastmcp.exceptions import ToolError
from mcp.server.transport_security import TransportSecuritySettings
from pydantic import ValidationError
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.core.errors import AppError
from app.db.session import get_async_sessionmaker
from app.mcp.auth import current_mcp_user_id
from app.models.catalogue import Restaurant
from app.models.users import Profile, User
from app.schemas.auth import AllergenType, DietType
from app.schemas.commerce import CartItemRequest, OrderPreviewRequest, PlaceOrderRequest
from app.services.cart_service import update_cart_item, view_cart
from app.services.confirmation_service import preview_order as svc_preview_order
from app.services.eta import calculate_eta_minutes, resolve_city_center
from app.services.order_service import (
    cancel_order as svc_cancel_order,
    get_order as svc_get_order,
    place_order as svc_place_order,
)
from app.services.search_service import get_restaurant_menu, search_dishes


def _raise_tool_error(
    *,
    code: str,
    message: str,
    field: str | None = None,
    suggestion: str | None = None,
    details: dict[str, Any] | None = None,
) -> None:
    raise ToolError(
        json.dumps(
            {
                "code": code,
                "message": message,
                "field": field,
                "suggestion": suggestion,
                "details": details or {},
            }
        )
    )


def _from_app_error(exc: AppError) -> ToolError:
    return ToolError(
        json.dumps(
            {
                "code": exc.code,
                "message": exc.message,
                "field": exc.field,
                "suggestion": exc.suggestion,
                "details": exc.details,
            }
        )
    )


async def _load_current_user_and_profile(db: AsyncSession) -> tuple[User, Profile]:
    uid = current_mcp_user_id.get()
    if uid is None:
        _raise_tool_error(code="AUTH_REQUIRED", message="Authenticated MCP bearer context is missing.")
    row = (
        await db.execute(
            select(User, Profile)
            .join(Profile, Profile.user_id == User.id)
            .where(User.id == uid)
        )
    ).first()
    if row is None:
        _raise_tool_error(code="AUTH_REQUIRED", message="Authenticated user profile not found.")
    return row[0], row[1]


def build_mcp_server() -> FastMCP:
    """Create the FastMCP instance with the 8 mandatory commerce tools."""
    mcp = FastMCP(
        name="Twiggy Genie MCP",
        instructions=(
            "Twiggy Genie food discovery, cart management, preview, and simulated order tools. "
            "Identity, dietary rules, allergens, prices, and confirmation hashes are enforced server-side."
        ),
        streamable_http_path="/mcp",
        stateless_http=True,
        json_response=True,
        transport_security=TransportSecuritySettings(enable_dns_rebinding_protection=False),
    )

    @mcp.tool(
        name="search_restaurants",
        description=(
            "Search open restaurants and eligible dishes matching user restrictions, allergens, price, rating, "
            "spice, and ETA. Never returns restaurant descriptions."
        ),
    )
    async def search_restaurants_tool(
        query: str | None = None,
        city: str | None = None,
        cuisine: str | None = None,
        veg: DietType | None = None,
        max_price: int | None = None,
        min_rating: float | None = None,
        max_eta: int | None = None,
        exclude_allergens: list[AllergenType] | None = None,
        min_spice: int | None = None,
        max_spice: int | None = None,
        limit: int = 15,
    ) -> dict[str, Any]:
        if limit < 1 or limit > 25:
            _raise_tool_error(code="INVALID_PARAMETER", message="limit must be between 1 and 25.", field="limit")
        if max_price is not None and max_price <= 0:
            _raise_tool_error(code="INVALID_PARAMETER", message="max_price must be > 0.", field="max_price")

        settings = get_settings()
        session_factory = get_async_sessionmaker()
        try:
            async with session_factory() as db:
                _, profile = await _load_current_user_and_profile(db)
                search_res = await search_dishes(
                    db,
                    profile,
                    settings,
                    q=query,
                    city=city,
                    cuisine=cuisine,
                    diet=veg,
                    exclude_allergens=exclude_allergens,
                    max_price=max_price,
                    min_rating=min_rating,
                    max_eta=max_eta,
                    min_spice=min_spice,
                    max_spice=max_spice,
                    open_only=True,
                    limit=min(60, limit * 3),
                )

                if not search_res.results:
                    return {
                        "restaurants": [],
                        "empty_reason": search_res.empty_reason,
                        "relaxable_suggestions": search_res.relaxable_soft_filters,
                        "fallback_step": search_res.fallback_step,
                        "alternatives": [
                            {
                                "dish_id": alt.id,
                                "restaurant_id": alt.restaurant_id,
                                "restaurant_name": alt.restaurant_name,
                                "name": alt.name,
                                "price": alt.price,
                                "veg_type": alt.veg_type,
                                "allergens": alt.allergens,
                                "eta_minutes": alt.eta_minutes,
                            }
                            for alt in search_res.alternatives[:5]
                        ],
                    }

                rest_ids = list(dict.fromkeys(d.restaurant_id for d in search_res.results))
                rest_rows = (
                    await db.execute(
                        select(
                            Restaurant.id,
                            Restaurant.name,
                            Restaurant.city,
                            Restaurant.cuisine,
                            Restaurant.lat,
                            Restaurant.lng,
                            Restaurant.rating,
                            Restaurant.open_hours,
                            Restaurant.is_open,
                        ).where(Restaurant.id.in_(rest_ids))
                    )
                ).all()
                rest_map = {r.id: r for r in rest_rows}

                if city:
                    t_city, c_lat, c_lng = await resolve_city_center(db, city)
                    same = t_city.lower() == profile.city.lower()
                    u_lat = profile.lat if same else c_lat
                    u_lng = profile.lng if same else c_lng
                else:
                    u_lat, u_lng = profile.lat, profile.lng

                grouped: dict[str, list[dict[str, Any]]] = {}
                for d in search_res.results:
                    grouped.setdefault(d.restaurant_id, []).append(
                        {
                            "dish_id": d.id,
                            "name": d.name,
                            "concept": d.concept_id,
                            "veg_type": d.veg_type,
                            "jain_friendly": d.jain_friendly,
                            "spice_level": d.spice_level,
                            "allergens": d.allergens,
                            "price": d.price,
                            "prep_minutes": d.prep_minutes,
                            "rating": d.rating,
                            "image_url": d.image_url,
                            "matched_by": d.matched_by,
                        }
                    )

                restaurants_out: list[dict[str, Any]] = []
                for rid in rest_ids[:limit]:
                    r = rest_map.get(rid)
                    if r is None:
                        continue
                    dishes_for_r = grouped.get(rid, [])
                    min_prep = min(int(x["prep_minutes"]) for x in dishes_for_r)
                    eta_min = calculate_eta_minutes(
                        min_prep,
                        u_lat,
                        u_lng,
                        float(r.lat),
                        float(r.lng),
                        speed_kmh=settings.eta_speed_kmh,
                    )
                    restaurants_out.append(
                        {
                            "restaurant_id": r.id,
                            "name": r.name,
                            "city": r.city,
                            "cuisine": r.cuisine,
                            "rating": float(r.rating) if r.rating is not None else None,
                            "open_hours": r.open_hours,
                            "is_open": bool(r.is_open),
                            "eta_minutes": eta_min,
                            "eta_basis": search_res.eta_basis,
                            "matching_dishes": dishes_for_r,
                        }
                    )

                return {
                    "restaurants": restaurants_out,
                    "empty_reason": None,
                    "relaxable_suggestions": [],
                }
        except AppError as exc:
            raise _from_app_error(exc) from exc

    @mcp.tool(
        name="get_menu",
        description="Get a restaurant's menu with live dietary/allergen eligibility badges and ETA. Never exposes descriptions.",
    )
    async def get_menu_tool(restaurant_id: str) -> dict[str, Any]:
        settings = get_settings()
        session_factory = get_async_sessionmaker()
        try:
            async with session_factory() as db:
                _, profile = await _load_current_user_and_profile(db)
                menu = await get_restaurant_menu(db, restaurant_id, profile, settings)
                r = menu.restaurant
                return {
                    "restaurant_id": r.id,
                    "name": r.name,
                    "city": r.city,
                    "cuisine": r.cuisine,
                    "rating": r.rating,
                    "open_hours": r.open_hours,
                    "is_open": r.is_open,
                    "eta_minutes": r.eta_minutes,
                    "eta_basis": menu.eta_basis,
                    "hours_warning": menu.hours_warning,
                    "dishes": [
                        {
                            "dish_id": d.id,
                            "name": d.name,
                            "concept": d.concept_id,
                            "veg_type": d.veg_type,
                            "jain_friendly": d.jain_friendly,
                            "spice_level": d.spice_level,
                            "allergens": d.allergens,
                            "price": d.price,
                            "prep_minutes": d.prep_minutes,
                            "rating": d.rating,
                            "is_available": d.is_available,
                            "image_url": d.image_url,
                            "allowed": d.allowed,
                            "blocked_reasons": d.blocked_reasons,
                        }
                        for d in menu.dishes
                    ],
                }
        except AppError as exc:
            raise _from_app_error(exc) from exc

    @mcp.tool(
        name="add_to_cart",
        description=(
            "Add, increment, set quantity, remove (mode='set', quantity=0), or replace restaurant (replace=true) "
            "for the authenticated user's cart."
        ),
    )
    async def add_to_cart_tool(
        dish_id: str,
        quantity: int,
        mode: Literal["add", "set"] = "add",
        replace: bool = False,
        exclude_allergens: list[AllergenType] | None = None,
    ) -> dict[str, Any]:
        settings = get_settings()
        try:
            req = CartItemRequest(
                dish_id=dish_id,
                quantity=quantity,
                mode=mode,
                replace=replace,
                order_exclude_allergens=exclude_allergens,
            )
        except ValidationError as exc:
            _raise_tool_error(
                code="INVALID_QUANTITY",
                message=str(exc.errors()[0].get("msg", "Invalid cart item parameters.")),
                field="quantity",
            )

        session_factory = get_async_sessionmaker()
        try:
            async with session_factory() as db:
                user, profile = await _load_current_user_and_profile(db)
                cart = await update_cart_item(db, user, profile, settings, req)
                return {"ok": True, "cart": cart.model_dump(mode="json")}
        except AppError as exc:
            raise _from_app_error(exc) from exc

    @mcp.tool(
        name="view_cart",
        description="Inspect the authenticated user's current cart with live policy revalidation and server totals.",
    )
    async def view_cart_tool() -> dict[str, Any]:
        settings = get_settings()
        session_factory = get_async_sessionmaker()
        try:
            async with session_factory() as db:
                user, profile = await _load_current_user_and_profile(db)
                cart = await view_cart(db, user, profile, settings)
                return {
                    "cart_id": str(cart.cart_id),
                    "restaurant_id": cart.restaurant.id if cart.restaurant else None,
                    "restaurant_name": cart.restaurant.name if cart.restaurant else None,
                    "version": cart.version,
                    "items": [it.model_dump(mode="json") for it in cart.items],
                    "subtotal": cart.subtotal,
                    "total": cart.total,
                    "budget": cart.budget,
                    "over_budget": cart.over_budget,
                    "order_exclude_allergens": cart.order_exclude_allergens,
                    "warnings": cart.warnings,
                }
        except AppError as exc:
            raise _from_app_error(exc) from exc

    @mcp.tool(
        name="preview_order",
        description=(
            "Validate cart eligibility, budget, ETA, address, and cross-contact warnings, and mint a bound "
            "single-use confirmation_id required before calling place_order."
        ),
    )
    async def preview_order_tool(
        max_total: int | None = None,
        exclude_allergens: list[AllergenType] | None = None,
    ) -> dict[str, Any]:
        settings = get_settings()
        try:
            req = OrderPreviewRequest(max_total=max_total, order_exclude_allergens=exclude_allergens)
        except ValidationError as exc:
            _raise_tool_error(code="INVALID_PARAMETER", message=str(exc.errors()[0].get("msg", "Invalid preview payload.")))

        session_factory = get_async_sessionmaker()
        try:
            async with session_factory() as db:
                user, profile = await _load_current_user_and_profile(db)
                prev = await svc_preview_order(db, user, profile, settings, req)
                return {
                    "valid": prev.valid,
                    "confirmation_id": prev.confirmation_id,
                    "expires_at": prev.expires_at.isoformat(),
                    "cart_version": prev.cart_version,
                    "snapshot_hash": prev.snapshot_hash,
                    "restaurant_id": prev.restaurant.id,
                    "restaurant_name": prev.restaurant.name,
                    "items": [it.model_dump(mode="json") for it in prev.items],
                    "subtotal": prev.subtotal,
                    "total": prev.total,
                    "eta_minutes": prev.eta_minutes,
                    "eta_basis": prev.eta_basis,
                    "address_summary": prev.address_summary,
                    "diet_allergen_summary": prev.diet_allergen_summary,
                    "cross_contact_warning": prev.cross_contact_warning,
                    "requires_ack": prev.requires_ack,
                    "warnings": prev.warnings,
                }
        except AppError as exc:
            raise _from_app_error(exc) from exc

    @mcp.tool(
        name="place_order",
        description=(
            "Place an order atomically by consuming a valid, unexpired confirmation_id obtained from preview_order. "
            "Requires explicit acknowledgement flags (e.g. 'high_value' above Rs 2000, 'over_budget')."
        ),
    )
    async def place_order_tool(
        confirmation_id: str,
        acknowledge: list[str] | None = None,
        idempotency_key: str | None = None,
    ) -> dict[str, Any]:
        settings = get_settings()
        try:
            req = PlaceOrderRequest(
                confirmation_id=confirmation_id,
                acknowledge=acknowledge or [],
                idempotency_key=idempotency_key,
            )
        except ValidationError as exc:
            _raise_tool_error(code="INVALID_PARAMETER", message=str(exc.errors()[0].get("msg", "Invalid confirmation_id.")))

        session_factory = get_async_sessionmaker()
        try:
            async with session_factory() as db:
                user, profile = await _load_current_user_and_profile(db)
                order_out, _ = await svc_place_order(db, user, profile, settings, req)
                return {
                    "order_id": str(order_out.order_id),
                    "order_number": order_out.order_number,
                    "status": order_out.status,
                    "awaiting_app_approval": order_out.awaiting_app_approval,
                    "restaurant_id": order_out.restaurant_id,
                    "restaurant_name": order_out.restaurant_name,
                    "items": [it.model_dump(mode="json") for it in order_out.items],
                    "subtotal": order_out.subtotal,
                    "total": order_out.total,
                    "eta_minutes": order_out.eta_minutes,
                    "eta_basis": order_out.eta_basis,
                    "placed_at": order_out.placed_at.isoformat(),
                    "simulated": True,
                }
        except AppError as exc:
            raise _from_app_error(exc) from exc

    @mcp.tool(
        name="track_order",
        description="Track an order owned by the authenticated user and catch up any overdue simulated lifecycle stages.",
    )
    async def track_order_tool(order_id: str) -> dict[str, Any]:
        try:
            oid = uuid.UUID(order_id)
        except ValueError:
            _raise_tool_error(code="NOT_FOUND", message="Order not found.", field="order_id")

        session_factory = get_async_sessionmaker()
        try:
            async with session_factory() as db:
                user, _ = await _load_current_user_and_profile(db)
                order_out = await svc_get_order(db, user, oid)
                return {
                    "order_id": str(order_out.order_id),
                    "order_number": order_out.order_number,
                    "status": order_out.status,
                    "awaiting_app_approval": order_out.awaiting_app_approval,
                    "restaurant_id": order_out.restaurant_id,
                    "restaurant_name": order_out.restaurant_name,
                    "subtotal": order_out.subtotal,
                    "total": order_out.total,
                    "eta_minutes": order_out.eta_minutes,
                    "eta_basis": order_out.eta_basis,
                    "simulated": True,
                    "placed_at": order_out.placed_at.isoformat(),
                    "cancelled_at": order_out.cancelled_at.isoformat() if order_out.cancelled_at else None,
                    "cancel_reason": order_out.cancel_reason,
                    "events": [ev.model_dump(mode="json") for ev in order_out.events],
                }
        except AppError as exc:
            raise _from_app_error(exc) from exc

    @mcp.tool(
        name="cancel_order",
        description="Cancel an owned order if it is still in PLACED or ACCEPTED status.",
    )
    async def cancel_order_tool(
        order_id: str,
        reason: str | None = None,
    ) -> dict[str, Any]:
        try:
            oid = uuid.UUID(order_id)
        except ValueError:
            _raise_tool_error(code="NOT_FOUND", message="Order not found.", field="order_id")

        session_factory = get_async_sessionmaker()
        try:
            async with session_factory() as db:
                user, _ = await _load_current_user_and_profile(db)
                order_out = await svc_cancel_order(db, user, oid, reason=reason)
                note = order_out.events[-1].note if order_out.events else "Order cancelled."
                return {
                    "order_id": str(order_out.order_id),
                    "order_number": order_out.order_number,
                    "status": order_out.status,
                    "cancelled_at": order_out.cancelled_at.isoformat() if order_out.cancelled_at else None,
                    "note": note,
                }
        except AppError as exc:
            raise _from_app_error(exc) from exc

    return mcp
