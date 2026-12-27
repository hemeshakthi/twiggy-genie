import React, { useState } from "react";
import * as Dialog from "@radix-ui/react-dialog";
import {
  AlertTriangle,
  CheckCircle2,
  ChevronDown,
  ChevronUp,
  Clock,
  Flame,
  Heart,
  Leaf,
  Minus,
  Plus,
  RefreshCw,
  ShieldAlert,
  Star,
  Store,
  Utensils,
  X,
} from "lucide-react";
import { Link } from "react-router-dom";
import { formatAllergenLabel, formatInr, formatIstTime, formatPriceBand, formatRating } from "../../lib/format";
import type { DishOut, OrderEventOut, OrderStatus, RestaurantOut } from "../../lib/types";

export function TwiggyLogo({ compact = false }: { compact?: boolean }) {
  return (
    <span className="inline-flex items-center gap-2 font-extrabold tracking-tight text-[#17211C]">
      <svg
        width="30"
        height="30"
        viewBox="0 0 32 32"
        fill="none"
        aria-hidden="true"
        className="shrink-0"
      >
        <rect width="32" height="32" rx="9" fill="#1F6B4A" />
        <path
          d="M10 23C10 15.8 14.5 10.2 22.5 8.5C21.8 16.5 16.8 21.6 10 23Z"
          fill="#FAF8F3"
        />
        <path
          d="M10 23C13.2 18.6 16.5 15.4 20.5 12"
          stroke="#1F6B4A"
          strokeWidth="1.8"
          strokeLinecap="round"
        />
        <circle cx="22.5" cy="9.5" r="2.6" fill="#F2B441" />
      </svg>
      {!compact && (
        <span className="text-lg sm:text-xl">
          Twiggy <span className="text-[#1F6B4A]">Genie</span>
        </span>
      )}
    </span>
  );
}

export function DishImage({
  src,
  alt,
  dishName,
  square = false,
  className = "",
}: {
  src: string;
  alt: string;
  dishName: string;
  square?: boolean;
  className?: string;
}) {
  const [failed, setFailed] = useState(false);
  const aspect = square ? "aspect-square" : "aspect-[4/3]";
  const initials = dishName
    .split(" ")
    .slice(0, 2)
    .map((w) => w[0]?.toUpperCase() || "")
    .join("");
  const srcSet = src.endsWith(".webp")
    ? `${src.replace(/\.webp$/, "-480w.webp")} 480w, ${src} 1200w`
    : undefined;
  const sizes = square ? "96px" : "(max-width: 640px) 100vw, 400px";

  return (
    <div
      className={`relative overflow-hidden rounded-lg bg-[#F1EFE8] border border-[#D7DDD9] ${aspect} ${className}`}
    >
      {!failed ? (
        <img
          src={src}
          srcSet={srcSet}
          sizes={sizes}
          alt={alt}
          loading="lazy"
          decoding="async"
          onError={() => setFailed(true)}
          className="h-full w-full object-cover"
        />
      ) : (
        <div
          className="flex h-full w-full flex-col items-center justify-center gap-1 bg-gradient-to-br from-[#F1EFE8] to-[#E6EBE7] px-2 text-center"
          role="img"
          aria-label={alt}
        >
          <Utensils className="h-5 w-5 text-[#1F6B4A]" aria-hidden="true" />
          <span className="text-xs font-bold tracking-wide text-[#1F6B4A]">{initials || "TG"}</span>
          <span className="line-clamp-1 text-[11px] font-medium text-[#56635C]">{dishName}</span>
        </div>
      )}
    </div>
  );
}

