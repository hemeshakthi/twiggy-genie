import React, { useState } from "react";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import {
  Bell,
  Compass,
  Heart,
  Home,
  MapPin,
  Receipt,
  Search,
  ShoppingBag,
  Sparkles,
  User,
  Users,
  WifiOff,
} from "lucide-react";
import { Link, NavLink, useLocation, useNavigate } from "react-router-dom";
import { useAppState } from "../../context/AppStateContext";
import { apiRequest } from "../../lib/api";
import { formatInr } from "../../lib/format";
import type { NoticesListOut } from "../../lib/types";
import { ReplaceCartModal, ToastBanner, TwiggyLogo } from "../ui/Primitives";

export function AppShell({ children }: { children: React.ReactNode }) {
  const {
    profile,
    cart,
    isOnline,
    conflict,
    clearConflict,
    addToCart,
    addMutating,
    compareIds,
    toast,
    dismissToast,
  } = useAppState();
  const [navQuery, setNavQuery] = useState("");
  const qc = useQueryClient();
  const navigate = useNavigate();
  const location = useLocation();
  const prefetchOrders = () => {
    if (profile && isOnline) {
      void qc.prefetchQuery({
        queryKey: ["orders"],
        queryFn: () => apiRequest("/api/orders"),
        staleTime: 15_000,
      });
    }
  };
  const noticesQuery = useQuery({
    queryKey: ["notices"],
    queryFn: () => apiRequest<NoticesListOut>("/api/notices", { skipAuthRedirect: true }),
    enabled: Boolean(profile) && isOnline,
    staleTime: 30_000,
    retry: false,
  });
  const unreadNotices = noticesQuery.data?.unread_count ?? 0;
  const hideStickyCart =
    location.pathname.startsWith("/genie") ||
    location.pathname.startsWith("/cart") ||
    location.pathname.startsWith("/checkout");

  const onSearchSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    const q = navQuery.trim();
    navigate(q ? `/search?q=${encodeURIComponent(q)}` : "/search");
  };

  return (
    <div className="min-h-screen bg-[#FAF8F3] text-[#17211C] pb-28 md:pb-10">
      {!isOnline && (
        <div
          role="alert"
          className="flex items-center justify-center gap-2 bg-[#A8322A] px-4 py-2 text-xs font-semibold text-white"
        >
          <WifiOff className="h-4 w-4" aria-hidden="true" />
          You are offline. Browsing cached pages only — cart & order actions are disabled until reconnected.
        </div>
      )}

      <header className="sticky top-0 z-40 border-b border-[#D7DDD9] bg-white/95 backdrop-blur">
        <div className="mx-auto flex max-w-[1280px] flex-wrap items-center justify-between gap-3 px-4 py-3">
          <div className="flex items-center gap-4">
            <Link to="/" aria-label="Twiggy Genie Home">
              <TwiggyLogo />
            </Link>

            {profile && (
              <Link
                to="/profile"
                className="hidden sm:inline-flex items-center gap-1.5 rounded-full border border-[#D7DDD9] bg-[#FAF8F3] px-3 py-1.5 text-xs font-semibold text-[#17211C] hover:border-[#1F6B4A]"
              >
                <MapPin className="h-3.5 w-3.5 text-[#1F6B4A]" aria-hidden="true" />
                <span>{profile.city}</span>
                <span className="text-[#56635C]">({profile.eta_basis})</span>
              </Link>
            )}
          </div>

          {profile && (
            <form onSubmit={onSearchSubmit} className="order-3 w-full md:order-2 md:w-auto md:flex-1 md:min-w-[180px] md:max-w-md">
              <div className="relative">
                <Search
                  className="pointer-events-none absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-[#56635C]"
                  aria-hidden="true"
                />
                <input
                  type="search"
                  value={navQuery}
                  onChange={(e) => setNavQuery(e.target.value)}
                  placeholder="Search dishes..."
                  aria-label="Search dishes or restaurants"
                  className="h-11 w-full rounded-lg border border-[#6E7872] bg-[#FAF8F3] pl-9 pr-3 text-base text-[#17211C] placeholder:text-[#56635C] focus:bg-white md:text-sm"
                />
              </div>
            </form>
          )}

          {profile ? (
            <nav aria-label="Primary navigation" className="order-2 flex items-center gap-1 md:order-3">
              <NavLink
                to="/genie"
                className={({ isActive }) =>
                  `hidden md:inline-flex min-h-[40px] items-center gap-1.5 rounded-lg px-3 text-sm font-semibold transition ${
                    isActive
                      ? "bg-[#1F6B4A] text-white"
                      : "text-[#17211C] hover:bg-[#F1EFE8]"
                  }`
                }
              >
                <Sparkles className="h-4 w-4" aria-hidden="true" />
                Genie
              </NavLink>
              <NavLink
                to="/orders"
                onMouseEnter={prefetchOrders}
                onFocus={prefetchOrders}
                className={({ isActive }) =>
                  `hidden md:inline-flex min-h-[40px] items-center gap-1.5 rounded-lg px-3 text-sm font-semibold transition ${
                    isActive ? "bg-[#EEF7F2] text-[#1F6B4A]" : "text-[#17211C] hover:bg-[#F1EFE8]"
                  }`
                }
              >
                <Receipt className="h-4 w-4" aria-hidden="true" />
                Orders
              </NavLink>
              <NavLink
                to={compareIds.length ? `/compare?ids=${compareIds.join(",")}` : "/compare"}
                className={({ isActive }) =>
                  `hidden lg:inline-flex min-h-[40px] items-center gap-1.5 rounded-lg px-3 text-sm font-semibold transition ${
                    isActive ? "bg-[#EEF7F2] text-[#1F6B4A]" : "text-[#17211C] hover:bg-[#F1EFE8]"
                  }`
                }
              >
                Compare{compareIds.length > 0 ? ` (${compareIds.length})` : ""}
              </NavLink>
              <NavLink
                to="/groups"
                className={({ isActive }) =>
                  `hidden lg:inline-flex min-h-[40px] items-center gap-1.5 rounded-lg px-3 text-sm font-semibold transition ${
                    isActive ? "bg-[#EEF7F2] text-[#1F6B4A]" : "text-[#17211C] hover:bg-[#F1EFE8]"
                  }`
                }
              >
                <Users className="h-4 w-4" aria-hidden="true" />
                Group
              </NavLink>
              <NavLink
                to="/saved"
                className={({ isActive }) =>
                  `hidden lg:inline-flex min-h-[40px] items-center gap-1.5 rounded-lg px-3 text-sm font-semibold transition ${
                    isActive ? "bg-[#EEF7F2] text-[#1F6B4A]" : "text-[#17211C] hover:bg-[#F1EFE8]"
                  }`
                }
              >
                <Heart className="h-4 w-4" aria-hidden="true" />
                Saved
              </NavLink>
              <NavLink
                to="/notices"
                aria-label={unreadNotices > 0 ? `Notices (${unreadNotices} unread)` : "Notices"}
                className="relative inline-flex min-h-[40px] min-w-[40px] items-center justify-center rounded-lg text-[#17211C] hover:bg-[#F1EFE8]"
              >
                <Bell className="h-4 w-4" />
                {unreadNotices > 0 && (
                  <span className="absolute top-1.5 right-1.5 flex h-4 min-w-[16px] items-center justify-center rounded-full bg-[#A8322A] px-1 text-[10px] font-bold text-white tabular-nums">
                    {unreadNotices > 9 ? "9+" : unreadNotices}
                  </span>
                )}
              </NavLink>
              <NavLink
                to="/profile"
                className={({ isActive }) =>
                  `hidden md:inline-flex min-h-[40px] items-center gap-1.5 rounded-lg px-3 text-sm font-semibold transition ${
                    isActive ? "bg-[#EEF7F2] text-[#1F6B4A]" : "text-[#17211C] hover:bg-[#F1EFE8]"
                  }`
                }
              >
                <User className="h-4 w-4" aria-hidden="true" />
                Profile
              </NavLink>
              <Link
                to="/cart"
                className="inline-flex min-h-[40px] items-center gap-2 rounded-lg bg-[#1F6B4A] px-3.5 text-sm font-semibold text-white hover:bg-[#18543A] tabular-nums"
              >
                <ShoppingBag className="h-4 w-4" aria-hidden="true" />
                <span>{cart?.item_count ?? 0}</span>
                {cart && cart.total > 0 && (
                  <span className="hidden sm:inline">• {formatInr(cart.total)}</span>
                )}
              </Link>
            </nav>
          ) : (
            <div className="flex items-center gap-2">
              <Link
                to="/login"
                className="inline-flex min-h-[40px] items-center rounded-lg border border-[#D7DDD9] bg-white px-4 text-sm font-semibold text-[#17211C] hover:bg-[#F1EFE8]"
              >
                Sign In
              </Link>
              <Link
                to="/signup"
                className="inline-flex min-h-[40px] items-center rounded-lg bg-[#1F6B4A] px-4 text-sm font-semibold text-white hover:bg-[#18543A]"
              >
                Create Account
              </Link>
            </div>
          )}
        </div>
      </header>

      <main className="mx-auto max-w-[1280px] px-4 py-6">{children}</main>

      {profile && cart && cart.item_count > 0 && !hideStickyCart && (
        <div className="fixed inset-x-3 bottom-[68px] z-30 md:hidden">
          <Link
            to="/cart"
            className="flex items-center justify-between gap-3 rounded-xl bg-[#1F6B4A] px-4 py-3 text-sm font-semibold text-white shadow-lg tabular-nums"
          >
            <span className="truncate">
              {cart.item_count} item(s) • {cart.restaurant?.name || "Cart"}
            </span>
            <span className="shrink-0 whitespace-nowrap">
              View Cart • {formatInr(cart.total)} →
            </span>
          </Link>
        </div>
      )}

      {profile && (
        <nav
          aria-label="Mobile navigation"
          className="fixed inset-x-0 bottom-0 z-40 flex items-center justify-around border-t border-[#D7DDD9] bg-white py-1 md:hidden"
        >
          {[
            { to: "/", label: "Home", icon: Home },
            { to: "/search", label: "Search", icon: Compass },
            { to: "/genie", label: "Genie", icon: Sparkles },
            { to: "/orders", label: "Orders", icon: Receipt },
            { to: "/profile", label: "Profile", icon: User },
          ].map(({ to, label, icon: Icon }) => (
            <NavLink
              key={to}
              to={to}
              end={to === "/"}
              className={({ isActive }) =>
                `flex min-h-[48px] min-w-[56px] flex-col items-center justify-center gap-0.5 text-[11px] font-semibold ${
                  isActive ? "text-[#1F6B4A]" : "text-[#56635C]"
                }`
              }
            >
              <Icon className="h-5 w-5" aria-hidden="true" />
              <span>{label}</span>
            </NavLink>
          ))}
        </nav>
      )}

      <ReplaceCartModal
        conflict={conflict}
        busy={addMutating}
        onCancel={clearConflict}
        onConfirmReplace={() => {
          if (!conflict) return;
          void addToCart({
            dishId: conflict.dishId,
            dishName: conflict.dishName,
            quantity: conflict.quantity,
            mode: conflict.mode,
            replace: true,
          });
        }}
      />

      <ToastBanner toast={toast} onDismiss={dismissToast} />
    </div>
  );
}
