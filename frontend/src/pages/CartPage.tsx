import React, { useState } from "react";
import { useMutation, useQueryClient } from "@tanstack/react-query";
import {
  AlertTriangle,
  ArrowRight,
  BookmarkPlus,
  Minus,
  Plus,
  ShoppingBag,
  Trash2,
} from "lucide-react";
import { Link } from "react-router-dom";
import {
  AllergenPills,
  DietBadge,
  DishImage,
} from "../components/ui/Primitives";
import { useAppState } from "../context/AppStateContext";
import { apiRequest, ApiClientError } from "../lib/api";
import { formatAllergenLabel, formatInr } from "../lib/format";

export function CartPage() {
  const qc = useQueryClient();
  const { cart, cartLoading, addToCart, addMutating, isOnline, showToast } = useAppState();
  const [mealName, setMealName] = useState("");

  const saveMealMut = useMutation({
    mutationFn: () =>
      apiRequest("/api/saved-meals", {
        method: "POST",
        body: JSON.stringify({ name: mealName.trim(), from_cart: true }),
      }),
    onSuccess: async () => {
      setMealName("");
      await qc.invalidateQueries({ queryKey: ["saved-meals"] });
      showToast("ok", "Meal combination saved! Find it anytime under Saved.");
    },
    onError: (err) => {
      showToast("error", err instanceof ApiClientError ? err.message : "Could not save meal.");
    },
  });

  if (cartLoading) {
    return (
      <div className="mx-auto max-w-3xl space-y-4">
        <div className="h-12 w-48 animate-pulse rounded-xl bg-[#F1EFE8]" />
        <div className="h-56 animate-pulse rounded-2xl bg-[#F1EFE8]" />
      </div>
    );
  }

  if (!cart || cart.items.length === 0) {
    return (
      <div className="mx-auto max-w-2xl rounded-2xl border border-[#D7DDD9] bg-white p-10 text-center">
        <div className="mx-auto flex h-14 w-14 items-center justify-center rounded-2xl bg-[#EEF7F2] text-[#1F6B4A]">
          <ShoppingBag className="h-7 w-7" aria-hidden="true" />
        </div>
        <h1 className="mt-4 text-xl font-extrabold text-[#17211C]">Your cart is empty</h1>
        <p className="mt-1 text-sm text-[#56635C]">
          Browse nearby restaurants or ask Genie to put together a safe, budget-fit meal.
        </p>
        <div className="mt-5 flex flex-wrap justify-center gap-3">
          <Link
            to="/search"
            className="inline-flex min-h-[44px] items-center rounded-xl bg-[#1F6B4A] px-5 text-sm font-semibold text-white hover:bg-[#18543A]"
          >
            Search Dishes
          </Link>
          <Link
            to="/genie"
            className="inline-flex min-h-[44px] items-center rounded-xl border border-[#1F6B4A] px-5 text-sm font-semibold text-[#1F6B4A] hover:bg-[#EEF7F2]"
          >
            Ask Genie
          </Link>
        </div>
      </div>
    );
  }

  const blockedItems = cart.items.filter((i) => !i.eligible);
  const pct = cart.budget > 0 ? Math.min(100, Math.round((cart.total / cart.budget) * 100)) : 0;

  return (
    <div className="mx-auto max-w-3xl space-y-5">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-2xl font-extrabold text-[#17211C]">Your Cart</h1>
          {cart.restaurant && (
            <p className="text-sm text-[#56635C]">
              From{" "}
              <Link
                to={`/r/${cart.restaurant.id}`}
                className="font-bold text-[#1F6B4A] hover:underline"
              >
                {cart.restaurant.name}
              </Link>{" "}
              • {cart.restaurant.city} • ~{cart.restaurant.eta_minutes} min (
              {cart.restaurant.eta_basis})
            </p>
          )}
        </div>
        <span className="rounded-full bg-[#F1EFE8] px-3 py-1 text-xs font-semibold text-[#56635C] tabular-nums">
          Cart v{cart.version}
        </span>
      </div>

      {cart.restaurant && !cart.restaurant.is_open && (
        <div
          role="alert"
          className="rounded-xl border border-[#A8322A]/30 bg-[#FDF1F0] p-4 text-sm text-[#A8322A]"
        >
          <strong>Restaurant is currently closed.</strong> Checkout is blocked while{" "}
          {cart.restaurant.name} has <code>is_open=false</code>.
        </div>
      )}

      {blockedItems.length > 0 && (
        <div
          role="alert"
          className="rounded-xl border border-[#A8322A]/30 bg-[#FDF1F0] p-4 text-sm text-[#A8322A]"
        >
          <strong>{blockedItems.length} item(s) violate your updated restrictions:</strong>{" "}
          Remove blocked items before proceeding to checkout.
        </div>
      )}

      {/* Active restrictions strip */}
      <div className="flex flex-wrap items-center gap-2 rounded-xl border border-[#D7DDD9] bg-white px-4 py-3 text-xs">
        <span className="font-semibold text-[#56635C]">Active cart rules:</span>
        {cart.order_diet_override && (
          <span className="rounded-full bg-[#EEF7F2] px-2.5 py-0.5 font-semibold text-[#1F6B4A]">
            Order diet: {cart.order_diet_override}
          </span>
        )}
        {cart.order_exclude_allergens.length > 0 ? (
          cart.order_exclude_allergens.map((alg) => (
            <span
              key={alg}
              className="rounded-full bg-[#FFF1CC] px-2.5 py-0.5 font-semibold text-[#6B4A00]"
            >
              Order Exclude: {formatAllergenLabel(alg)}
            </span>
          ))
        ) : (
          <span className="text-[#56635C]">Profile defaults enforced</span>
        )}
      </div>

      {/* Items list */}
      <ul className="divide-y divide-[#F1EFE8] rounded-2xl border border-[#D7DDD9] bg-white">
        {cart.items.map((item) => (
          <li key={item.dish_id} className="flex flex-col gap-3 p-4 sm:flex-row sm:items-center">
            <DishImage
              src={item.image_url}
              alt={item.image_alt}
              dishName={item.name}
              square
              className="h-20 w-20 shrink-0"
            />
            <div className="min-w-0 flex-1">
              <div className="flex flex-wrap items-center gap-2">
                <DietBadge vegType={item.veg_type} jainFriendly={item.jain_friendly} />
                {!item.eligible && (
                  <span className="rounded-full bg-[#FDF1F0] px-2 py-0.5 text-[11px] font-bold text-[#A8322A]">
                    Blocked: {item.blocked_reasons.join(", ")}
                  </span>
                )}
              </div>
              <h2 className="mt-1 text-base font-bold text-[#17211C]">{item.name}</h2>
              <p className="text-xs text-[#56635C] tabular-nums">
                {formatInr(item.unit_price)} each
              </p>
              <div className="mt-1.5">
                <AllergenPills allergens={item.allergens} />
              </div>
            </div>

            <div className="flex items-center justify-between gap-4 sm:flex-col sm:items-end">
              <span className="text-base font-extrabold text-[#17211C] tabular-nums">
                {formatInr(item.line_total)}
              </span>
              <div className="flex items-center gap-2">
                <div className="inline-flex items-center rounded-lg border border-[#1F6B4A] bg-[#EEF7F2]">
                  <button
                    type="button"
                    aria-label={`Decrease quantity of ${item.name}`}
                    disabled={addMutating}
                    onClick={() =>
                      void addToCart({
                        dishId: item.dish_id,
                        dishName: item.name,
                        quantity: item.quantity - 1,
                        mode: "set",
                      })
                    }
                    className="flex h-10 w-10 items-center justify-center text-[#1F6B4A] hover:bg-[#1F6B4A]/10"
                  >
                    <Minus className="h-4 w-4" />
                  </button>
                  <span className="min-w-[24px] text-center text-sm font-bold text-[#17211C] tabular-nums">
                    {item.quantity}
                  </span>
                  <button
                    type="button"
                    aria-label={`Increase quantity of ${item.name}`}
                    disabled={addMutating || !item.eligible}
                    onClick={() =>
                      void addToCart({
                        dishId: item.dish_id,
                        dishName: item.name,
                        quantity: item.quantity + 1,
                        mode: "set",
                      })
                    }
                    className="flex h-10 w-10 items-center justify-center text-[#1F6B4A] hover:bg-[#1F6B4A]/10 disabled:opacity-40"
                  >
                    <Plus className="h-4 w-4" />
                  </button>
                </div>

                <button
                  type="button"
                  aria-label={`Remove ${item.name} from cart`}
                  disabled={addMutating}
                  onClick={() =>
                    void addToCart({
                      dishId: item.dish_id,
                      dishName: item.name,
                      quantity: 0,
                      mode: "set",
                    })
                  }
                  className="flex h-10 w-10 items-center justify-center rounded-lg border border-[#D7DDD9] text-[#A8322A] hover:bg-[#FDF1F0]"
                >
                  <Trash2 className="h-4 w-4" />
                </button>
              </div>
            </div>
          </li>
        ))}
      </ul>

      {/* Budget + Totals (zero invented fees) */}
      <section className="rounded-2xl border border-[#D7DDD9] bg-white p-5 space-y-4">
        <div>
          <div className="flex items-center justify-between text-xs font-semibold tabular-nums">
            <span className="text-[#56635C]">
              Budget usage ({formatInr(cart.total)} of {formatInr(cart.budget)})
            </span>
            <span className={cart.over_budget ? "text-[#A8322A]" : "text-[#1F6B4A]"}>
              {pct}%
            </span>
          </div>
          <div className="mt-1.5 h-2 overflow-hidden rounded-full bg-[#F1EFE8]">
            <div
              className={`h-full rounded-full transition-all ${
                cart.over_budget ? "bg-[#A8322A]" : "bg-[#1F6B4A]"
              }`}
              style={{ width: `${pct}%` }}
            />
          </div>
          {cart.over_budget && (
            <p className="mt-2 inline-flex items-center gap-1.5 text-xs font-semibold text-[#6B4A00]">
              <AlertTriangle className="h-4 w-4 text-[#9E6B00]" />
              Cart total exceeds your budget; explicit acknowledgement will be required at
              checkout.
            </p>
          )}
        </div>

        <div className="space-y-1.5 border-t border-[#F1EFE8] pt-3 text-sm tabular-nums">
          <div className="flex justify-between text-[#56635C]">
            <span>Item Subtotal</span>
            <span>{formatInr(cart.subtotal)}</span>
          </div>
          <div className="flex justify-between text-base font-extrabold text-[#17211C]">
            <span>Total</span>
            <span>{formatInr(cart.total)}</span>
          </div>
        </div>

        <div className="flex flex-wrap justify-between gap-3 pt-1">
          <Link
            to={cart.restaurant ? `/r/${cart.restaurant.id}` : "/search"}
            className="inline-flex min-h-[44px] items-center rounded-xl border border-[#D7DDD9] px-4 text-sm font-semibold text-[#17211C] hover:bg-[#F1EFE8]"
          >
            Add More Items
          </Link>
          <Link
            to="/checkout"
            aria-disabled={!isOnline || blockedItems.length > 0}
            className={`inline-flex min-h-[44px] items-center gap-2 rounded-xl px-5 text-sm font-semibold text-white transition ${
              !isOnline || blockedItems.length > 0 || !cart.restaurant?.is_open
                ? "pointer-events-none bg-[#D7DDD9] text-[#56635C]"
                : "bg-[#1F6B4A] hover:bg-[#18543A]"
            }`}
          >
            Review Order
            <ArrowRight className="h-4 w-4" />
          </Link>
        </div>

        <form
          onSubmit={(e) => {
            e.preventDefault();
            if (mealName.trim().length >= 2) saveMealMut.mutate();
          }}
          className="flex flex-wrap items-center gap-2 border-t border-[#F1EFE8] pt-3"
        >
          <input
            type="text"
            minLength={2}
            maxLength={60}
            disabled={!isOnline}
            value={mealName}
            onChange={(e) => setMealName(e.target.value)}
            placeholder="Save cart combo (e.g. Friday Lunch)"
            aria-label="Saved meal combination name"
            className="min-h-[40px] flex-1 min-w-[200px] rounded-xl border border-[#D7DDD9] bg-[#FAF8F3] px-3 text-xs focus:border-[#1F6B4A] focus:outline-none"
          />
          <button
            type="submit"
            disabled={!isOnline || mealName.trim().length < 2 || saveMealMut.isPending}
            className="inline-flex min-h-[40px] items-center gap-1.5 rounded-xl border border-[#1F6B4A] px-3.5 text-xs font-semibold text-[#1F6B4A] hover:bg-[#EEF7F2] disabled:opacity-50"
          >
            <BookmarkPlus className="h-3.5 w-3.5" aria-hidden="true" />
            {saveMealMut.isPending ? "Saving..." : "Save Meal Combo"}
          </button>
          <Link to="/saved" className="text-xs font-semibold text-[#56635C] hover:underline">
            View Saved →
          </Link>
        </form>
      </section>
    </div>
  );
}