export function DietBadge({
  vegType,
  jainFriendly = false,
}: {
  vegType: "veg" | "egg" | "nonveg" | string;
  jainFriendly?: boolean;
}) {
  if (jainFriendly && vegType === "veg") {
    return (
      <span className="inline-flex items-center gap-1 rounded-full border border-[#1F6B4A]/30 bg-[#EEF7F2] px-2 py-0.5 text-xs font-semibold text-[#1F6B4A]">
        <Leaf className="h-3 w-3" aria-hidden="true" />
        Jain Veg
      </span>
    );
  }
  if (vegType === "veg") {
    return (
      <span className="inline-flex items-center gap-1 rounded-full border border-[#1F6B4A]/30 bg-[#EEF7F2] px-2 py-0.5 text-xs font-semibold text-[#1F6B4A]">
        <span className="inline-flex h-3 w-3 items-center justify-center rounded-xs border border-[#1F6B4A]">
          <span className="h-1.5 w-1.5 rounded-full bg-[#1F6B4A]" />
        </span>
        Veg
      </span>
    );
  }
  if (vegType === "egg") {
    return (
      <span className="inline-flex items-center gap-1 rounded-full border border-[#9E6B00]/30 bg-[#FFF1CC] px-2 py-0.5 text-xs font-semibold text-[#6B4A00]">
        <span className="inline-block h-2.5 w-2.5 rotate-45 bg-[#9E6B00]" aria-hidden="true" />
        Egg
      </span>
    );
  }
  return (
    <span className="inline-flex items-center gap-1 rounded-full border border-[#A8322A]/30 bg-[#FDF1F0] px-2 py-0.5 text-xs font-semibold text-[#A8322A]">
      <span
        className="inline-block h-0 w-0 border-x-[5px] border-b-[8px] border-x-transparent border-b-[#A8322A]"
        aria-hidden="true"
      />
      Non-Veg
    </span>
  );
}

export function AllergenPills({ allergens }: { allergens: string[] }) {
  if (!allergens || allergens.length === 0) {
    return (
      <span className="inline-flex items-center gap-1 text-xs text-[#56635C]">
        No declared allergens (cross-contact unknown)
      </span>
    );
  }
  return (
    <div className="flex flex-wrap items-center gap-1">
      <span className="text-xs font-medium text-[#56635C]">Contains:</span>
      {allergens.map((alg) => (
        <span
          key={alg}
          className="rounded-full border border-[#D7DDD9] bg-[#F1EFE8] px-2 py-0.5 text-[11px] font-medium text-[#17211C]"
        >
          {formatAllergenLabel(alg)}
        </span>
      ))}
    </div>
  );
}

export function SpiceMeter({ level }: { level: number }) {
  const safe = Math.max(0, Math.min(5, level || 0));
  return (
    <span
      className="inline-flex items-center gap-0.5 text-xs text-[#56635C] tabular-nums"
      title={`Spice level ${safe}/5`}
    >
      <Flame
        className={`h-3.5 w-3.5 ${safe >= 3 ? "text-[#A8322A]" : "text-[#9E6B00]"}`}
        aria-hidden="true"
      />
      {safe === 0 ? "Mild (0/5)" : `Spice ${safe}/5`}
    </span>
  );
}

