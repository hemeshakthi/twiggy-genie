import React from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import {
  AlertTriangle,
  Bell,
  Bookmark,
  Brain,
  CloudRain,
  Clock,
  ExternalLink,
  Heart,
  Info,
  ShoppingBag,
  Sparkles,
  Store,
  Sun,
  Trash2,
} from "lucide-react";
import { Link, useNavigate } from "react-router-dom";
import { DishCard, ErrorBanner, LoadingCards } from "../components/ui/Primitives";
import { useAppState } from "../context/AppStateContext";
import { apiRequest, ApiClientError } from "../lib/api";
import { formatInr, formatIstTime } from "../lib/format";
import type {
  FavouritesListOut,
  MemoryListOut,
  NoticesListOut,
  OrderOut,
  SavedMealOut,
  SuggestionsResponse,
} from "../lib/types";

export function MemoryPage() {
  const qc = useQueryClient();
  const navigate = useNavigate();
  const { profile, showToast } = useAppState();

  const memQuery = useQuery({
    queryKey: ["memory"],
    queryFn: () => apiRequest<MemoryListOut>("/api/memory"),
  });

  const deleteOneMut = useMutation({
    mutationFn: (id: string) =>
      apiRequest<{ ok: boolean }>(`/api/memory/${id}`, { method: "DELETE" }),
    onSuccess: async () => {
      await qc.invalidateQueries({ queryKey: ["memory"] });
      showToast("ok", "Preference memory deleted.");
    },
  });

  const clearAllMut = useMutation({
    mutationFn: () => apiRequest<{ ok: boolean }>("/api/memory", { method: "DELETE" }),
    onSuccess: async () => {
      await qc.invalidateQueries({ queryKey: ["memory"] });
      showToast("ok", "All learned preference memories cleared.");
    },
  });

  const loadUsualMut = useMutation({
    mutationFn: ({ id, replace }: { id: string; replace: boolean }) =>
      apiRequest<{ warnings?: string[] }>(`/api/memory/${id}/load`, {
        method: "POST",
        body: JSON.stringify({ replace }),
      }),
    onSuccess: async (data) => {
      await qc.invalidateQueries({ queryKey: ["cart"] });
      const warn = data.warnings?.length ? ` (${data.warnings.join(" ")})` : "";
      showToast("ok", `Loaded your usual into cart!${warn}`);
      navigate("/cart");
    },
    onError: (err, vars) => {
      if (err instanceof ApiClientError && err.code === "CART_CONFLICT" && !vars.replace) {
        if (
          window.confirm(
            "Your cart currently holds dishes from another restaurant. Replace your cart with this usual order?"
          )
        ) {
          loadUsualMut.mutate({ id: vars.id, replace: true });
        }
        return;
      }
      showToast("error", err instanceof ApiClientError ? err.message : "Could not load usual.");
    },
  });

  const data = memQuery.data;
  const memories = data?.memories || [];

  return (
    <div className="mx-auto max-w-3xl space-y-5">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <h1 className="flex items-center gap-2 text-2xl font-extrabold text-[#17211C]">
          <Brain className="h-6 w-6 text-[#1F6B4A]" aria-hidden="true" />
          Genie Preferences & Memory
        </h1>
        {memories.length > 0 && (
          <button
            type="button"
            disabled={clearAllMut.isPending}
            onClick={() => clearAllMut.mutate()}
            className="inline-flex min-h-[40px] items-center gap-1.5 rounded-xl border border-[#A8322A]/40 px-3.5 text-xs font-semibold text-[#A8322A] hover:bg-[#FDF1F0] disabled:opacity-50"
          >
            <Trash2 className="h-3.5 w-3.5" />
            {clearAllMut.isPending ? "Clearing..." : "Clear All Memory"}
          </button>
        )}
      </div>

      <section className="rounded-2xl border border-[#D7DDD9] bg-white p-5 space-y-3 text-sm">
        <p className="font-bold text-[#17211C]">
          Locked Profile Guardrails (Always Take Precedence)
        </p>
        <p className="text-xs text-[#56635C]">
          Diet: <strong className="uppercase">{profile?.diet}</strong> • City:{" "}
          <strong>{profile?.city}</strong> • Allergens:{" "}
          <strong>
            {profile?.allergens.length ? profile.allergens.join(", ") : "None"}
          </strong>
          . Learned memories never weaken diet or allergen exclusions.
        </p>
        <Link
          to="/profile"
          className="inline-flex min-h-[40px] items-center rounded-xl bg-[#1F6B4A] px-4 text-xs font-semibold text-white hover:bg-[#18543A]"
        >
          Manage Profile Restrictions →
        </Link>
      </section>

      {memQuery.isLoading && <div className="h-40 animate-pulse rounded-2xl bg-[#F1EFE8]" />}
      {memQuery.isError && (
        <ErrorBanner
          message="Could not load learned memories."
          onRetry={() => void memQuery.refetch()}
        />
      )}

      {data && memories.length === 0 && (
        <section className="rounded-2xl border border-dashed border-[#D7DDD9] bg-[#FAF8F3] p-6 text-sm text-[#56635C]">
          <p className="font-bold text-[#17211C]">Nothing learned yet</p>
          <p className="mt-1 text-xs tabular-nums">
            Twiggy only suggests a &ldquo;usual&rdquo; after at least{" "}
            <strong>{data.min_orders_required}</strong> similar non-cancelled orders at the
            same restaurant (currently <strong>{data.total_completed_orders}</strong>{" "}
            completed order(s)).
          </p>
        </section>
      )}

      <ul className="space-y-4">
        {memories.map((mem) => (
          <li
            key={mem.id}
            className="rounded-2xl border border-[#D7DDD9] bg-white p-5 space-y-3"
          >
            <div className="flex flex-wrap items-start justify-between gap-3">
              <div>
                <div className="flex flex-wrap items-center gap-2">
                  <span className="rounded-full bg-[#EEF7F2] px-2.5 py-0.5 text-[11px] font-bold text-[#1F6B4A]">
                    Your Usual ({mem.sample_count} orders)
                  </span>
                  {mem.price_changed && (
                    <span className="rounded-full bg-[#FFF1CC] px-2.5 py-0.5 text-[11px] font-bold text-[#6B4A00]">
                      Menu price updated
                    </span>
                  )}
                  {!mem.eligible_all && (
                    <span className="rounded-full bg-[#FDF1F0] px-2.5 py-0.5 text-[11px] font-bold text-[#A8322A]">
                      Blocked / Unavailable under current rules
                    </span>
                  )}
                </div>
                <h2 className="mt-1.5 text-base font-bold text-[#17211C]">
                  {mem.restaurant_name}
                </h2>
                <p className="text-xs text-[#56635C]">
                  Updated {formatIstTime(mem.updated_at)} • Current total{" "}
                  <strong className="tabular-nums">{formatInr(mem.total_current_price)}</strong>
                </p>
              </div>

              <div className="flex flex-wrap items-center gap-2">
                <button
                  type="button"
                  disabled={!mem.eligible_all || loadUsualMut.isPending}
                  onClick={() => loadUsualMut.mutate({ id: mem.id, replace: false })}
                  className="inline-flex min-h-[40px] items-center gap-1.5 rounded-xl bg-[#1F6B4A] px-4 text-xs font-semibold text-white hover:bg-[#18543A] disabled:cursor-not-allowed disabled:bg-[#D7DDD9] disabled:text-[#56635C]"
                >
                  <ShoppingBag className="h-3.5 w-3.5" />
                  Order Usual
                </button>
                <button
                  type="button"
                  aria-label={`Delete memory for ${mem.restaurant_name}`}
                  disabled={deleteOneMut.isPending}
                  onClick={() => deleteOneMut.mutate(mem.id)}
                  className="inline-flex min-h-[40px] items-center gap-1 rounded-xl border border-[#D7DDD9] px-3 text-xs font-semibold text-[#A8322A] hover:bg-[#FDF1F0]"
                >
                  <Trash2 className="h-3.5 w-3.5" />
                  Delete
                </button>
              </div>
            </div>

            <ul className="divide-y divide-[#F1EFE8] border-t border-[#F1EFE8] text-xs">
              {mem.items.map((it) => (
                <li key={it.dish_id} className="flex flex-wrap items-center justify-between gap-2 py-2">
                  <span>
                    <strong>{it.quantity}×</strong> {it.dish_name}{" "}
                    {!it.eligible && (
                      <span className="ml-1 font-bold text-[#A8322A]">
                        ({it.blocked_reasons.join(", ")})
                      </span>
                    )}
                  </span>
                  <span className="font-semibold tabular-nums">
                    {it.current_unit_price !== null
                      ? `${formatInr(it.current_unit_price)} each`
                      : "Unavailable"}
                  </span>
                </li>
              ))}
            </ul>

            {mem.blocked_summary && (
              <p className="flex items-start gap-1.5 rounded-lg bg-[#FDF1F0] px-3 py-2 text-xs font-medium text-[#A8322A]">
                <AlertTriangle className="mt-0.5 h-3.5 w-3.5 shrink-0" />
                <span>{mem.blocked_summary}</span>
              </p>
            )}

            <div className="flex flex-wrap items-center gap-1.5 text-[11px] text-[#56635C]">
              <span>Derived from orders:</span>
              {mem.source_order_ids.map((oid, idx) => (
                <Link
                  key={oid}
                  to={`/orders/${oid}`}
                  className="rounded bg-[#F1EFE8] px-2 py-0.5 font-mono font-semibold text-[#1F6B4A] hover:underline"
                >
                  {mem.source_order_numbers[idx] || oid.slice(0, 8)}
                </Link>
              ))}
            </div>
          </li>
        ))}
      </ul>
    </div>
  );
}

