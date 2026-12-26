import React from "react";
import { useQuery } from "@tanstack/react-query";
import {
  Brain,
  Heart,
  Info,
  Sparkles,
  Users,
} from "lucide-react";
import { Link } from "react-router-dom";
import { DishCard, ErrorBanner, LoadingCards } from "../components/ui/Primitives";
import { useAppState } from "../context/AppStateContext";
import { apiRequest } from "../lib/api";
import type { OrderOut, SearchResponse } from "../lib/types";

export function MemoryPage() {
  const { profile } = useAppState();
  return (
    <div className="mx-auto max-w-3xl space-y-5">
      <h1 className="flex items-center gap-2 text-2xl font-extrabold text-[#17211C]">
        <Brain className="h-6 w-6 text-[#1F6B4A]" aria-hidden="true" />
        Genie Preferences & Memory
      </h1>
      <section className="rounded-2xl border border-[#D7DDD9] bg-white p-5 space-y-3 text-sm">
        <p className="font-bold text-[#17211C]">
          Currently enforced server-side restrictions (Profile)
        </p>
        <p className="text-xs text-[#56635C]">
          Diet: <strong>{profile?.diet}</strong> • City: <strong>{profile?.city}</strong> •
          Allergens:{" "}
          <strong>
            {profile?.allergens.length ? profile.allergens.join(", ") : "None"}
          </strong>
        </p>
        <Link
          to="/profile"
          className="inline-flex min-h-[40px] items-center rounded-xl bg-[#1F6B4A] px-4 text-xs font-semibold text-white hover:bg-[#18543A]"
        >
          Manage Profile Restrictions →
        </Link>
      </section>
      <section className="rounded-2xl border border-dashed border-[#D7DDD9] bg-[#FAF8F3] p-6 text-sm text-[#56635C]">
        <p className="font-bold text-[#17211C]">Conversational Habit Memory</p>
        <p className="mt-1 text-xs">
          Long-term learned preference notes (with explicit conflict resolution so soft
          memories never relax hard profile diet or allergen rules) will appear here once
          the persistence bonus module is enabled.
        </p>
      </section>
    </div>
  );
}

export function GroupOrdersPage() {
  return (
    <div className="mx-auto max-w-3xl space-y-5">
      <h1 className="flex items-center gap-2 text-2xl font-extrabold text-[#17211C]">
        <Users className="h-6 w-6 text-[#1F6B4A]" aria-hidden="true" />
        Group Carts & Shared Dining
      </h1>
      <div className="rounded-2xl border border-dashed border-[#D7DDD9] bg-white p-8 text-center space-y-3">
        <Users className="mx-auto h-10 w-10 text-[#1F6B4A]" aria-hidden="true" />
        <h2 className="text-lg font-bold text-[#17211C]">
          No active group cart session
        </h2>
        <p className="mx-auto max-w-md text-xs text-[#56635C]">
          Multi-participant group ordering (intersecting dietary/allergen guardrails across
          every diner) will unlock here once the group-order backend module is connected.
        </p>
        <Link
          to="/cart"
          className="inline-flex min-h-[42px] items-center rounded-xl bg-[#1F6B4A] px-5 text-xs font-semibold text-white hover:bg-[#18543A]"
        >
          Go to Solo Cart
        </Link>
      </div>
    </div>
  );
}

export function SavedPage() {
  const { addToCart } = useAppState();
  const ordersQuery = useQuery({
    queryKey: ["orders"],
    queryFn: () => apiRequest<OrderOut[]>("/api/orders"),
  });

  return (
    <div className="mx-auto max-w-3xl space-y-5">
      <h1 className="flex items-center gap-2 text-2xl font-extrabold text-[#17211C]">
        <Heart className="h-6 w-6 text-[#1F6B4A]" aria-hidden="true" />
        Quick Reorder & Saved Meals
      </h1>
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
                  onClick={() => {
                    o.items.forEach((item) => {
                      void addToCart({
                        dishId: item.dish_id,
                        dishName: item.dish_name,
                        quantity: item.quantity,
                      });
                    });
                  }}
                  className="min-h-[38px] rounded-xl bg-[#1F6B4A] px-3 text-xs font-semibold text-white hover:bg-[#18543A]"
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

function currentMealPeriod(): { label: string; query: string } {
  const hourIst = Number(
    new Intl.DateTimeFormat("en-IN", {
      timeZone: "Asia/Kolkata",
      hour: "numeric",
      hour12: false,
    }).format(new Date())
  );
  if (hourIst < 11) return { label: "Breakfast (IST)", query: "dosa idli" };
  if (hourIst < 16) return { label: "Lunch (IST)", query: "thali biryani" };
  if (hourIst < 19) return { label: "Evening Snacks (IST)", query: "chaat samosa" };
  return { label: "Dinner (IST)", query: "paneer curry biryani" };
}

export function SuggestionsPage() {
  const { profile, cart, addToCart, addMutating } = useAppState();
  const period = currentMealPeriod();

  const sugQuery = useQuery({
    queryKey: ["suggestions", profile?.city, profile?.diet, period.query],
    queryFn: () =>
      apiRequest<SearchResponse>(
        `/api/search?q=${encodeURIComponent(period.query)}&open_only=true&limit=9`
      ),
    enabled: Boolean(profile),
  });

  return (
    <div className="mx-auto max-w-6xl space-y-5">
      <div>
        <h1 className="flex items-center gap-2 text-2xl font-extrabold text-[#17211C]">
          <Sparkles className="h-6 w-6 text-[#1F6B4A]" aria-hidden="true" />
          Meal Suggestions • {period.label}
        </h1>
        <p className="text-sm text-[#56635C]">
          Real eligible dishes in {profile?.city} filtered for your {profile?.diet} profile
          and budget.
        </p>
      </div>

      {sugQuery.isLoading && <LoadingCards count={6} />}
      {sugQuery.isError && (
        <ErrorBanner
          message="Could not fetch suggestions."
          onRetry={() => void sugQuery.refetch()}
        />
      )}

      {sugQuery.data && (
        <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
          {sugQuery.data.results.map((dish) => (
            <DishCard
              key={dish.id}
              dish={dish}
              cartQty={cart?.items.find((i) => i.dish_id === dish.id)?.quantity ?? 0}
              disabled={addMutating}
              onAdd={() =>
                void addToCart({ dishId: dish.id, dishName: dish.name, quantity: 1 })
              }
              onSetQty={(q) =>
                void addToCart({
                  dishId: dish.id,
                  dishName: dish.name,
                  quantity: q,
                  mode: "set",
                })
              }
            />
          ))}
        </div>
      )}
    </div>
  );
}

export function NoticesPage() {
  return (
    <div className="mx-auto max-w-3xl space-y-5">
      <h1 className="flex items-center gap-2 text-2xl font-extrabold text-[#17211C]">
        <Info className="h-6 w-6 text-[#1F6B4A]" aria-hidden="true" />
        Data Sources, Safety & Disclaimers
      </h1>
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
