import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { ArrowLeft, Clock, GitCompare, Heart, Star } from "lucide-react";
import { useState } from "react";
import { Link, useParams } from "react-router-dom";
import { DishDetailDialog } from "../components/ui/DishDetailDialog";
import { DishCard, ErrorBanner, LoadingCards } from "../components/ui/Primitives";
import { useAppState } from "../context/AppStateContext";
import { apiRequest } from "../lib/api";
import { formatPriceBand, formatRating } from "../lib/format";
import type { DishOut, FavouritesListOut, MenuResponse } from "../lib/types";

export function RestaurantMenuPage() {
  const qc = useQueryClient();
  const { id } = useParams<{ id: string }>();
  const { cart, addToCart, addMutating, isOnline, compareIds, toggleCompareId, showToast } =
    useAppState();
  const [menuQuery, setMenuQuery] = useState("");
  const [inspected, setInspected] = useState<DishOut | null>(null);

  const menuRes = useQuery({
    queryKey: ["menu", id, menuQuery],
    enabled: Boolean(id),
    queryFn: () => {
      const params = menuQuery.trim() ? `?q=${encodeURIComponent(menuQuery.trim())}` : "";
      return apiRequest<MenuResponse>(`/api/restaurants/${id}/menu${params}`);
    },
  });

  const favQuery = useQuery({
    queryKey: ["favourites"],
    queryFn: () => apiRequest<FavouritesListOut>("/api/favourites"),
    enabled: isOnline,
  });

  const toggleFavMut = useMutation({
    mutationFn: async ({
      type,
      targetId,
      fav,
    }: {
      type: "dish" | "restaurant";
      targetId: string;
      fav: boolean;
    }): Promise<void> => {
      if (fav) {
        await apiRequest<{ ok: boolean }>(`/api/favourites/${type}/${targetId}`, {
          method: "DELETE",
        });
      } else {
        await apiRequest<FavouritesListOut>("/api/favourites", {
          method: "POST",
          body: JSON.stringify({ target_type: type, target_id: targetId }),
        });
      }
    },
    onSuccess: async (_d, vars) => {
      await qc.invalidateQueries({ queryKey: ["favourites"] });
      showToast("ok", vars.fav ? "Removed from favourites." : "Saved to favourites.");
    },
  });

  if (menuRes.isLoading) return <LoadingCards count={6} />;
  if (menuRes.isError) {
    return <ErrorBanner message={menuRes.error.message} onRetry={() => menuRes.refetch()} />;
  }

  const data = menuRes.data!;
  const rest = data.restaurant;
  const cartQtyMap = new Map((cart?.items || []).map((i) => [i.dish_id, i.quantity]));
  const isCompared = compareIds.includes(rest.id);
  const favDishIds = new Set((favQuery.data?.dishes || []).map((d) => d.dish.id));
  const isRestFav = (favQuery.data?.restaurants || []).some((r) => r.restaurant.id === rest.id);

  return (
    <div className="space-y-6">
      <Link
        to="/"
        className="inline-flex items-center gap-1.5 text-sm font-semibold text-[#1F6B4A] hover:underline"
      >
        <ArrowLeft className="h-4 w-4" />
        Back to restaurants
      </Link>

      <header className="rounded-2xl border border-[#D7DDD9] bg-white p-6 shadow-xs">
        <div className="flex flex-wrap items-start justify-between gap-4">
          <div>
            <div className="flex flex-wrap items-center gap-2">
              <span className="rounded-full bg-[#F1EFE8] px-3 py-0.5 text-xs font-bold uppercase tracking-wider text-[#17211C]">
                {rest.cuisine}
              </span>
              <span
                className={`rounded-full px-3 py-0.5 text-xs font-bold ${
                  rest.is_open ? "bg-[#EEF7F2] text-[#1F6B4A]" : "bg-[#FDF1F0] text-[#A8322A]"
                }`}
              >
                {rest.is_open ? "Open Now" : "Closed"}
              </span>
            </div>
            <h1 className="mt-2 text-2xl font-extrabold text-[#17211C]">{rest.name}</h1>
            <p className="mt-1 text-sm text-[#56635C] tabular-nums">
              {rest.city} • {formatPriceBand(rest.price_band)} • Hours {rest.open_hours} IST
            </p>
            <div className="mt-2 flex flex-wrap items-center gap-4 text-sm font-semibold text-[#17211C] tabular-nums">
              <span className="inline-flex items-center gap-1">
                <Star className="h-4 w-4 fill-[#F2B441] text-[#F2B441]" />
                {formatRating(rest.rating)}
              </span>
              <span className="inline-flex items-center gap-1 text-[#56635C]">
                <Clock className="h-4 w-4" />
                ~{rest.eta_minutes ?? "—"} min ({data.eta_basis})
              </span>
            </div>
          </div>

          <div className="flex flex-wrap items-center gap-2">
            <button
              type="button"
              disabled={!isOnline || toggleFavMut.isPending}
              onClick={() =>
                toggleFavMut.mutate({ type: "restaurant", targetId: rest.id, fav: isRestFav })
              }
              className={`inline-flex min-h-[42px] items-center gap-2 rounded-xl border px-4 text-sm font-semibold ${
                isRestFav
                  ? "border-[#A8322A]/40 bg-[#FDF1F0] text-[#A8322A]"
                  : "border-[#D7DDD9] text-[#17211C] hover:border-[#A8322A]"
              }`}
            >
              <Heart className={`h-4 w-4 ${isRestFav ? "fill-[#A8322A]" : ""}`} aria-hidden="true" />
              {isRestFav ? "Saved ✓" : "Save Restaurant"}
            </button>
            <button
              type="button"
              onClick={() => toggleCompareId(rest.id)}
              className={`inline-flex min-h-[42px] items-center gap-2 rounded-xl border px-4 text-sm font-semibold ${
                isCompared
                  ? "border-[#1F6B4A] bg-[#EEF7F2] text-[#1F6B4A]"
                  : "border-[#D7DDD9] text-[#17211C] hover:border-[#1F6B4A]"
              }`}
            >
              <GitCompare className="h-4 w-4" />
              {isCompared ? "Selected for Compare ✓" : "Compare"}
            </button>
          </div>
        </div>

        {!rest.is_open && (
          <div className="mt-4 flex flex-wrap items-center justify-between gap-3 rounded-xl border border-[#A8322A]/30 bg-[#FDF1F0] p-4 text-sm text-[#A8322A]">
            <span>This restaurant is currently closed and cannot accept new orders.</span>
            <Link
              to={`/search?cuisine=${encodeURIComponent(rest.cuisine)}`}
              className="rounded-lg bg-white px-3 py-2 text-xs font-bold text-[#1F6B4A] shadow-xs"
            >
              Find open {rest.cuisine} options →
            </Link>
          </div>
        )}

        {data.hours_warning && (
          <div className="mt-3 rounded-xl bg-[#FFF1CC] px-4 py-2.5 text-xs font-medium text-[#6B4A00]">
            {data.hours_warning}
          </div>
        )}

        <div className="mt-4">
          <input
            type="search"
            value={menuQuery}
            onChange={(e) => setMenuQuery(e.target.value)}
            placeholder="Filter dishes in this menu..."
            aria-label="Filter dishes in menu"
            className="h-11 w-full max-w-md rounded-xl border border-[#6E7872] bg-[#FAF8F3] px-3.5 text-base focus:bg-white sm:text-sm"
          />
        </div>
      </header>

      {data.dishes.length === 0 ? (
        <div className="rounded-2xl border border-[#D7DDD9] bg-white p-8 text-center text-sm text-[#56635C]">
          No dishes matched your filter in this menu.
        </div>
      ) : (
        <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
          {data.dishes.map((d) => (
            <DishCard
              key={d.id}
              dish={d}
              disabled={!isOnline || addMutating}
              cartQty={cartQtyMap.get(d.id) || 0}
              isFavourite={favDishIds.has(d.id)}
              onToggleFavourite={() =>
                toggleFavMut.mutate({ type: "dish", targetId: d.id, fav: favDishIds.has(d.id) })
              }
              onInspect={() => setInspected(d)}
              onAdd={() => addToCart({ dishId: d.id, dishName: d.name, quantity: 1 })}
              onSetQty={(q) =>
                addToCart({ dishId: d.id, dishName: d.name, quantity: q, mode: "set" })
              }
            />
          ))}
        </div>
      )}

      <DishDetailDialog
        dish={inspected}
        siblings={data.dishes}
        onClose={() => setInspected(null)}
      />
    </div>
  );
}
