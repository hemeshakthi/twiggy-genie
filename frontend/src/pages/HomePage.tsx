import { useQuery } from "@tanstack/react-query";
import { ArrowRight, ShieldCheck, Sparkles, Utensils } from "lucide-react";
import { useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { useAppState } from "../context/AppStateContext";
import { apiRequest } from "../lib/api";
import { formatAllergenLabel, formatInr } from "../lib/format";
import type { MemoryListOut, RestaurantOut } from "../lib/types";
import { ErrorBanner, LoadingCards, RestaurantCard } from "../components/ui/Primitives";

const CUISINES = [
  "South Indian",
  "North Indian",
  "Chinese",
  "Biryani",
  "Street Food",
  "Healthy",
  "Seafood",
  "Desserts",
] as const;

export function HomePage() {
  const { profile, profileLoading, compareIds, toggleCompareId } = useAppState();
  const [selectedCuisine, setSelectedCuisine] = useState<string | null>(null);
  const [openOnly, setOpenOnly] = useState(true);
  const [sort, setSort] = useState<"rating" | "eta" | "price_band">("rating");
  const [heroQuery, setHeroQuery] = useState("");
  const navigate = useNavigate();

  const restaurantsQuery = useQuery({
    queryKey: ["restaurants", profile?.city, selectedCuisine, openOnly, sort],
    enabled: Boolean(profile),
    queryFn: () => {
      const params = new URLSearchParams();
      if (profile?.city) params.set("city", profile.city);
      if (selectedCuisine) params.set("cuisine", selectedCuisine);
      if (openOnly) params.set("is_open", "true");
      params.set("sort", sort);
      params.set("limit", "24");
      return apiRequest<{ restaurants: RestaurantOut[]; total: number; eta_basis: string }>(
        `/api/restaurants?${params.toString()}`
      );
    },
  });

  const memQuery = useQuery({
    queryKey: ["memory"],
    enabled: Boolean(profile),
    queryFn: () => apiRequest<MemoryListOut>("/api/memory"),
  });
  const topUsual = memQuery.data?.memories?.[0] || null;

  if (profileLoading) {
    return <LoadingCards count={6} />;
  }

  if (!profile) {
    return (
      <section className="mx-auto max-w-4xl py-8">
        <div className="rounded-3xl border border-[#D7DDD9] bg-gradient-to-br from-[#1F6B4A] to-[#174F37] p-8 text-white shadow-sm sm:p-12">
          <span className="inline-flex items-center gap-1.5 rounded-full bg-[#F2B441] px-3 py-1 text-xs font-bold text-[#17211C]">
            <Sparkles className="h-3.5 w-3.5" />
            AI-Native Food Commerce • 6 Cities • 120 Restaurants
          </span>
          <h1 className="mt-4 text-3xl font-extrabold tracking-tight sm:text-4xl">
            Fresh local meals with zero guesswork on allergies, diet, or budget.
          </h1>
          <p className="mt-3 max-w-2xl text-sm leading-relaxed text-white/90 sm:text-base">
            Browse 3,000 curated dishes, ask Genie AI in natural language or Hinglish, manage
            atomic row-locked carts, or connect via Streamable HTTP MCP.
          </p>
          <div className="mt-6 flex flex-wrap gap-3">
            <Link
              to="/signup"
              className="inline-flex min-h-[44px] items-center gap-2 rounded-xl bg-[#F2B441] px-5 text-sm font-bold text-[#17211C] hover:bg-[#eab030]"
            >
              Create Free Account
              <ArrowRight className="h-4 w-4" />
            </Link>
            <Link
              to="/login"
              className="inline-flex min-h-[44px] items-center rounded-xl border border-white/40 px-5 text-sm font-semibold text-white hover:bg-white/10"
            >
              Sign In
            </Link>
          </div>
        </div>
      </section>
    );
  }

  return (
    <div className="space-y-6">
      {/* Safety & Genie Hero */}
      <section className="rounded-2xl border border-[#D7DDD9] bg-white p-5 shadow-xs">
        <div className="flex flex-wrap items-center justify-between gap-4">
          <div>
            <div className="flex flex-wrap items-center gap-2 text-xs font-semibold text-[#1F6B4A]">
              <ShieldCheck className="h-4 w-4" />
              <span>Active Profile Guards:</span>
              <span className="rounded-full bg-[#EEF7F2] px-2.5 py-0.5 uppercase">
                {profile.diet}
              </span>
              {profile.allergens.map((a) => (
                <span
                  key={a}
                  className="rounded-full bg-[#FDF1F0] px-2.5 py-0.5 text-[#A8322A]"
                >
                  No {formatAllergenLabel(a)}
                </span>
              ))}
              <span className="rounded-full bg-[#F1EFE8] px-2.5 py-0.5 text-[#17211C] tabular-nums">
                Budget {formatInr(profile.budget)}
              </span>
            </div>
            <h1 className="mt-2 text-2xl font-extrabold text-[#17211C]">
              Restaurants in {profile.city}
            </h1>
            <p className="text-xs text-[#56635C]">
              ETA basis: {profile.eta_basis} •{" "}
              <Link to="/profile" className="font-semibold text-[#1F6B4A] hover:underline">
                Update restrictions or address
              </Link>
            </p>
          </div>

          <div className="flex flex-wrap items-center gap-2">
            <Link
              to="/genie"
              className="inline-flex min-h-[44px] items-center gap-2 rounded-xl bg-[#1F6B4A] px-4 text-sm font-semibold text-white hover:bg-[#18543A]"
            >
              <Sparkles className="h-4 w-4 text-[#F2B441]" />
              Ask Genie AI
            </Link>
            <Link
              to="/suggestions"
              className="inline-flex min-h-[44px] items-center gap-1.5 rounded-xl border border-[#D7DDD9] bg-[#FAF8F3] px-4 text-sm font-semibold text-[#17211C] hover:border-[#1F6B4A]"
            >
              <Utensils className="h-4 w-4 text-[#1F6B4A]" />
              Meal Suggestions
            </Link>
          </div>
        </div>

        <form
          onSubmit={(e) => {
            e.preventDefault();
            navigate(
              heroQuery.trim()
                ? `/search?q=${encodeURIComponent(heroQuery.trim())}`
                : "/search"
            );
          }}
          className="mt-4 flex flex-col gap-2 sm:flex-row"
        >
          <input
            type="search"
            value={heroQuery}
            onChange={(e) => setHeroQuery(e.target.value)}
            placeholder="Try 'masala dosa under 250', 'chikn biriyani', or 'golgappa'..."
            aria-label="Search dishes across restaurants"
            className="h-11 w-full rounded-xl border border-[#6E7872] bg-[#FAF8F3] px-3.5 text-base focus:bg-white sm:flex-1 sm:text-sm"
          />
          <button
            type="submit"
            className="min-h-[44px] rounded-xl bg-[#F2B441] px-5 text-sm font-bold text-[#17211C] hover:bg-[#eab030]"
          >
            Search Dishes
          </button>
        </form>
      </section>

      {/* Learned Usual Banner (G2 - shown only when >=3 real similar orders exist) */}
      {topUsual && (
        <section className="flex flex-wrap items-center justify-between gap-3 rounded-2xl border border-[#1F6B4A]/30 bg-[#EEF7F2] px-5 py-4">
          <div>
            <p className="text-xs font-bold uppercase tracking-wider text-[#1F6B4A]">
              Your Usual • Derived from {topUsual.sample_count} real orders
            </p>
            <p className="mt-0.5 text-sm font-bold text-[#17211C]">{topUsual.summary}</p>
            {!topUsual.eligible_all && topUsual.blocked_summary && (
              <p className="mt-0.5 text-xs font-medium text-[#A8322A]">
                {topUsual.blocked_summary}
              </p>
            )}
          </div>
          <Link
            to="/memory"
            className="inline-flex min-h-[40px] items-center rounded-xl bg-[#1F6B4A] px-4 text-xs font-semibold text-white hover:bg-[#18543A]"
          >
            {topUsual.eligible_all ? `Review & Order (${formatInr(topUsual.total_current_price)})` : "Inspect Usual →"}
          </Link>
        </section>
      )}

      {/* Curator Cuisine Chips + Controls */}
      <section className="space-y-3">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <p className="text-xs font-semibold text-[#56635C]">
            Browse by cuisine (Twiggy catalogue classification)
          </p>
          <div className="flex flex-wrap items-center gap-2">
            <label className="inline-flex min-h-[38px] cursor-pointer items-center gap-2 rounded-lg border border-[#D7DDD9] bg-white px-3 text-xs font-semibold">
              <input
                type="checkbox"
                checked={openOnly}
                onChange={(e) => setOpenOnly(e.target.checked)}
                className="accent-[#1F6B4A]"
              />
              Open now only
            </label>
            <select
              aria-label="Sort restaurants"
              value={sort}
              onChange={(e) => setSort(e.target.value as "rating" | "eta" | "price_band")}
              className="h-[38px] rounded-lg border border-[#6E7872] bg-white px-2.5 text-xs font-semibold"
            >
              <option value="rating">Sort: Highest Rating</option>
              <option value="eta">Sort: Fastest ETA</option>
              <option value="price_band">Sort: Lowest Price Band</option>
            </select>
            {compareIds.length > 0 && (
              <Link
                to={`/compare?ids=${compareIds.join(",")}`}
                className="inline-flex min-h-[38px] items-center rounded-lg bg-[#EEF7F2] px-3 text-xs font-bold text-[#1F6B4A] border border-[#1F6B4A]/30"
              >
                Compare ({compareIds.length}) →
              </Link>
            )}
          </div>
        </div>

        <div className="flex gap-2 overflow-x-auto pb-1">
          <button
            type="button"
            onClick={() => setSelectedCuisine(null)}
            className={`min-h-[38px] shrink-0 rounded-full border px-4 text-xs font-semibold ${
              selectedCuisine === null
                ? "border-[#1F6B4A] bg-[#1F6B4A] text-white"
                : "border-[#D7DDD9] bg-white text-[#17211C]"
            }`}
          >
            All Cuisines
          </button>
          {CUISINES.map((c) => (
            <button
              key={c}
              type="button"
              onClick={() => setSelectedCuisine(c === selectedCuisine ? null : c)}
              className={`min-h-[38px] shrink-0 rounded-full border px-4 text-xs font-semibold ${
                selectedCuisine === c
                  ? "border-[#1F6B4A] bg-[#1F6B4A] text-white"
                  : "border-[#D7DDD9] bg-white text-[#17211C] hover:border-[#1F6B4A]"
              }`}
            >
              {c}
            </button>
          ))}
        </div>
      </section>

      {/* Restaurant Grid */}
      {restaurantsQuery.isLoading && <LoadingCards count={6} />}
      {restaurantsQuery.isError && (
        <ErrorBanner
          message={restaurantsQuery.error.message}
          onRetry={() => restaurantsQuery.refetch()}
        />
      )}
      {restaurantsQuery.data && restaurantsQuery.data.restaurants.length === 0 && (
        <div className="rounded-2xl border border-[#D7DDD9] bg-white p-8 text-center">
          <p className="text-base font-bold text-[#17211C]">
            No restaurants matched those filters in {profile.city}.
          </p>
          <button
            type="button"
            onClick={() => {
              setSelectedCuisine(null);
              setOpenOnly(false);
            }}
            className="mt-3 min-h-[42px] rounded-lg bg-[#1F6B4A] px-4 text-sm font-semibold text-white"
          >
            Reset Filters
          </button>
        </div>
      )}
      {restaurantsQuery.data && restaurantsQuery.data.restaurants.length > 0 && (
        <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
          {restaurantsQuery.data.restaurants.map((r) => (
            <RestaurantCard
              key={r.id}
              restaurant={r}
              isCompared={compareIds.includes(r.id)}
              onToggleCompare={() => toggleCompareId(r.id)}
            />
          ))}
        </div>
      )}
    </div>
  );
}
