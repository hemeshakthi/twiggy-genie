import React, { useEffect, useState } from "react";
import * as Dialog from "@radix-ui/react-dialog";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import {
  AlertTriangle,
  ArrowLeft,
  CheckCircle2,
  ClipboardList,
  RefreshCw,
  ShieldCheck,
  X,
} from "lucide-react";
import { Link, useParams } from "react-router-dom";
import { ErrorBanner, OrderTimeline } from "../components/ui/Primitives";
import { useAppState } from "../context/AppStateContext";
import { apiRequest, ApiClientError } from "../lib/api";
import { formatInr, formatIstTime } from "../lib/format";
import type { OrderOut } from "../lib/types";

export function OrdersPage() {
  const qc = useQueryClient();
  const { addToCart, showToast } = useAppState();
  const [reorderingId, setReorderingId] = useState<string | null>(null);

  const ordersQuery = useQuery({
    queryKey: ["orders"],
    queryFn: () => apiRequest<OrderOut[]>("/api/orders"),
  });

  async function handleReorder(order: OrderOut) {
    setReorderingId(order.order_id);
    let addedCount = 0;
    let blockedCount = 0;
    for (const item of order.items) {
      try {
        const res = await addToCart({
          dishId: item.dish_id,
          dishName: item.dish_name,
          quantity: item.quantity,
          mode: "add",
        });
        if (res) addedCount += 1;
      } catch {
        blockedCount += 1;
      }
    }
    await qc.invalidateQueries({ queryKey: ["cart"] });
    setReorderingId(null);
    if (addedCount > 0 && blockedCount === 0) {
      showToast("ok", `Added ${addedCount} dish(es) from ${order.order_number} to cart`);
    } else if (blockedCount > 0) {
      showToast(
        "error",
        `Added ${addedCount} item(s); ${blockedCount} item(s) could not be added due to restrictions or availability.`
      );
    }
  }

  return (
    <div className="mx-auto max-w-4xl space-y-5">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-2xl font-extrabold text-[#17211C]">Order History</h1>
          <p className="text-sm text-[#56635C]">
            Real persisted orders and simulated delivery lifecycle state.
          </p>
        </div>
        <button
          type="button"
          onClick={() => void ordersQuery.refetch()}
          className="inline-flex min-h-[40px] items-center gap-1.5 rounded-xl border border-[#D7DDD9] bg-white px-3.5 text-xs font-semibold text-[#17211C] hover:bg-[#F1EFE8]"
        >
          <RefreshCw className="h-3.5 w-3.5" />
          Refresh
        </button>
      </div>

      {ordersQuery.isLoading && (
        <div className="space-y-3">
          {[1, 2, 3].map((i) => (
            <div key={i} className="h-28 animate-pulse rounded-2xl bg-[#F1EFE8]" />
          ))}
        </div>
      )}

      {ordersQuery.isError && (
        <ErrorBanner
          message="Could not load your orders."
          onRetry={() => void ordersQuery.refetch()}
        />
      )}

      {!ordersQuery.isLoading && (ordersQuery.data?.length || 0) === 0 && (
        <div className="rounded-2xl border border-[#D7DDD9] bg-white p-10 text-center">
          <ClipboardList className="mx-auto h-10 w-10 text-[#1F6B4A]" aria-hidden="true" />
          <h2 className="mt-3 text-lg font-bold text-[#17211C]">No orders yet</h2>
          <p className="mt-1 text-sm text-[#56635C]">
            Place an order through Checkout or Genie to track it live here.
          </p>
          <Link
            to="/search"
            className="mt-4 inline-flex min-h-[44px] items-center rounded-xl bg-[#1F6B4A] px-5 text-sm font-semibold text-white hover:bg-[#18543A]"
          >
            Explore Food
          </Link>
        </div>
      )}

      <ul className="space-y-3">
        {(ordersQuery.data || []).map((order) => (
          <li
            key={order.order_id}
            className="flex flex-col justify-between gap-4 rounded-2xl border border-[#D7DDD9] bg-white p-4 sm:flex-row sm:items-center"
          >
            <div>
              <div className="flex flex-wrap items-center gap-2">
                <span className="font-mono text-xs font-bold text-[#1F6B4A]">
                  {order.order_number}
                </span>
                <span
                  className={`rounded-full px-2.5 py-0.5 text-[11px] font-bold ${
                    order.status === "CANCELLED"
                      ? "bg-[#FDF1F0] text-[#A8322A]"
                      : order.status === "DELIVERED"
                      ? "bg-[#EEF7F2] text-[#1F6B4A]"
                      : "bg-[#FFF1CC] text-[#6B4A00]"
                  }`}
                >
                  {order.status.replace(/_/g, " ")}
                </span>
                {order.awaiting_app_approval && (
                  <span className="rounded-full bg-[#1F6B4A] px-2 py-0.5 text-[11px] font-bold text-white">
                    Awaiting App Approval
                  </span>
                )}
              </div>
              <h2 className="mt-1 text-base font-bold text-[#17211C]">
                {order.restaurant_name}
              </h2>
              <p className="text-xs text-[#56635C] tabular-nums">
                {order.items.length} line(s) • Total {formatInr(order.total)} • Placed{" "}
                {formatIstTime(order.placed_at)}
              </p>
            </div>

            <div className="flex flex-wrap items-center gap-2">
              <button
                type="button"
                disabled={reorderingId === order.order_id}
                onClick={() => void handleReorder(order)}
                className="min-h-[40px] rounded-xl border border-[#D7DDD9] px-3.5 text-xs font-semibold text-[#17211C] hover:bg-[#F1EFE8] disabled:opacity-50"
              >
                {reorderingId === order.order_id ? "Adding..." : "Reorder"}
              </button>
              <Link
                to={`/orders/${order.order_id}`}
                className="inline-flex min-h-[40px] items-center rounded-xl bg-[#1F6B4A] px-4 text-xs font-semibold text-white hover:bg-[#18543A]"
              >
                Track Details →
              </Link>
            </div>
          </li>
        ))}
      </ul>
    </div>
  );
}

export function OrderDetailPage() {
  const { id } = useParams<{ id: string }>();
  const qc = useQueryClient();
  const { showToast } = useAppState();
  const [cancelOpen, setCancelOpen] = useState(false);
  const [cancelReason, setCancelReason] = useState("Changed my mind");
  const [streamState, setStreamState] = useState<"connecting" | "live" | "reconnecting" | "closed">("connecting");

  const orderQuery = useQuery({
    queryKey: ["order", id],
    queryFn: () => apiRequest<OrderOut>(`/api/orders/${id}`),
    initialData: () => qc.getQueryData<OrderOut[]>(["orders"])?.find((o) => o.order_id === id),
    enabled: Boolean(id),
    refetchInterval: (q) => {
      const status = q.state.data?.status;
      if (!status || status === "DELIVERED" || status === "CANCELLED") return false;
      return streamState === "live" ? false : 5000;
    },
  });

  const orderStatus = orderQuery.data?.status;
  const isActiveOrder = Boolean(
    orderStatus && orderStatus !== "DELIVERED" && orderStatus !== "CANCELLED"
  );
  useEffect(() => {
    if (!id || !isActiveOrder) {
      if (orderStatus === "DELIVERED" || orderStatus === "CANCELLED") {
        setStreamState("closed");
      }
      return;
    }

    let closedByClient = false;
    setStreamState("connecting");
    const es = new EventSource(`/api/orders/${id}/events`, { withCredentials: true });

    es.onopen = () => {
      setStreamState("live");
    };
    es.addEventListener("state", (ev) => {
      setStreamState("live");
      try {
        const payload = JSON.parse((ev as MessageEvent).data) as { order?: OrderOut };
        if (payload.order) {
          qc.setQueryData(["order", id], payload.order);
          if (payload.order.status === "DELIVERED" || payload.order.status === "CANCELLED") {
            closedByClient = true;
            setStreamState("closed");
            es.close();
          }
        }
      } catch {
        // ignore malformed frame
      }
    });
    es.addEventListener("event", () => {
      setStreamState("live");
    });
    es.addEventListener("heartbeat", () => {
      setStreamState("live");
    });
    es.addEventListener("done", (ev) => {
      try {
        const d = JSON.parse((ev as MessageEvent).data) as { terminal?: boolean };
        if (d.terminal) {
          closedByClient = true;
          setStreamState("closed");
          es.close();
          void qc.invalidateQueries({ queryKey: ["orders"] });
        }
      } catch {
        // reconnect will handle non-terminal timeout
      }
    });
    es.onerror = () => {
      if (closedByClient) return;
      setStreamState("reconnecting");
      void orderQuery.refetch();
    };

    return () => {
      closedByClient = true;
      es.close();
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [id, isActiveOrder]);

  const cancelMut = useMutation({
    mutationFn: () =>
      apiRequest<OrderOut>(`/api/orders/${id}/cancel`, {
        method: "POST",
        body: JSON.stringify({ reason: cancelReason }),
      }),
    onSuccess: async (updated) => {
      qc.setQueryData(["order", id], updated);
      await qc.invalidateQueries({ queryKey: ["orders"] });
      setCancelOpen(false);
      showToast("ok", "Order cancelled");
    },
    onError: (err) => {
      setCancelOpen(false);
      showToast(
        "error",
        err instanceof ApiClientError ? err.message : "Could not cancel order"
      );
    },
  });

  const approveMut = useMutation({
    mutationFn: () =>
      apiRequest<OrderOut>(`/api/orders/${id}/approve`, { method: "POST" }),
    onSuccess: async (updated) => {
      qc.setQueryData(["order", id], updated);
      await qc.invalidateQueries({ queryKey: ["orders"] });
      showToast("ok", "Order approved!");
    },
  });

  const order = orderQuery.data;
  const cancellable = order && (order.status === "PLACED" || order.status === "ACCEPTED");

  return (
    <div className="mx-auto max-w-3xl space-y-5">
      <Link
        to="/orders"
        className="inline-flex items-center gap-1.5 text-sm font-semibold text-[#1F6B4A] hover:underline"
      >
        <ArrowLeft className="h-4 w-4" />
        Back to Orders
      </Link>

      {orderQuery.isLoading && <div className="h-64 animate-pulse rounded-2xl bg-[#F1EFE8]" />}
      {orderQuery.isError && (
        <ErrorBanner
          message="Could not load order details."
          onRetry={() => void orderQuery.refetch()}
        />
      )}

      {order && (
        <>
          <section className="rounded-2xl border border-[#D7DDD9] bg-white p-5">
            <div className="flex flex-wrap items-start justify-between gap-3">
              <div>
                <p className="font-mono text-xs font-bold text-[#1F6B4A]">
                  {order.order_number}
                </p>
                <h1 className="mt-1 text-2xl font-extrabold text-[#17211C]">
                  {order.restaurant_name}
                </h1>
                <p className="text-xs text-[#56635C] tabular-nums">
                  Placed {formatIstTime(order.placed_at)} • ETA ~{order.eta_minutes} min (
                  {order.eta_basis})
                </p>
              </div>
              <span
                className={`rounded-full px-3 py-1 text-xs font-bold ${
                  order.status === "CANCELLED"
                    ? "bg-[#FDF1F0] text-[#A8322A]"
                    : order.status === "DELIVERED"
                    ? "bg-[#EEF7F2] text-[#1F6B4A]"
                    : "bg-[#FFF1CC] text-[#6B4A00]"
                }`}
              >
                {order.status.replace(/_/g, " ")}
              </span>
            </div>

            {order.status !== "DELIVERED" && order.status !== "CANCELLED" && (
              <div className="mt-2 inline-flex items-center gap-2 rounded-full border border-[#D7DDD9] bg-[#FAF8F3] px-3 py-1 text-[11px] font-semibold text-[#56635C]">
                <span
                  className={`h-2 w-2 rounded-full ${
                    streamState === "live"
                      ? "bg-[#1F6B4A]"
                      : streamState === "reconnecting"
                      ? "bg-[#9E6B00] animate-pulse"
                      : "bg-[#56635C]"
                  }`}
                />
                {streamState === "reconnecting"
                  ? "Reconnecting to live SSE stream…"
                  : streamState === "live"
                  ? "Live SSE order updates active"
                  : "Connecting live updates…"}
              </div>
            )}

            {order.awaiting_app_approval && order.status !== "CANCELLED" && (
              <div className="mt-4 flex flex-wrap items-center justify-between gap-3 rounded-xl border border-[#1F6B4A] bg-[#EEF7F2] p-4 text-sm">
                <div className="flex items-center gap-2 font-semibold text-[#17211C]">
                  <ShieldCheck className="h-5 w-5 text-[#1F6B4A]" />
                  <span>This order is awaiting your in-app approval.</span>
                </div>
                <button
                  type="button"
                  disabled={approveMut.isPending}
                  onClick={() => approveMut.mutate()}
                  className="min-h-[40px] rounded-xl bg-[#1F6B4A] px-4 text-xs font-semibold text-white hover:bg-[#18543A]"
                >
                  {approveMut.isPending ? "Approving..." : "Approve Order"}
                </button>
              </div>
            )}

            <div className="mt-5">
              <OrderTimeline status={order.status} events={order.events} />
            </div>

            {cancellable && (
              <div className="mt-5 border-t border-[#F1EFE8] pt-4 flex justify-end">
                <button
                  type="button"
                  onClick={() => setCancelOpen(true)}
                  className="min-h-[40px] rounded-xl border border-[#A8322A]/40 px-4 text-xs font-semibold text-[#A8322A] hover:bg-[#FDF1F0]"
                >
                  Cancel Order
                </button>
              </div>
            )}

            {order.status === "PREPARING" && (
              <p className="mt-4 inline-flex items-center gap-1.5 text-xs text-[#56635C]">
                <AlertTriangle className="h-3.5 w-3.5 text-[#9E6B00]" />
                Cancellation is locked once kitchen preparation begins.
              </p>
            )}
          </section>

          <section className="rounded-2xl border border-[#D7DDD9] bg-white p-5">
            <h2 className="text-sm font-bold text-[#17211C]">Items & Total</h2>
            <ul className="mt-2 divide-y divide-[#F1EFE8] text-sm">
              {order.items.map((item, idx) => (
                <li
                  key={`${item.dish_id}-${item.participant_name || "solo"}-${idx}`}
                  className="flex justify-between gap-2 py-2 tabular-nums"
                >
                  <span className="flex flex-wrap items-center gap-2">
                    <span>
                      <strong>{item.quantity}×</strong> {item.dish_name}
                    </span>
                    {item.participant_name && (
                      <span className="rounded-full bg-[#EEF7F2] px-2 py-0.5 text-[11px] font-semibold text-[#1F6B4A]">
                        For {item.participant_name}
                      </span>
                    )}
                  </span>
                  <span className="font-semibold">{formatInr(item.line_total)}</span>
                </li>
              ))}
            </ul>
            <div className="mt-3 flex justify-between border-t border-[#F1EFE8] pt-3 text-base font-extrabold text-[#17211C] tabular-nums">
              <span>Total</span>
              <span>{formatInr(order.total)}</span>
            </div>
          </section>
        </>
      )}

      <Dialog.Root open={cancelOpen} onOpenChange={setCancelOpen}>
        <Dialog.Portal>
          <Dialog.Overlay className="fixed inset-0 z-50 bg-black/50" />
          <Dialog.Content className="fixed left-1/2 top-1/2 z-50 w-[92vw] max-w-md -translate-x-1/2 -translate-y-1/2 rounded-2xl border border-[#D7DDD9] bg-white p-6 shadow-xl">
            <div className="flex items-start justify-between">
              <Dialog.Title className="text-lg font-bold text-[#17211C]">
                Cancel this order?
              </Dialog.Title>
              <button
                type="button"
                onClick={() => setCancelOpen(false)}
                aria-label="Close"
                className="rounded-lg p-1 text-[#56635C] hover:bg-[#F1EFE8]"
              >
                <X className="h-5 w-5" />
              </button>
            </div>
            <p className="mt-2 text-sm text-[#56635C]">
              Orders can only be cancelled during <code>PLACED</code> or <code>ACCEPTED</code>.
            </p>
            <label className="mt-3 block text-xs font-semibold text-[#17211C]">
              Reason
              <input
                type="text"
                value={cancelReason}
                onChange={(e) => setCancelReason(e.target.value)}
                className="mt-1 h-10 w-full rounded-lg border border-[#D7DDD9] px-3 text-sm"
              />
            </label>
            <div className="mt-5 flex justify-end gap-2">
              <button
                type="button"
                onClick={() => setCancelOpen(false)}
                className="min-h-[40px] rounded-lg border border-[#D7DDD9] px-4 text-xs font-semibold"
              >
                Keep Order
              </button>
              <button
                type="button"
                disabled={cancelMut.isPending}
                onClick={() => cancelMut.mutate()}
                className="inline-flex min-h-[40px] items-center gap-1 rounded-lg bg-[#A8322A] px-4 text-xs font-semibold text-white hover:bg-[#8E2821]"
              >
                <CheckCircle2 className="h-3.5 w-3.5" />
                {cancelMut.isPending ? "Cancelling..." : "Confirm Cancel"}
              </button>
            </div>
          </Dialog.Content>
        </Dialog.Portal>
      </Dialog.Root>
    </div>
  );
}
