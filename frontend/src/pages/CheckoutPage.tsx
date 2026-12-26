import React, { useEffect, useState } from "react";
import { useMutation, useQueryClient } from "@tanstack/react-query";
import {
  AlertTriangle,
  CheckCircle2,
  Clock,
  RefreshCw,
  ShieldCheck,
} from "lucide-react";
import { Link, useNavigate } from "react-router-dom";
import { ErrorBanner } from "../components/ui/Primitives";
import { useAppState } from "../context/AppStateContext";
import { apiRequest, ApiClientError } from "../lib/api";
import {
  formatAllergenLabel,
  formatCountdown,
  formatInr,
} from "../lib/format";
import type { OrderOut, OrderPreviewResponse } from "../lib/types";

function newIdemKey(): string {
  if (typeof crypto !== "undefined" && typeof crypto.randomUUID === "function") {
    return crypto.randomUUID();
  }
  return `ord-${Date.now()}-${Math.random().toString(16).slice(2, 10)}`;
}

export function CheckoutPage() {
  const qc = useQueryClient();
  const navigate = useNavigate();
  const { cart, isOnline, showToast } = useAppState();

  const [preview, setPreview] = useState<OrderPreviewResponse | null>(null);
  const [previewErr, setPreviewErr] = useState<string | null>(null);
  const [ackSelected, setAckSelected] = useState<string[]>([]);
  const [nowMs, setNowMs] = useState(Date.now());
  const [idempotencyKey, setIdempotencyKey] = useState(newIdemKey);
  const [approvalOrder, setApprovalOrder] = useState<OrderOut | null>(null);

  const previewMut = useMutation({
    mutationFn: () =>
      apiRequest<OrderPreviewResponse>("/api/cart/preview", {
        method: "POST",
        body: JSON.stringify({}),
      }),
    onSuccess: (data) => {
      setPreview(data);
      setPreviewErr(null);
      setAckSelected([]);
      setIdempotencyKey(newIdemKey());
    },
    onError: (err) => {
      setPreview(null);
      setPreviewErr(err instanceof ApiClientError ? err.message : "Could not generate preview");
    },
  });

  useEffect(() => {
    if (cart && cart.items.length > 0 && !preview && !previewMut.isPending && !previewErr) {
      previewMut.mutate();
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [cart?.version, cart?.items.length]);

  useEffect(() => {
    if (!preview) return;
    const t = setInterval(() => setNowMs(Date.now()), 1000);
    return () => clearInterval(t);
  }, [preview]);

  const placeOrderMut = useMutation({
    mutationFn: () => {
      if (!preview) throw new Error("Missing preview");
      return apiRequest<OrderOut>("/api/orders", {
        method: "POST",
        body: JSON.stringify({
          confirmation_id: preview.confirmation_id,
          acknowledge: ackSelected,
          idempotency_key: idempotencyKey,
        }),
      });
    },
    onSuccess: async (order) => {
      await Promise.all([
        qc.invalidateQueries({ queryKey: ["cart"] }),
        qc.invalidateQueries({ queryKey: ["orders"] }),
      ]);
      if (order.awaiting_app_approval) {
        setApprovalOrder(order);
        showToast("ok", "Order created; confirm in-app approval below.");
        return;
      }
      showToast("ok", `Order ${order.order_number} placed!`);
      navigate(`/orders/${order.order_id}`);
    },
    onError: (err) => {
      if (err instanceof ApiClientError) {
        showToast("error", err.message);
        if (
          err.code === "CONFIRMATION_EXPIRED" ||
          err.code === "CONFIRMATION_STALE" ||
          err.code === "CONFIRMATION_ALREADY_USED"
        ) {
          previewMut.mutate();
        }
      } else {
        showToast("error", "Order placement failed");
      }
    },
  });

  const approveMut = useMutation({
    mutationFn: (orderId: string) =>
      apiRequest<OrderOut>(`/api/orders/${orderId}/approve`, { method: "POST" }),
    onSuccess: async (order) => {
      await qc.invalidateQueries({ queryKey: ["orders"] });
      showToast("ok", `Order ${order.order_number} approved!`);
      navigate(`/orders/${order.order_id}`);
    },
  });

  if (approvalOrder) {
    return (
      <div className="mx-auto max-w-xl rounded-2xl border border-[#1F6B4A] bg-white p-6 space-y-4">
        <div className="flex items-center gap-2 text-[#1F6B4A]">
          <ShieldCheck className="h-6 w-6" />
          <h1 className="text-xl font-extrabold text-[#17211C]">
            In-App Final Approval Required (AP1)
          </h1>
        </div>
        <p className="text-sm text-[#56635C]">
          Your security setting (<code>require_app_approval</code>) holds order{" "}
          <strong>{approvalOrder.order_number}</strong> until you click approve inside the app.
        </p>
        <div className="rounded-xl bg-[#FAF8F3] p-4 text-sm">
          <p className="font-bold text-[#17211C]">{approvalOrder.restaurant_name}</p>
          <p className="text-xs text-[#56635C] tabular-nums">
            Total: {formatInr(approvalOrder.total)} • ETA ~{approvalOrder.eta_minutes} min
          </p>
        </div>
        <div className="flex flex-wrap gap-3">
          <button
            type="button"
            disabled={approveMut.isPending}
            onClick={() => approveMut.mutate(approvalOrder.order_id)}
            className="min-h-[44px] rounded-xl bg-[#1F6B4A] px-5 text-sm font-semibold text-white hover:bg-[#18543A]"
          >
            {approveMut.isPending ? "Approving..." : "Approve & Dispatch Order"}
          </button>
          <Link
            to={`/orders/${approvalOrder.order_id}`}
            className="inline-flex min-h-[44px] items-center rounded-xl border border-[#D7DDD9] px-4 text-sm font-semibold text-[#17211C] hover:bg-[#F1EFE8]"
          >
            View Order Status
          </Link>
        </div>
      </div>
    );
  }

  if (!cart || cart.items.length === 0) {
    return (
      <div className="mx-auto max-w-xl rounded-2xl border border-[#D7DDD9] bg-white p-8 text-center">
        <h1 className="text-xl font-extrabold text-[#17211C]">Nothing to check out</h1>
        <p className="mt-1 text-sm text-[#56635C]">Add dishes to your cart first.</p>
        <Link
          to="/search"
          className="mt-4 inline-flex min-h-[44px] items-center rounded-xl bg-[#1F6B4A] px-5 text-sm font-semibold text-white hover:bg-[#18543A]"
        >
          Browse Dishes
        </Link>
      </div>
    );
  }

  const countdown = preview
    ? formatCountdown(preview.expires_at, nowMs)
    : { expired: false, label: "--:--" };
  const allAckChecked =
    preview !== null &&
    preview.requires_ack.every((code) => ackSelected.includes(code));

  return (
    <div className="mx-auto max-w-3xl space-y-5">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-2xl font-extrabold text-[#17211C]">
            Order Preview & Confirmation
          </h1>
          <p className="text-xs text-[#56635C]">
            Single-use server snapshot. Changes to your cart, profile, or address revoke this
            confirmation.
          </p>
        </div>

        {preview && (
          <div
            className={`inline-flex items-center gap-1.5 rounded-full px-3 py-1.5 text-xs font-bold tabular-nums ${
              countdown.expired
                ? "bg-[#FDF1F0] text-[#A8322A]"
                : "bg-[#EEF7F2] text-[#1F6B4A]"
            }`}
          >
            <Clock className="h-3.5 w-3.5" aria-hidden="true" />
            {countdown.expired ? "Preview expired" : `Expires in ${countdown.label}`}
          </div>
        )}
      </div>

      {previewErr && (
        <ErrorBanner
          message={previewErr}
          onRetry={() => previewMut.mutate()}
        />
      )}

      {previewMut.isPending && !preview && (
        <div className="h-64 animate-pulse rounded-2xl bg-[#F1EFE8]" />
      )}

      {preview && (
        <div className="space-y-4">
          {/* Restaurant & delivery address */}
          <section className="grid gap-4 sm:grid-cols-2">
            <div className="rounded-2xl border border-[#D7DDD9] bg-white p-4">
              <p className="text-xs font-bold uppercase tracking-wider text-[#56635C]">
                Restaurant
              </p>
              <p className="mt-1 text-base font-bold text-[#17211C]">
                {preview.restaurant.name}
              </p>
              <p className="text-xs text-[#56635C]">
                {preview.restaurant.city} • {preview.restaurant.cuisine} • ~
                {preview.eta_minutes} min ({preview.eta_basis})
              </p>
            </div>
            <div className="rounded-2xl border border-[#D7DDD9] bg-white p-4">
              <p className="text-xs font-bold uppercase tracking-wider text-[#56635C]">
                Delivery Location
              </p>
              <p className="mt-1 text-base font-bold text-[#17211C]">
                {preview.address_summary.label || "Default location"}
              </p>
              <p className="text-xs text-[#56635C]">
                {preview.address_summary.address_text}
              </p>
            </div>
          </section>

          {/* Items snapshot */}
          <section className="rounded-2xl border border-[#D7DDD9] bg-white p-5">
            <h2 className="text-sm font-bold text-[#17211C]">Itemized Snapshot</h2>
            <ul className="mt-3 divide-y divide-[#F1EFE8] text-sm">
              {preview.items.map((item) => (
                <li key={item.dish_id} className="flex justify-between py-2.5 tabular-nums">
                  <span>
                    <strong className="text-[#17211C]">{item.quantity}×</strong>{" "}
                    {item.name}
                  </span>
                  <span className="font-semibold text-[#17211C]">
                    {formatInr(item.line_total)}
                  </span>
                </li>
              ))}
            </ul>
            <div className="mt-3 border-t border-[#F1EFE8] pt-3 space-y-1 text-sm tabular-nums">
              <div className="flex justify-between text-[#56635C]">
                <span>Item Subtotal</span>
                <span>{formatInr(preview.subtotal)}</span>
              </div>
              <div className="flex justify-between text-lg font-extrabold text-[#17211C]">
                <span>Total</span>
                <span>{formatInr(preview.total)}</span>
              </div>
            </div>
          </section>

          {/* Diet & mandatory cross-contact warning */}
          <section className="rounded-2xl border border-[#F2B441] bg-[#FFFDF7] p-4 space-y-2 text-xs">
            <p className="font-bold text-[#17211C]">
              Active Guardrails: Diet <code>{preview.diet_allergen_summary.effective_diet}</code>{" "}
              • Profile allergens:{" "}
              {preview.diet_allergen_summary.profile_allergens.length > 0
                ? preview.diet_allergen_summary.profile_allergens
                    .map(formatAllergenLabel)
                    .join(", ")
                : "None"}
              {preview.diet_allergen_summary.order_exclude_allergens.length > 0 && (
                <>
                  {" "}
                  • Order exclusions:{" "}
                  {preview.diet_allergen_summary.order_exclude_allergens
                    .map(formatAllergenLabel)
                    .join(", ")}
                </>
              )}
            </p>
            <p className="flex items-start gap-2 rounded-lg bg-[#FFF1CC] px-3 py-2 font-medium text-[#6B4A00]">
              <AlertTriangle className="mt-0.5 h-4 w-4 shrink-0" />
              <span>{preview.cross_contact_warning}</span>
            </p>
          </section>

          {/* Acknowledgements if required */}
          {preview.requires_ack.length > 0 && (
            <section className="rounded-2xl border border-[#A8322A]/40 bg-[#FDF1F0] p-4 space-y-2">
              <p className="text-sm font-bold text-[#A8322A]">
                Explicit Acknowledgement Required
              </p>
              {preview.requires_ack.map((code) => {
                const label =
                  code === "over_budget"
                    ? `Confirm order total (${formatInr(preview.total)}) exceeds your configured budget (${formatInr(cart.budget)}).`
                    : code === "high_value"
                    ? `Confirm high-value order above ₹2,000 (${formatInr(preview.total)}).`
                    : `Acknowledge warning: ${code}`;
                const checked = ackSelected.includes(code);
                return (
                  <label
                    key={code}
                    className="flex cursor-pointer items-start gap-2.5 text-sm text-[#17211C]"
                  >
                    <input
                      type="checkbox"
                      checked={checked}
                      onChange={() =>
                        setAckSelected((prev) =>
                          prev.includes(code)
                            ? prev.filter((x) => x !== code)
                            : [...prev, code]
                        )
                      }
                      className="mt-1 h-4 w-4 accent-[#1F6B4A]"
                    />
                    <span>{label}</span>
                  </label>
                );
              })}
            </section>
          )}

          {/* Action bar */}
          <div className="flex flex-wrap items-center justify-between gap-3 rounded-2xl border border-[#D7DDD9] bg-white p-4">
            <Link
              to="/cart"
              className="inline-flex min-h-[44px] items-center rounded-xl border border-[#D7DDD9] px-4 text-sm font-semibold text-[#17211C] hover:bg-[#F1EFE8]"
            >
              ← Edit Cart
            </Link>

            {countdown.expired ? (
              <button
                type="button"
                disabled={previewMut.isPending}
                onClick={() => previewMut.mutate()}
                className="inline-flex min-h-[44px] items-center gap-2 rounded-xl bg-[#F2B441] px-5 text-sm font-bold text-[#17211C] hover:bg-[#E5A733]"
              >
                <RefreshCw className="h-4 w-4" />
                Refresh Preview
              </button>
            ) : (
              <button
                type="button"
                disabled={
                  !allAckChecked ||
                  placeOrderMut.isPending ||
                  !isOnline
                }
                onClick={() => placeOrderMut.mutate()}
                className="inline-flex min-h-[44px] items-center gap-2 rounded-xl bg-[#1F6B4A] px-6 text-sm font-bold text-white hover:bg-[#18543A] disabled:cursor-not-allowed disabled:opacity-50"
              >
                <CheckCircle2 className="h-4 w-4" />
                {placeOrderMut.isPending
                  ? "Placing Order..."
                  : `Confirm & Place Order • ${formatInr(preview.total)}`}
              </button>
            )}
          </div>
        </div>
      )}
    </div>
  );
}