export function SavedPage() {
  const qc = useQueryClient();
  const navigate = useNavigate();
  const { cart, addToCart, addMutating, isOnline, showToast } = useAppState();

  const mealsQuery = useQuery({
    queryKey: ["saved-meals"],
    queryFn: () => apiRequest<SavedMealOut[]>("/api/saved-meals"),
  });

  const favQuery = useQuery({
    queryKey: ["favourites"],
    queryFn: () => apiRequest<FavouritesListOut>("/api/favourites"),
  });

  const ordersQuery = useQuery({
    queryKey: ["orders"],
    queryFn: () => apiRequest<OrderOut[]>("/api/orders"),
  });

  const loadMealMut = useMutation({
    mutationFn: ({ id, replace }: { id: string; replace: boolean }) =>
      apiRequest<{ warnings?: string[] }>(`/api/saved-meals/${id}/load`, {
        method: "POST",
        body: JSON.stringify({ replace }),
      }),
    onSuccess: async (data) => {
      await qc.invalidateQueries({ queryKey: ["cart"] });
      const warn = data.warnings?.length ? ` (${data.warnings.join(" ")})` : "";
      showToast("ok", `Loaded saved meal into cart!${warn}`);
      navigate("/cart");
    },
    onError: (err, vars) => {
      if (err instanceof ApiClientError && err.code === "CART_CONFLICT" && !vars.replace) {
        if (window.confirm("Replace your current cart with this saved meal?")) {
          loadMealMut.mutate({ id: vars.id, replace: true });
        }
        return;
      }
      showToast("error", err instanceof ApiClientError ? err.message : "Could not load saved meal.");
    },
  });

  const deleteMealMut = useMutation({
    mutationFn: (id: string) => apiRequest<{ ok: boolean }>(`/api/saved-meals/${id}`, { method: "DELETE" }),
    onSuccess: async () => {
      await qc.invalidateQueries({ queryKey: ["saved-meals"] });
      showToast("ok", "Saved meal deleted.");
    },
  });

  const removeFavMut = useMutation({
    mutationFn: ({ type, id }: { type: "dish" | "restaurant"; id: string }) =>
      apiRequest<{ ok: boolean }>(`/api/favourites/${type}/${id}`, { method: "DELETE" }),
    onSuccess: async () => {
      await qc.invalidateQueries({ queryKey: ["favourites"] });
      showToast("ok", "Removed from favourites.");
    },
  });

  const cartQtyMap = new Map((cart?.items || []).map((i) => [i.dish_id, i.quantity]));
  const savedMeals = mealsQuery.data || [];
  const favDishes = favQuery.data?.dishes || [];
  const favRestaurants = favQuery.data?.restaurants || [];

  return (
    <div className="mx-auto max-w-5xl space-y-6">
      <h1 className="flex items-center gap-2 text-2xl font-extrabold text-[#17211C]">
        <Heart className="h-6 w-6 text-[#1F6B4A]" aria-hidden="true" />
        Saved Meals, Favourites & Reorder
      </h1>

      {/* EX2: Saved Meal Combinations */}
      <section className="rounded-2xl border border-[#D7DDD9] bg-white p-5 space-y-3">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <h2 className="flex items-center gap-2 text-sm font-extrabold text-[#17211C]">
            <Bookmark className="h-4 w-4 text-[#1F6B4A]" aria-hidden="true" />
            Saved Meal Combinations
          </h2>
          <Link to="/cart" className="text-xs font-semibold text-[#1F6B4A] hover:underline">
            Save from Cart →
          </Link>
        </div>
        {savedMeals.length === 0 ? (
          <p className="rounded-xl border border-dashed border-[#D7DDD9] bg-[#FAF8F3] p-4 text-xs text-[#56635C]">
            No saved meal combinations yet. Build a cart and click &ldquo;Save Meal Combo&rdquo; on
            the Cart page.
          </p>
        ) : (
          <ul className="space-y-3">
            {savedMeals.map((meal) => (
              <li
                key={meal.id}
                className="rounded-xl border border-[#D7DDD9] bg-[#FAF8F3]/60 p-4 space-y-2 text-xs"
              >
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <div>
                    <div className="flex flex-wrap items-center gap-2">
                      <span className="text-sm font-extrabold text-[#17211C]">{meal.name}</span>
                      {!meal.eligible_all && (
                        <span className="rounded-full bg-[#FDF1F0] px-2 py-0.5 text-[11px] font-bold text-[#A8322A]">
                          Restricted / Closed
                        </span>
                      )}
                    </div>
                    <p className="text-[#56635C]">
                      {meal.restaurant_name} • Current total{" "}
                      <strong className="tabular-nums">{formatInr(meal.total_current_price)}</strong>
                    </p>
                  </div>
                  <div className="flex items-center gap-2">
                    <button
                      type="button"
                      disabled={!isOnline || !meal.eligible_all || loadMealMut.isPending}
                      onClick={() => loadMealMut.mutate({ id: meal.id, replace: false })}
                      className="min-h-[38px] rounded-xl bg-[#1F6B4A] px-3.5 font-semibold text-white hover:bg-[#18543A] disabled:bg-[#D7DDD9] disabled:text-[#56635C]"
                    >
                      Load Meal
                    </button>
                    <button
                      type="button"
                      aria-label={`Delete saved meal ${meal.name}`}
                      disabled={!isOnline || deleteMealMut.isPending}
                      onClick={() => deleteMealMut.mutate(meal.id)}
                      className="min-h-[38px] rounded-xl border border-[#D7DDD9] px-3 font-semibold text-[#A8322A] hover:bg-[#FDF1F0]"
                    >
                      Delete
                    </button>
                  </div>
                </div>
                <p className="text-[#17211C]">
                  {meal.items.map((it) => `${it.quantity}× ${it.dish_name}`).join(", ")}
                </p>
                {meal.blocked_summary && (
                  <p className="font-semibold text-[#A8322A]">{meal.blocked_summary}</p>
                )}
              </li>
            ))}
          </ul>
        )}
      </section>

      {/* EX1: Favourite Restaurants */}
      <section className="rounded-2xl border border-[#D7DDD9] bg-white p-5 space-y-3">
        <h2 className="flex items-center gap-2 text-sm font-extrabold text-[#17211C]">
          <Store className="h-4 w-4 text-[#1F6B4A]" aria-hidden="true" />
          Favourite Restaurants ({favRestaurants.length})
        </h2>
        {favRestaurants.length === 0 ? (
          <p className="text-xs text-[#56635C]">
            Save restaurants from any menu page to pin them here.
          </p>
        ) : (
          <ul className="divide-y divide-[#F1EFE8]">
            {favRestaurants.map(({ restaurant: r }) => (
              <li key={r.id} className="flex flex-wrap items-center justify-between gap-2 py-2.5 text-xs">
                <div>
                  <Link to={`/r/${r.id}`} className="text-sm font-bold text-[#1F6B4A] hover:underline">
                    {r.name}
                  </Link>
                  <p className="text-[#56635C]">
                    {r.city} • {r.cuisine} • {r.is_open ? "Open" : "Closed"} • ~{r.eta_minutes} min
                  </p>
                </div>
                <div className="flex items-center gap-2">
                  <Link
                    to={`/r/${r.id}`}
                    className="inline-flex min-h-[36px] items-center rounded-lg border border-[#D7DDD9] px-3 font-semibold text-[#17211C] hover:border-[#1F6B4A]"
                  >
                    Menu →
                  </Link>
                  <button
                    type="button"
                    aria-label={`Remove ${r.name} from favourites`}
                    disabled={!isOnline}
                    onClick={() => removeFavMut.mutate({ type: "restaurant", id: r.id })}
                    className="min-h-[36px] rounded-lg px-2 font-semibold text-[#A8322A] hover:bg-[#FDF1F0]"
                  >
                    Remove
                  </button>
                </div>
              </li>
            ))}
          </ul>
        )}
      </section>

      {/* EX1: Favourite Dishes */}
      <section className="rounded-2xl border border-[#D7DDD9] bg-white p-5 space-y-3">
        <h2 className="text-sm font-extrabold text-[#17211C]">
          Favourite Dishes ({favDishes.length})
        </h2>
        {favDishes.length === 0 ? (
          <p className="text-xs text-[#56635C]">
            Tap the heart button on any dish in Search or a Restaurant Menu to save it here.
          </p>
        ) : (
          <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
            {favDishes.map(({ dish }) => (
              <DishCard
                key={dish.id}
                dish={dish}
                cartQty={cartQtyMap.get(dish.id) || 0}
                disabled={!isOnline || addMutating}
                isFavourite
                onToggleFavourite={() => removeFavMut.mutate({ type: "dish", id: dish.id })}
                onAdd={() => void addToCart({ dishId: dish.id, dishName: dish.name, quantity: 1 })}
                onSetQty={(q) =>
                  void addToCart({ dishId: dish.id, dishName: dish.name, quantity: q, mode: "set" })
                }
              />
            ))}
          </div>
        )}
      </section>

      <section className="rounded-2xl border border-[#D7DDD9] bg-white p-5 space-y-3">
        <h2 className="text-sm font-bold text-[#17211C]">Reorder From Past Orders</h2>
        {(ordersQuery.data || []).length === 0 ? (
          <p className="text-xs text-[#56635C]">
            No completed orders yet. Once you place an order, it appears here for one-tap
            reorder.
          </p>
        ) : (
          <ul className="divide-y divide-[#F1EFE8]">
            {(ordersQuery.data || []).slice(0, 5).map((o) => (
              <li key={o.order_id} className="flex items-center justify-between py-2.5 text-sm">
                <div>
                  <p className="font-bold text-[#17211C]">{o.restaurant_name}</p>
                  <p className="text-xs text-[#56635C]">
                    {o.items.map((i) => `${i.quantity}× ${i.dish_name}`).join(", ")}
                  </p>
                </div>
                <button
                  type="button"
                  disabled={!isOnline}
                  onClick={() => {
                    o.items.forEach((item) => {
                      void addToCart({
                        dishId: item.dish_id,
                        dishName: item.dish_name,
                        quantity: item.quantity,
                      });
                    });
                  }}
                  className="min-h-[38px] rounded-xl bg-[#1F6B4A] px-3 text-xs font-semibold text-white hover:bg-[#18543A] disabled:bg-[#D7DDD9] disabled:text-[#56635C]"
                >
                  Re-add
                </button>
              </li>
            ))}
          </ul>
        )}
      </section>
    </div>
  );
}

