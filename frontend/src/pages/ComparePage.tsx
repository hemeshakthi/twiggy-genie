import { useQuery } from "@tanstack/react-query";
import { GitCompare } from "lucide-react";
import { Link, useSearchParams } from "react-router-dom";
import { ErrorBanner, LoadingCards } from "../components/ui/Primitives";
import { useAppState } from "../context/AppStateContext";
import { apiRequest } from "../lib/api";
import { formatPriceBand, formatRating } from "../lib/format";
import type { ComparedRestaurantOut } from "../lib/types";

export function ComparePage() {
  const [searchParams] = useSearchParams();
  const { compareIds } = useAppState();
  const idsParam = searchParams.get("ids") || compareIds.join(",");

  const compareQuery = useQuery({
    queryKey: ["compare", idsParam],
    enabled: Boolean(idsParam),
    queryFn: () =>
      apiRequest<{ restaurants: ComparedRestaurantOut[] }>(
        `/api/restaurants/compare?ids=${encodeURIComponent(idsParam)}`
      ),
  });

  if (!idsParam) {
    return (
      <div className="mx-auto max-w-lg rounded-2xl border border-[#D7DDD9] bg-white p-8 text-center">
        <GitCompare className="mx-auto h-8 w-8 text-[#1F6B4A]" />
        <h1 className="mt-3 text-xl font-extrabold text-[#17211C]">Compare Restaurants</h1>
        <p className="mt-2 text-sm text-[#56635C]">
          Select 2 or 3 restaurants using the Compare button on Home or Restaurant pages.
        </p>
        <Link
          to="/"
          className="mt-4 inline-flex min-h-[44px] items-center rounded-xl bg-[#1F6B4A] px-5 text-sm font-semibold text-white"
        >
          Browse Restaurants
        </Link>
      </div>
    );
  }

  if (compareQuery.isLoading) return <LoadingCards count={3} />;
  if (compareQuery.isError) {
    return (
      <ErrorBanner message={compareQuery.error.message} onRetry={() => compareQuery.refetch()} />
    );
  }

  const list = compareQuery.data?.restaurants || [];

  return (
    <div className="space-y-4">
      <h1 className="text-2xl font-extrabold text-[#17211C]">Restaurant Comparison</h1>
      <div className="overflow-x-auto rounded-2xl border border-[#D7DDD9] bg-white shadow-xs">
        <table className="w-full min-w-[540px] text-left text-sm">
          <thead className="bg-[#F1EFE8] text-xs font-bold uppercase tracking-wider text-[#56635C]">
            <tr>
              <th className="px-4 py-3">Metric (Real Data)</th>
              {list.map((r) => (
                <th key={r.id} className="px-4 py-3 text-[#17211C]">
                  <Link to={`/r/${r.id}`} className="hover:text-[#1F6B4A] hover:underline">
                    {r.name}
                  </Link>
                </th>
              ))}
            </tr>
          </thead>
          <tbody className="divide-y divide-[#D7DDD9] tabular-nums">
            <tr>
              <td className="px-4 py-3 font-semibold text-[#56635C]">Cuisine & City</td>
              {list.map((r) => (
                <td key={r.id} className="px-4 py-3">
                  {r.cuisine} • {r.city}
                </td>
              ))}
            </tr>
            <tr>
              <td className="px-4 py-3 font-semibold text-[#56635C]">Rating</td>
              {list.map((r) => (
                <td key={r.id} className="px-4 py-3 font-bold">
                  {formatRating(r.rating)}
                </td>
              ))}
            </tr>
            <tr>
              <td className="px-4 py-3 font-semibold text-[#56635C]">ETA & Basis</td>
              {list.map((r) => (
                <td key={r.id} className="px-4 py-3">
                  ~{r.eta_minutes} min ({r.eta_basis})
                </td>
              ))}
            </tr>
            <tr>
              <td className="px-4 py-3 font-semibold text-[#56635C]">Price Band</td>
              {list.map((r) => (
                <td key={r.id} className="px-4 py-3 font-semibold">
                  {formatPriceBand(r.price_band)}
                </td>
              ))}
            </tr>
            <tr>
              <td className="px-4 py-3 font-semibold text-[#56635C]">Open Status & Hours</td>
              {list.map((r) => (
                <td key={r.id} className="px-4 py-3">
                  <span className={r.is_open ? "font-bold text-[#1F6B4A]" : "font-bold text-[#A8322A]"}>
                    {r.is_open ? "Open" : "Closed"}
                  </span>{" "}
                  • {r.open_hours} IST
                </td>
              ))}
            </tr>
            <tr>
              <td className="px-4 py-3 font-semibold text-[#56635C]">Eligible Dishes for You</td>
              {list.map((r) => (
                <td key={r.id} className="px-4 py-3 font-bold text-[#1F6B4A]">
                  {r.eligible_dish_count}
                </td>
              ))}
            </tr>
          </tbody>
        </table>
      </div>
    </div>
  );
}