export function DishCard({
  dish,
  cartQty = 0,
  onAdd,
  onSetQty,
  onInspect,
  isFavourite = false,
  onToggleFavourite,
  disabled = false,
}: {
  dish: DishOut;
  cartQty?: number;
  onAdd: () => void;
  onSetQty?: (qty: number) => void;
  onInspect?: () => void;
  isFavourite?: boolean;
  onToggleFavourite?: () => void;
  disabled?: boolean;
}) {
  const blocked = !dish.allowed;

  return (
    <article className="flex flex-col justify-between rounded-xl border border-[#D7DDD9] bg-white p-3.5 shadow-xs transition hover:border-[#1F6B4A]/40">
      <div>
        <div className="relative mb-3">
          <DishImage src={dish.image_url} alt={dish.image_alt} dishName={dish.name} />
          {blocked && (
            <span className="absolute top-2 left-2 rounded-full bg-[#FDF1F0] px-2.5 py-1 text-[11px] font-semibold text-[#A8322A] shadow-xs border border-[#A8322A]/25">
              Blocked: {dish.blocked_reasons[0]?.replace("ALLERGEN_BLOCKED:", "Contains ")}
            </span>
          )}
          {onToggleFavourite && (
            <button
              type="button"
              aria-pressed={isFavourite}
              aria-label={isFavourite ? `Remove ${dish.name} from favourites` : `Save ${dish.name} to favourites`}
              onClick={onToggleFavourite}
              className="absolute top-2 right-2 flex h-9 w-9 items-center justify-center rounded-full bg-white/95 text-[#A8322A] shadow-xs border border-[#D7DDD9] hover:scale-105 transition"
            >
              <Heart className={`h-4 w-4 ${isFavourite ? "fill-[#A8322A]" : "text-[#56635C]"}`} aria-hidden="true" />
            </button>
          )}
        </div>

        <div className="flex items-start justify-between gap-2">
          <DietBadge vegType={dish.veg_type} jainFriendly={dish.jain_friendly} />
          {dish.eta_minutes !== null && (
            <span className="inline-flex items-center gap-1 text-xs font-medium text-[#56635C] tabular-nums">
              <Clock className="h-3.5 w-3.5" aria-hidden="true" />
              {dish.eta_minutes} min
            </span>
          )}
        </div>

        <h3 className="mt-2 text-base font-bold leading-snug text-[#17211C]">{dish.name}</h3>
        {dish.restaurant_name && (
          <Link
            to={`/r/${dish.restaurant_id}`}
            className="mt-0.5 inline-block text-xs font-medium text-[#1F6B4A] hover:underline"
          >
            {dish.restaurant_name}
          </Link>
        )}

        <div className="mt-2 flex flex-wrap items-center gap-3 text-xs text-[#56635C] tabular-nums">
          <span className="inline-flex items-center gap-1 font-semibold text-[#17211C]">
            <Star className="h-3.5 w-3.5 fill-[#F2B441] text-[#F2B441]" aria-hidden="true" />
            {formatRating(dish.rating)}
          </span>
          <SpiceMeter level={dish.spice_level} />
        </div>

        <div className="mt-2">
          <AllergenPills allergens={dish.allergens} />
        </div>
      </div>

      <div className="mt-4 flex items-center justify-between gap-2 border-t border-[#F1EFE8] pt-3">
        <div>
          <p className="text-base font-extrabold text-[#17211C] tabular-nums">
            {formatInr(dish.price)}
          </p>
          {onInspect && (
            <button
              type="button"
              onClick={onInspect}
              className="text-xs font-semibold text-[#1F6B4A] hover:underline"
            >
              Details & variants
            </button>
          )}
        </div>

        {cartQty > 0 && onSetQty && !blocked ? (
          <div className="inline-flex items-center rounded-lg border border-[#1F6B4A] bg-[#EEF7F2]">
            <button
              type="button"
              aria-label={`Decrease quantity of ${dish.name}`}
              disabled={disabled}
              onClick={() => onSetQty(cartQty - 1)}
              className="flex h-11 w-10 items-center justify-center text-[#1F6B4A] hover:bg-[#1F6B4A]/10 disabled:opacity-50"
            >
              <Minus className="h-4 w-4" />
            </button>
            <span className="min-w-7 text-center text-sm font-bold text-[#1F6B4A] tabular-nums">
              {cartQty}
            </span>
            <button
              type="button"
              aria-label={`Increase quantity of ${dish.name}`}
              disabled={disabled}
              onClick={() => onSetQty(cartQty + 1)}
              className="flex h-11 w-10 items-center justify-center text-[#1F6B4A] hover:bg-[#1F6B4A]/10 disabled:opacity-50"
            >
              <Plus className="h-4 w-4" />
            </button>
          </div>
        ) : (
          <button
            type="button"
            disabled={blocked || disabled}
            onClick={onAdd}
            title={blocked ? dish.blocked_reasons.join(", ") : `Add ${dish.name} to cart`}
            className="min-h-[44px] rounded-lg bg-[#1F6B4A] px-4 py-2 text-sm font-semibold text-white transition hover:bg-[#18543A] disabled:cursor-not-allowed disabled:bg-[#D7DDD9] disabled:text-[#56635C]"
          >
            {blocked ? "Unavailable" : "Add"}
          </button>
        )}
      </div>
    </article>
  );
}