export function SuggestionsPage() {
  const qc = useQueryClient();
  const { profile, cart, addToCart, addMutating, showToast } = useAppState();

  const sugQuery = useQuery({
    queryKey: ["suggestions", profile?.city, profile?.diet],
    queryFn: () => apiRequest<SuggestionsResponse>("/api/suggestions"),
    enabled: Boolean(profile),
  });

  const optOutMut = useMutation({
    mutationFn: (optOut: boolean) =>
      apiRequest<{ suggestions_opt_out: boolean }>("/api/suggestions/opt-out", {
        method: "POST",
        body: JSON.stringify({ opt_out: optOut }),
      }),
    onSuccess: async (res) => {
      await qc.invalidateQueries({ queryKey: ["suggestions"] });
      showToast(
        "ok",
        res.suggestions_opt_out
          ? "Weather personalization turned off (time-only suggestions active)."
          : "Weather context personalization enabled."
      );
    },
    onError: () => {
      showToast("error", "Could not update weather personalization setting.");
    },
  });

  const data = sugQuery.data;

  return (
    <div className="mx-auto max-w-6xl space-y-5">
      <div className="flex flex-wrap items-start justify-between gap-4">
        <div>
          <h1 className="flex items-center gap-2 text-2xl font-extrabold text-[#17211C]">
            <Sparkles className="h-6 w-6 text-[#1F6B4A]" aria-hidden="true" />
            Smart Meal Suggestions
          </h1>
          <p className="mt-1 text-sm text-[#56635C]">
            IST time-of-day and weather-ranked picks in {profile?.city} — strictly honoring your{" "}
            <strong className="uppercase">{profile?.diet}</strong> profile, allergens, and budget.
          </p>
        </div>

        {data && (
          <button
            type="button"
            disabled={optOutMut.isPending}
            onClick={() => optOutMut.mutate(!data.weather_opted_out)}
            className="inline-flex min-h-[42px] items-center gap-2 rounded-xl border border-[#D7DDD9] bg-white px-4 text-xs font-bold text-[#17211C] hover:border-[#1F6B4A] disabled:opacity-50"
          >
            {data.weather_opted_out ? "Enable Weather Context" : "Opt Out of Weather Context"}
          </button>
        )}
      </div>

      {data && (
        <section className="grid gap-3 rounded-2xl border border-[#D7DDD9] bg-white p-4 sm:grid-cols-2">
          <div className="flex items-start gap-3">
            <Clock className="mt-0.5 h-5 w-5 shrink-0 text-[#1F6B4A]" aria-hidden="true" />
            <div>
              <p className="text-xs font-extrabold uppercase tracking-wide text-[#1F6B4A]">
                IST Meal Window
              </p>
              <p className="text-sm font-bold text-[#17211C]">{data.meal_period_label}</p>
              <p className="text-xs text-[#56635C]">{data.ist_time}</p>
            </div>
          </div>

          <div className="flex items-start gap-3">
            {data.weather?.is_raining ? (
              <CloudRain className="mt-0.5 h-5 w-5 shrink-0 text-[#1F6B4A]" aria-hidden="true" />
            ) : (
              <Sun className="mt-0.5 h-5 w-5 shrink-0 text-[#F2B441]" aria-hidden="true" />
            )}
            <div>
              {data.weather ? (
                <>
                  <p className="text-xs font-extrabold uppercase tracking-wide text-[#1F6B4A]">
                    Live Weather • {data.weather.city}
                  </p>
                  <p className="text-sm font-bold text-[#17211C] tabular-nums">
                    {data.weather.condition}, {Math.round(data.weather.temp_c)}°C
                  </p>
                  <p className="text-[11px] text-[#56635C]">
                    Source:{" "}
                    <a
                      href={data.weather.attribution_url}
                      target="_blank"
                      rel="noopener noreferrer"
                      className="inline-flex items-center gap-0.5 font-semibold text-[#1F6B4A] hover:underline"
                    >
                      {data.weather.provider}
                      <ExternalLink className="h-3 w-3" aria-hidden="true" />
                    </a>
                  </p>
                </>
              ) : (
                <>
                  <p className="text-xs font-extrabold uppercase tracking-wide text-[#56635C]">
                    Time-Only Fallback Active
                  </p>
                  <p className="text-xs text-[#17211C]">
                    {data.weather_unavailable_reason ||
                      "Showing IST time-of-day suggestions only."}
                  </p>
                </>
              )}
            </div>
          </div>
        </section>
      )}

      {sugQuery.isLoading && <LoadingCards count={6} />}
      {sugQuery.isError && (
        <ErrorBanner
          message="Could not fetch suggestions."
          onRetry={() => void sugQuery.refetch()}
        />
      )}

      {data && (
        <>
          <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
            {data.suggestions.map((item) => (
              <div key={item.dish.id} className="flex flex-col gap-2">
                <div className="rounded-xl border border-[#1F6B4A]/20 bg-[#EEF7F2] px-3 py-1.5 text-[11px] font-semibold text-[#1F6B4A]">
                  Why suggested: {item.why_suggested}
                </div>
                <DishCard
                  dish={item.dish}
                  cartQty={cart?.items.find((i) => i.dish_id === item.dish.id)?.quantity ?? 0}
                  disabled={addMutating}
                  onAdd={() =>
                    void addToCart({
                      dishId: item.dish.id,
                      dishName: item.dish.name,
                      quantity: 1,
                    })
                  }
                  onSetQty={(q) =>
                    void addToCart({
                      dishId: item.dish.id,
                      dishName: item.dish.name,
                      quantity: q,
                      mode: "set",
                    })
                  }
                />
              </div>
            ))}
          </div>

          <p className="rounded-xl bg-[#FAF8F3] px-4 py-2.5 text-xs text-[#56635C]">
            {data.disclaimer}
          </p>
        </>
      )}
    </div>
  );
}

