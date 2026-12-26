import { useQuery } from "@tanstack/react-query";
import { SlidersHorizontal } from "lucide-react";
import { useEffect, useState } from "react";
import { useSearchParams } from "react-router-dom";
import { DishDetailDialog } from "../components/ui/DishDetailDialog";
import { DishCard, ErrorBanner, LoadingCards } from "../components/ui/Primitives";
import { useAppState } from "../context/AppStateContext";
import { apiRequest } from "../lib/api";
import { formatAllergenLabel } from "../lib/format";
import {
  ALL_ALLERGENS,
  SUPPORTED_CITIES,
  type AllergenType,
  type DishOut,
  type SearchResponse,
} from "../lib/types";

export function SearchPage() {
  const [searchParams, setSearchParams] = useSearchParams();
  const { profile, cart, addToCart, addMutating, isOnline } = useAppState();

  const [queryText, setQueryText] = useState(searchParams.get("q") || "");
  const [debouncedQ, setDebouncedQ] = useState(searchParams.get("q") || "");
  const [inspectedDish, setInspectedDish] = useState<DishOut | null>(null);

  const city = searchParams.get("city") || profile?.city || "Bengaluru";
  const cuisine = searchParams.get("cuisine") || "";
  const maxPrice = searchParams.get("max_price") || "";
  const maxEta = searchParams.get("max_eta") || "";
  const minSpice = searchParams.get("min_spice") || "";
  const sort = searchParams.get("sort") || "relevance";
  const openOnly = searchParams.get("open_only") !== "false";
  const extraExcl = searchParams.getAll("exclude_allergens") as AllergenType[];

  useEffect(() => {
    const t = setTimeout(() => {
      setDebouncedQ(queryText);
      const next = new URLSearchParams(searchParams);
      if (queryText.trim()) next.set("q", queryText.trim());
      else next.delete("q");
      setSearchParams(next, { replace: true });
    }, 300);
    return () => clearTimeout(t);
  }, [queryText]);

  const setParam = (key: string, val: string) => {
    const next = new URLSearchParams(searchParams);
    if (val) next.set(key, val);
    else next.delete(key);
    setSearchParams(next);
  };

  const toggleExtraAllergen = (alg: AllergenType) => {
    const next = new URLSearchParams(searchParams);
    const current = next.getAll("exclude_allergens");
    next.delete("exclude_allergens");
    const updated = current.includes(alg)
      ? current.filter((a) => a !== alg)
      : [...current, alg];
    updated.forEach((a) => next.append("exclude_allergens", a));
    setSearchParams(next);
  };

  const searchQuery = useQuery({
    queryKey: [
      "search",
      debouncedQ,
      city,
      cuisine,
      maxPrice,
      maxEta,
      minSpice,
      sort,
      openOnly,
      extraExcl.join(","),
    ],
    enabled: Boolean(profile),
    queryFn: () => {
      const p = new URLSearchParams();
      if (debouncedQ.trim()) p.set("q", debouncedQ.trim());
      if (city) p.set("city", city);
      if (cuisine) p.set("cuisine", cuisine);
      if (maxPrice) p.set("max_price", maxPrice);
      if (maxEta) p.set("max_eta", maxEta);
      if (minSpice) p.set("min_spice", minSpice);
      p.set("open_only", String(openOnly));
      p.set("sort", sort);
      p.set("limit", "24");
      extraExcl.forEach((a) => p.append("exclude_allergens", a));
      return apiRequest<SearchResponse>(`/api/search?${p.toString()}`);
    },
  });

  const cartQtyMap = new Map((cart?.items || []).map((i) => [i.dish_id, i.quantity]));

  return (
    <div className="space-y-6">
      <div className="rounded-2xl border border-[#D7DDD9] bg-white p-5 shadow-xs">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <h1 className="text-xl font-extrabold text-[#17211C] flex items-center gap-2">
            <SlidersHorizontal className="h-5 w-5 text-[#1F6B4A]" />
            Search & Filter Dishes
          </h1>
          {profile && (
            <span className="text-xs font-medium text-[#56635C]">
              Profile Locked: <strong className="uppercase">{profile.diet}</strong>
              {profile.allergens.length > 0 &&
                ` • Excludes ${profile.allergens.map(formatAllergenLabel).join(", ")}`}
            </span>
          )}
        </div>

        <div className="mt-4 grid gap-3 sm:grid-cols-2 lg:grid-cols-6">
          <input
            type="search"
            value={queryText}
            onChange={(e) => setQueryText(e.target.value)}
            placeholder="Dish, alias, Hinglish, typo..."
            aria-label="Search query"
            className="h-11 rounded-lg border border-[#6E7872] px-3 text-base lg:col-span-2 sm:text-sm"
          />

          <select
            aria-label="City filter"
            value={city}
            onChange={(e) => setParam("city", e.target.value)}
            className="h-11 rounded-lg border border-[#6E7872] bg-white px-3 text-sm"
          >
            {SUPPORTED_CITIES.map((c) => (
              <option key={c} value={c}>
                {c}
              </option>
            ))}
          </select>

          <select
            aria-label="Max price filter"
            value={maxPrice}
            onChange={(e) => setParam("max_price", e.target.value)}
            className="h-11 rounded-lg border border-[#6E7872] bg-white px-3 text-sm"
          >
            <option value="">Any price</option>
            <option value="200">Under ₹200</option>
            <option value="300">Under ₹300</option>
            <option value="400">Under ₹400</option>
          </select>

          <select
            aria-label="Max ETA filter"
            value={maxEta}
            onChange={(e) => setParam("max_eta", e.target.value)}
            className="h-11 rounded-lg border border-[#6E7872] bg-white px-3 text-sm"
          >
            <option value="">Any ETA</option>
            <option value="30">Within 30 min</option>
            <option value="45">Within 45 min</option>
          </select>

          <select
            aria-label="Sort results"
            value={sort}
            onChange={(e) => setParam("sort", e.target.value)}
            className="h-11 rounded-lg border border-[#6E7872] bg-white px-3 text-sm"
          >
            <option value="relevance">Sort: Relevance</option>
            <option value="price">Sort: Price (Low-High)</option>
            <option value="eta">Sort: Fastest ETA</option>
            <option value="rating">Sort: Highest Rating</option>
          </select>
        </div>

        <div className="mt-3 flex flex-wrap items-center gap-2">
          <span className="text-xs font-semibold text-[#56635C]">Extra session exclusions:</span>
          {ALL_ALLERGENS.filter((a) => !profile?.allergens.includes(a)).map((alg) => (
            <button
              key={alg}
              type="button"
              onClick={() => toggleExtraAllergen(alg)}
              className={`min-h-[34px] rounded-full border px-3 text-xs font-semibold ${
                extraExcl.includes(alg)
                  ? "border-[#1F6B4A] bg-[#EEF7F2] text-[#1F6B4A]"
                  : "border-[#D7DDD9] bg-[#FAF8F3] text-[#56635C]"
              }`}
            >
              No {formatAllergenLabel(alg)}
            </button>
          ))}
        </div>
      </div>

      {searchQuery.isLoading && <LoadingCards count={6} />}
      {searchQuery.isError && (
        <ErrorBanner message={searchQuery.error.message} onRetry={() => searchQuery.refetch()} />
      )}

      {searchQuery.data && (
        <>
          {searchQuery.data.warnings.length > 0 && (
            <div className="rounded-xl bg-[#FFF1CC] px-4 py-3 text-xs font-medium text-[#6B4A00]">
              {searchQuery.data.warnings.join(" ")}
            </div>
          )}

          {searchQuery.data.results.length === 0 ? (
            <div className="space-y-4">
              <div className="rounded-2xl border border-[#D7DDD9] bg-white p-6 text-center">
                <p className="text-base font-bold text-[#17211C]">
                  {searchQuery.data.empty_reason || "No dishes matched your filters."}
                </p>
                {searchQuery.data.relaxable_soft_filters.length > 0 && (
                  <div className="mt-3 flex flex-wrap justify-center gap-2">
                    {searchQuery.data.relaxable_soft_filters.map((f) => (
                      <button
                        key={f}
                        type="button"
                        onClick={() => setParam(f === "spice_level" ? "min_spice" : f, "")}
                        className="min-h-[38px] rounded-lg border border-[#1F6B4A] px-3 text-xs font-semibold text-[#1F6B4A]"
                      >
                        Remove {f} filter
                      </button>
                    ))}
                  </div>
                )}
              </div>

              {searchQuery.data.alternatives.length > 0 && (
                <div>
                  <h2 className="mb-3 text-sm font-bold uppercase tracking-wider text-[#56635C]">
                    Safe Alternatives Within Your Restrictions
                  </h2>
                  <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
                    {searchQuery.data.alternatives.map((d) => (
                      <DishCard
                        key={d.id}
                        dish={d}
                        disabled={!isOnline || addMutating}
                        cartQty={cartQtyMap.get(d.id) || 0}
                        onInspect={() => setInspectedDish(d)}
                        onAdd={() => addToCart({ dishId: d.id, dishName: d.name, quantity: 1 })}
                        onSetQty={(q) =>
                          addToCart({ dishId: d.id, dishName: d.name, quantity: q, mode: "set" })
                        }
                      />
                    ))}
                  </div>
                </div>
              )}
            </div>
          ) : (
            <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
              {searchQuery.data.results.map((d) => (
                <DishCard
                  key={d.id}
                  dish={d}
                  disabled={!isOnline || addMutating}
                  cartQty={cartQtyMap.get(d.id) || 0}
                  onInspect={() => setInspectedDish(d)}
                  onAdd={() => addToCart({ dishId: d.id, dishName: d.name, quantity: 1 })}
                  onSetQty={(q) =>
                    addToCart({ dishId: d.id, dishName: d.name, quantity: q, mode: "set" })
                  }
                />
              ))}
            </div>
          )}
        </>
      )}

      <DishDetailDialog
        dish={inspectedDish}
        siblings={searchQuery.data?.results || []}
        onClose={() => setInspectedDish(null)}
      />
    </div>
  );
}