export function RestaurantCard({
  restaurant,
  isCompared,
  onToggleCompare,
}: {
  restaurant: RestaurantOut;
  isCompared?: boolean;
  onToggleCompare?: () => void;
}) {
  return (
    <article className="flex flex-col justify-between rounded-xl border border-[#D7DDD9] bg-white overflow-hidden shadow-xs transition hover:border-[#1F6B4A]/50">
      <div className="flex items-center justify-between bg-gradient-to-r from-[#1F6B4A] to-[#277D57] px-4 py-3 text-white">
        <div className="flex items-center gap-2">
          <Store className="h-4 w-4 text-[#F2B441]" aria-hidden="true" />
          <span className="text-xs font-semibold uppercase tracking-wider text-white/90">
            {restaurant.cuisine}
          </span>
        </div>
        <span
          className={`rounded-full px-2.5 py-0.5 text-xs font-bold ${
            restaurant.is_open
              ? "bg-[#F2B441] text-[#17211C]"
              : "bg-black/30 text-white"
          }`}
        >
          {restaurant.is_open ? "Open" : "Closed"}
        </span>
      </div>

      <div className="flex flex-1 flex-col justify-between p-4">
        <div>
          <div className="flex items-start justify-between gap-2">
            <Link
              to={`/r/${restaurant.id}`}
              className="text-lg font-bold text-[#17211C] hover:text-[#1F6B4A]"
            >
              {restaurant.name}
            </Link>
            <span className="inline-flex shrink-0 items-center gap-1 rounded-md bg-[#F1EFE8] px-2 py-0.5 text-xs font-bold text-[#17211C] tabular-nums">
              <Star className="h-3.5 w-3.5 fill-[#F2B441] text-[#F2B441]" aria-hidden="true" />
              {formatRating(restaurant.rating)}
            </span>
          </div>

          <p className="mt-1 text-xs text-[#56635C]">
            {restaurant.city} • {formatPriceBand(restaurant.price_band)} • Hours {restaurant.open_hours} IST
          </p>

          {restaurant.hours_warning && (
            <p className="mt-2 rounded-lg bg-[#FFF1CC] px-2.5 py-1.5 text-xs font-medium text-[#6B4A00]">
              {restaurant.hours_warning}
            </p>
          )}
        </div>

        <div className="mt-4 flex items-center justify-between gap-2 border-t border-[#F1EFE8] pt-3">
          <div className="text-xs text-[#56635C] tabular-nums">
            <span className="font-bold text-[#17211C]">
              ~{restaurant.eta_minutes ?? "—"} min
            </span>
            {restaurant.eta_basis && <span> • {restaurant.eta_basis}</span>}
          </div>

          <div className="flex items-center gap-2">
            {onToggleCompare && (
              <button
                type="button"
                onClick={onToggleCompare}
                className={`min-h-[38px] rounded-lg border px-2.5 text-xs font-semibold transition ${
                  isCompared
                    ? "border-[#1F6B4A] bg-[#EEF7F2] text-[#1F6B4A]"
                    : "border-[#D7DDD9] text-[#56635C] hover:border-[#1F6B4A]"
                }`}
              >
                {isCompared ? "Comparing ✓" : "Compare"}
              </button>
            )}
            <Link
              to={`/r/${restaurant.id}`}
              className="inline-flex min-h-[38px] items-center rounded-lg bg-[#1F6B4A] px-3 text-xs font-semibold text-white hover:bg-[#18543A]"
            >
              View Menu
            </Link>
          </div>
        </div>
      </div>
    </article>
  );
}

export function ErrorBanner({
  message,
  onRetry,
}: {
  message: string;
  onRetry?: () => void;
}) {
  return (
    <div
      role="alert"
      className="flex flex-wrap items-center justify-between gap-3 rounded-xl border border-[#A8322A]/30 bg-[#FDF1F0] px-4 py-3 text-sm text-[#A8322A]"
    >
      <div className="flex items-center gap-2">
        <ShieldAlert className="h-4 w-4 shrink-0" aria-hidden="true" />
        <span>{message}</span>
      </div>
      {onRetry && (
        <button
          type="button"
          onClick={onRetry}
          className="inline-flex min-h-[36px] items-center gap-1.5 rounded-lg border border-[#A8322A]/40 bg-white px-3 text-xs font-semibold text-[#A8322A] hover:bg-[#FDF1F0]"
        >
          <RefreshCw className="h-3.5 w-3.5" aria-hidden="true" />
          Retry
        </button>
      )}
    </div>
  );
}