export function NoticesPage() {
  const qc = useQueryClient();
  const { showToast, isOnline } = useAppState();
  const noticesQuery = useQuery({
    queryKey: ["notices"],
    queryFn: () => apiRequest<NoticesListOut>("/api/notices"),
  });

  const dismissMut = useMutation({
    mutationFn: (key: string) =>
      apiRequest<{ ok: boolean }>(`/api/notices/${encodeURIComponent(key)}/dismiss`, {
        method: "POST",
      }),
    onSuccess: async () => {
      await qc.invalidateQueries({ queryKey: ["notices"] });
      showToast("ok", "Notice dismissed.");
    },
  });

  const notices = noticesQuery.data?.notices || [];

  return (
    <div className="mx-auto max-w-3xl space-y-5">
      <h1 className="flex items-center gap-2 text-2xl font-extrabold text-[#17211C]">
        <Info className="h-6 w-6 text-[#1F6B4A]" aria-hidden="true" />
        Data Sources, Safety & Disclaimers
      </h1>

      <section className="rounded-2xl border border-[#D7DDD9] bg-white p-5 space-y-3">
        <h2 className="flex items-center gap-2 text-sm font-extrabold text-[#17211C]">
          <Bell className="h-4 w-4 text-[#1F6B4A]" aria-hidden="true" />
          Live Activity & Order Notices ({notices.length})
        </h2>
        {noticesQuery.isLoading ? (
          <div className="h-20 animate-pulse rounded-xl bg-[#F1EFE8]" />
        ) : notices.length === 0 ? (
          <p className="text-xs text-[#56635C]">
            No unread order or group activity notices right now.
          </p>
        ) : (
          <ul className="divide-y divide-[#F1EFE8]">
            {notices.map((n) => (
              <li key={n.notice_key} className="flex flex-wrap items-start justify-between gap-3 py-2.5 text-xs">
                <div>
                  <p className="font-bold text-[#17211C]">{n.title}</p>
                  <p className="text-[#56635C]">{n.body}</p>
                  <p className="mt-0.5 text-[11px] text-[#56635C]">{formatIstTime(n.occurred_at)}</p>
                </div>
                <div className="flex items-center gap-2">
                  <Link
                    to={n.link_path}
                    className="inline-flex min-h-[34px] items-center rounded-lg border border-[#D7DDD9] px-2.5 font-semibold text-[#1F6B4A] hover:border-[#1F6B4A]"
                  >
                    Open →
                  </Link>
                  <button
                    type="button"
                    disabled={!isOnline || dismissMut.isPending}
                    onClick={() => dismissMut.mutate(n.notice_key)}
                    className="min-h-[34px] rounded-lg px-2.5 font-semibold text-[#56635C] hover:bg-[#F1EFE8]"
                  >
                    Dismiss
                  </button>
                </div>
              </li>
            ))}
          </ul>
        )}
      </section>

      <div className="space-y-4 rounded-2xl border border-[#D7DDD9] bg-white p-6 text-sm text-[#17211C]">
        <section>
          <h2 className="font-bold">1. Allergen & Cross-Contact Notice</h2>
          <p className="mt-1 text-xs text-[#56635C] leading-relaxed">
            Dish allergen labels reflect dataset declarations. Restaurant kitchens may
            share utensils, fryers, and preparation surfaces; cross-contact risk cannot be
            eliminated automatically. Always inspect every order preview carefully.
          </p>
        </section>
        <section>
          <h2 className="font-bold">2. Simulated Order Progression</h2>
          <p className="mt-1 text-xs text-[#56635C] leading-relaxed">
            Twiggy Genie is a food-ordering prototype backed by PostgreSQL. Order statuses
            (<code>PLACED</code> → <code>ACCEPTED</code> → <code>PREPARING</code> →{" "}
            <code>OUT_FOR_DELIVERY</code> → <code>DELIVERED</code>) advance from persisted
            server timestamps. No real payment is charged and no physical courier is
            dispatched.
          </p>
        </section>
        <section>
          <h2 className="font-bold">3. ETA & Operating Hours Basis</h2>
          <p className="mt-1 text-xs text-[#56635C] leading-relaxed">
            Delivery ETAs use Haversine distance from your default saved address (or city
            centre when no address is saved) plus kitchen preparation time. Restaurants
            marked <code>is_open=false</code> cannot accept orders.
          </p>
        </section>
      </div>
    </div>
  );
}

export function NotFoundPage() {
  return (
    <div className="mx-auto max-w-lg rounded-2xl border border-[#D7DDD9] bg-white p-10 text-center">
      <p className="font-mono text-sm font-bold text-[#1F6B4A]">404</p>
      <h1 className="mt-1 text-2xl font-extrabold text-[#17211C]">Page not found</h1>
      <p className="mt-2 text-sm text-[#56635C]">
        That route does not exist inside Twiggy Genie.
      </p>
      <Link
        to="/"
        className="mt-5 inline-flex min-h-[44px] items-center rounded-xl bg-[#1F6B4A] px-5 text-sm font-semibold text-white hover:bg-[#18543A]"
      >
        Back to Home
      </Link>
    </div>
  );
}