export function LoadingCards({ count = 6 }: { count?: number }) {
  return (
    <div
      role="status"
      className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3"
      aria-busy="true"
      aria-label="Loading"
    >
      {Array.from({ length: count }).map((_, i) => (
        <div
          key={i}
          className="h-64 animate-pulse rounded-xl border border-[#D7DDD9] bg-[#F1EFE8]"
        />
      ))}
    </div>
  );
}

export function TraceTimeline({
  traces,
}: {
  traces: Array<{ event: string; data: Record<string, unknown> }>;
}) {
  const [open, setOpen] = useState(false);
  if (!traces || traces.length === 0) return null;

  return (
    <div className="mt-2 rounded-lg border border-[#D7DDD9] bg-[#FAF8F3] text-xs">
      <button
        type="button"
        onClick={() => setOpen((o) => !o)}
        className="flex w-full items-center justify-between px-3 py-2 font-semibold text-[#56635C] hover:text-[#17211C]"
      >
        <span>Real Tool Trace ({traces.filter((t) => t.event === "tool_start").length} step(s))</span>
        {open ? <ChevronUp className="h-4 w-4" /> : <ChevronDown className="h-4 w-4" />}
      </button>
      {open && (
        <ul className="space-y-1.5 border-t border-[#D7DDD9] px-3 py-2">
          {traces.map((t, idx) => {
            const ok = t.data.ok;
            const dur = t.data.duration_ms;
            const tid = t.data.trace_id ? String(t.data.trace_id) : null;
            return (
              <li key={idx} className="flex flex-wrap items-center justify-between gap-2 text-[#56635C]">
                <span className="inline-flex items-center gap-1.5 font-mono font-semibold text-[#1F6B4A]">
                  {tid && (
                    <span className="rounded bg-[#EEF7F2] px-1 text-[10px] text-[#1F6B4A]">
                      {tid}
                    </span>
                  )}
                  <span>
                    {t.event}: {String(t.data.tool || "")}
                  </span>
                  {typeof ok === "boolean" && (
                    <span
                      className={`rounded px-1 text-[10px] font-bold ${
                        ok ? "bg-[#EEF7F2] text-[#1F6B4A]" : "bg-[#FDF1F0] text-[#A8322A]"
                      }`}
                    >
                      {ok ? "OK" : "ERR"}
                    </span>
                  )}
                </span>
                <span className="truncate tabular-nums">
                  {String(t.data.summary || (t.data.args ? JSON.stringify(t.data.args) : ""))}
                  {typeof dur === "number" ? ` (${dur}ms)` : ""}
                </span>
              </li>
            );
          })}
        </ul>
      )}
    </div>
  );
}

const LIFECYCLE_STEPS: OrderStatus[] = [
  "PLACED",
  "ACCEPTED",
  "PREPARING",
  "OUT_FOR_DELIVERY",
  "DELIVERED",
];

export function OrderTimeline({
  status,
  events,
}: {
  status: OrderStatus;
  events: OrderEventOut[];
}) {
  const byStatus = new Map(events.map((e) => [e.status, e]));
  const isCancelled = status === "CANCELLED";
  const steps: OrderStatus[] = isCancelled
    ? events.map((e) => e.status)
    : LIFECYCLE_STEPS;

  return (
    <div className="space-y-3">
      <div className="inline-flex items-center gap-1.5 rounded-full bg-[#FFF1CC] px-3 py-1 text-xs font-semibold text-[#6B4A00]">
        <AlertTriangle className="h-3.5 w-3.5" aria-hidden="true" />
        Simulated order progression (persisted DB timestamps)
      </div>

      <ol className="space-y-3 border-l-2 border-[#D7DDD9] pl-4">
        {steps.map((step) => {
          const ev = byStatus.get(step);
          const done = Boolean(ev);
          return (
            <li key={step} className="relative">
              <span
                className={`absolute -left-[21px] top-1 flex h-3.5 w-3.5 items-center justify-center rounded-full ${
                  step === "CANCELLED"
                    ? "bg-[#A8322A]"
                    : done
                    ? "bg-[#1F6B4A]"
                    : "bg-[#D7DDD9]"
                }`}
              />
              <div className="flex flex-wrap items-center justify-between gap-2">
                <span className={`text-sm font-bold ${done ? "text-[#17211C]" : "text-[#56635C]"}`}>
                  {step.replace(/_/g, " ")}
                </span>
                {ev && (
                  <span className="text-xs text-[#56635C] tabular-nums">
                    {formatIstTime(ev.occurred_at)}
                  </span>
                )}
              </div>
              {ev && <p className="text-xs text-[#56635C]">{ev.note}</p>}
            </li>
          );
        })}
      </ol>
    </div>
  );
}

export function ReplaceCartModal({
  conflict,
  busy,
  onConfirmReplace,
  onCancel,
}: {
  conflict: {
    dishName: string;
    currentRestaurantName: string;
    incomingRestaurantName: string;
  } | null;
  busy: boolean;
  onConfirmReplace: () => void;
  onCancel: () => void;
}) {
  return (
    <Dialog.Root open={Boolean(conflict)} onOpenChange={(open) => !open && onCancel()}>
      <Dialog.Portal>
        <Dialog.Overlay className="fixed inset-0 z-50 bg-black/50 backdrop-blur-[1px]" />
        <Dialog.Content className="fixed left-1/2 top-1/2 z-50 w-[92vw] max-w-md -translate-x-1/2 -translate-y-1/2 rounded-2xl border border-[#D7DDD9] bg-white p-6 shadow-xl">
          <div className="flex items-start justify-between gap-3">
            <Dialog.Title className="text-lg font-bold text-[#17211C]">
              Replace current cart?
            </Dialog.Title>
            <button
              type="button"
              onClick={onCancel}
              aria-label="Close dialog"
              className="rounded-lg p-1.5 text-[#56635C] hover:bg-[#F1EFE8]"
            >
              <X className="h-5 w-5" />
            </button>
          </div>
          <Dialog.Description className="mt-2 text-sm text-[#56635C]">
            Your cart currently holds items from{" "}
            <strong className="text-[#17211C]">{conflict?.currentRestaurantName}</strong>. Orders
            are restricted to one restaurant at a time. Clear it and add{" "}
            <strong className="text-[#17211C]">{conflict?.dishName}</strong> from{" "}
            <strong className="text-[#17211C]">{conflict?.incomingRestaurantName}</strong>?
          </Dialog.Description>
          <div className="mt-5 flex justify-end gap-3">
            <button
              type="button"
              onClick={onCancel}
              disabled={busy}
              className="min-h-[44px] rounded-lg border border-[#D7DDD9] px-4 text-sm font-semibold text-[#17211C] hover:bg-[#F1EFE8]"
            >
              Keep Current Cart
            </button>
            <button
              type="button"
              onClick={onConfirmReplace}
              disabled={busy}
              className="min-h-[44px] rounded-lg bg-[#1F6B4A] px-4 text-sm font-semibold text-white hover:bg-[#18543A] disabled:opacity-50"
            >
              {busy ? "Replacing..." : "Replace Cart"}
            </button>
          </div>
        </Dialog.Content>
      </Dialog.Portal>
    </Dialog.Root>
  );
}

export function ToastBanner({
  toast,
  onDismiss,
}: {
  toast: { type: "ok" | "error"; message: string } | null;
  onDismiss: () => void;
}) {
  if (!toast) return null;
  return (
    <div
      role="status"
      className={`fixed bottom-20 right-4 z-50 flex max-w-sm items-center gap-2 rounded-xl border px-4 py-3 text-sm font-medium shadow-lg md:bottom-6 ${
        toast.type === "ok"
          ? "border-[#1F6B4A]/30 bg-[#EEF7F2] text-[#1F6B4A]"
          : "border-[#A8322A]/30 bg-[#FDF1F0] text-[#A8322A]"
      }`}
    >
      {toast.type === "ok" ? (
        <CheckCircle2 className="h-4 w-4 shrink-0" />
      ) : (
        <ShieldAlert className="h-4 w-4 shrink-0" />
      )}
      <span>{toast.message}</span>
      <button
        type="button"
        onClick={onDismiss}
        aria-label="Dismiss notification"
        className="ml-2 rounded p-1 hover:bg-black/5"
      >
        <X className="h-3.5 w-3.5" />
      </button>
    </div>
  );
}
