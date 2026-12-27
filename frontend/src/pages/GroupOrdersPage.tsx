import React, { useEffect, useMemo, useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import {
  AlertTriangle,
  Check,
  Copy,
  Lock,
  Plus,
  RefreshCw,
  Search,
  ShieldAlert,
  ShoppingBag,
  Trash2,
  UserMinus,
  Users,
  XCircle,
} from "lucide-react";
import { Link, useNavigate, useParams } from "react-router-dom";
import { DietBadge, ErrorBanner } from "../components/ui/Primitives";
import { useAppState } from "../context/AppStateContext";
import { apiRequest, ApiClientError } from "../lib/api";
import { formatInr, formatIstTime } from "../lib/format";
import type {
  AllergenType,
  CreateGroupResponse,
  DietType,
  GroupListItemOut,
  GroupStateOut,
  JoinGroupResponse,
  OrderOut,
  OrderPreviewResponse,
  SearchResponse,
} from "../lib/types";

const ALL_DIETS: { value: DietType; label: string }[] = [
  { value: "veg", label: "Veg" },
  { value: "jain", label: "Jain" },
  { value: "eggetarian", label: "Eggetarian" },
  { value: "nonveg", label: "Non-veg" },
];

const ALL_ALLERGENS: AllergenType[] = [
  "dairy",
  "gluten",
  "peanut",
  "tree_nut",
  "soy",
  "egg",
  "shellfish",
];

interface StoredTokens {
  byGroupId: Record<string, string>;
  byInvite: Record<string, { groupId: string; token: string }>;
}

const STORAGE_KEY = "twiggy_group_tokens_v1";

function loadStoredTokens(): StoredTokens {
  try {
    const raw = sessionStorage.getItem(STORAGE_KEY);
    if (raw) {
      const parsed = JSON.parse(raw) as StoredTokens;
      return {
        byGroupId: parsed.byGroupId || {},
        byInvite: parsed.byInvite || {},
      };
    }
  } catch {
    // ignore storage errors
  }
  return { byGroupId: {}, byInvite: {} };
}

function saveGroupToken(groupId: string, token: string, inviteToken?: string): void {
  try {
    const cur = loadStoredTokens();
    cur.byGroupId[groupId] = token;
    if (inviteToken) {
      cur.byInvite[inviteToken] = { groupId, token };
    }
    sessionStorage.setItem(STORAGE_KEY, JSON.stringify(cur));
  } catch {
    // ignore storage errors
  }
}

function getGroupToken(groupId: string): string | null {
  return loadStoredTokens().byGroupId[groupId] || null;
}

function groupHeaders(groupId: string): Record<string, string> {
  const tok = getGroupToken(groupId);
  return tok ? { "X-Group-Token": tok } : {};
}

function GroupStatusBadge({ status }: { status: string }) {
  const styles: Record<string, string> = {
    OPEN: "bg-[#EEF7F2] text-[#1F6B4A]",
    PREVIEWED: "bg-[#FFF1CC] text-[#6B4A00]",
    PLACED: "bg-[#1F6B4A] text-white",
    EXPIRED: "bg-[#F1EFE8] text-[#56635C]",
    CANCELLED: "bg-[#FDF1F0] text-[#A8322A]",
  };
  return (
    <span
      className={`inline-flex items-center rounded-full px-2.5 py-0.5 text-[11px] font-bold uppercase tracking-wide ${
        styles[status] || "bg-[#F1EFE8] text-[#56635C]"
      }`}
    >
      {status}
    </span>
  );
}

export function GroupSessionWorkspace({
  groupId,
  initialInvitePath,
}: {
  groupId: string;
  initialInvitePath?: string | null;
}) {
  const qc = useQueryClient();
  const navigate = useNavigate();
  const { showToast } = useAppState();
  const [dishQuery, setDishQuery] = useState("");
  const [submittedQuery, setSubmittedQuery] = useState("");
  const [copied, setCopied] = useState(false);
  const [preview, setPreview] = useState<OrderPreviewResponse | null>(null);
  const [acks, setAcks] = useState<Record<string, boolean>>({});
  const [actionError, setActionError] = useState<string | null>(null);
  const [idemKey, setIdemKey] = useState<string>("");

  const stateQuery = useQuery({
    queryKey: ["group-state", groupId],
    queryFn: () =>
      apiRequest<GroupStateOut>(`/api/groups/${groupId}`, {
        headers: groupHeaders(groupId),
        skipAuthRedirect: true,
      }),
    refetchInterval: (query) => {
      const st = query.state.data?.status;
      return st === "OPEN" || st === "PREVIEWED" ? 8000 : false;
    },
    retry: false,
  });

  const group = stateQuery.data;

  // Clear stale preview UI whenever group version changes or server drops active_confirmation_id
  useEffect(() => {
    if (group && !group.active_confirmation_id && preview) {
      setPreview(null);
      setAcks({});
    }
  }, [group?.version, group?.active_confirmation_id]);

  const catQuery = useQuery({
    queryKey: ["group-catalogue", groupId, submittedQuery, group?.restaurant?.id],
    queryFn: () => {
      const params = new URLSearchParams();
      if (submittedQuery.trim()) params.set("q", submittedQuery.trim());
      params.set("limit", "18");
      return apiRequest<SearchResponse>(
        `/api/groups/${groupId}/catalogue?${params.toString()}`,
        {
          headers: groupHeaders(groupId),
          skipAuthRedirect: true,
        }
      );
    },
    enabled: Boolean(group && (group.status === "OPEN" || group.status === "PREVIEWED")),
    retry: false,
  });

  const mutateItemMut = useMutation({
    mutationFn: (vars: { dish_id: string; quantity: number; mode: "add" | "set" }) =>
      apiRequest<GroupStateOut>(`/api/groups/${groupId}/items`, {
        method: "POST",
        headers: groupHeaders(groupId),
        body: JSON.stringify(vars),
        skipAuthRedirect: true,
      }),
    onSuccess: (next) => {
      setActionError(null);
      qc.setQueryData(["group-state", groupId], next);
      void qc.invalidateQueries({ queryKey: ["group-catalogue", groupId] });
      showToast("ok", "Group basket updated.");
    },
    onError: (err) => {
      const msg = err instanceof ApiClientError ? err.message : "Could not update item.";
      setActionError(msg);
      showToast("error", msg);
    },
  });

  const removeMemberMut = useMutation({
    mutationFn: (participantId: string) =>
      apiRequest<GroupStateOut>(`/api/groups/${groupId}/members/${participantId}`, {
        method: "DELETE",
        skipAuthRedirect: true,
      }),
    onSuccess: (next) => {
      setActionError(null);
      qc.setQueryData(["group-state", groupId], next);
      showToast("ok", "Participant removed and their items cleared.");
    },
    onError: (err) => {
      showToast("error", err instanceof ApiClientError ? err.message : "Could not remove member.");
    },
  });

  const closeGroupMut = useMutation({
    mutationFn: () =>
      apiRequest<GroupStateOut>(`/api/groups/${groupId}/close`, {
        method: "POST",
        skipAuthRedirect: true,
      }),
    onSuccess: (next) => {
      qc.setQueryData(["group-state", groupId], next);
      setPreview(null);
      void qc.invalidateQueries({ queryKey: ["groups-list"] });
      showToast("ok", "Group session closed without placing an order.");
    },
    onError: (err) => {
      showToast("error", err instanceof ApiClientError ? err.message : "Could not close group.");
    },
  });

  const previewMut = useMutation({
    mutationFn: () =>
      apiRequest<OrderPreviewResponse>(`/api/groups/${groupId}/preview`, {
        method: "POST",
        skipAuthRedirect: true,
      }),
    onSuccess: (prev) => {
      setActionError(null);
      setPreview(prev);
      setAcks({});
      setIdemKey(`grp-${groupId}-${prev.confirmation_id.slice(0, 8)}-${Date.now()}`);
      void stateQuery.refetch();
      showToast("ok", "Group order preview is ready.");
    },
    onError: (err) => {
      const msg = err instanceof ApiClientError ? err.message : "Preview failed.";
      setActionError(msg);
      showToast("error", msg);
    },
  });

  const placeOrderMut = useMutation({
    mutationFn: () => {
      if (!preview) throw new Error("Missing preview");
      const acceptedAcks = preview.requires_ack.filter((a) => acks[a]);
      return apiRequest<OrderOut>(`/api/groups/${groupId}/orders`, {
        method: "POST",
        body: JSON.stringify({
          confirmation_id: preview.confirmation_id,
          acknowledge: acceptedAcks,
          idempotency_key: idemKey || `grp-${Date.now()}`,
        }),
        skipAuthRedirect: true,
      });
    },
    onSuccess: (order) => {
      setActionError(null);
      setPreview(null);
      void stateQuery.refetch();
      void qc.invalidateQueries({ queryKey: ["groups-list"] });
      void qc.invalidateQueries({ queryKey: ["orders"] });
      showToast("ok", `Group order ${order.order_number} placed!`);
      navigate(`/orders/${order.order_id}`);
    },
    onError: (err) => {
      const msg = err instanceof ApiClientError ? err.message : "Order placement failed.";
      setActionError(msg);
      showToast("error", msg);
      if (err instanceof ApiClientError && err.code === "CONFIRMATION_STALE") {
        setPreview(null);
        void stateQuery.refetch();
      }
    },
  });

  const itemsByDishForMe = useMemo(() => {
    const map: Record<string, number> = {};
    if (!group) return map;
    for (const it of group.items) {
      if (it.participant_id === group.my_participant_id) {
        map[it.dish_id] = (map[it.dish_id] || 0) + it.quantity;
      }
    }
    return map;
  }, [group]);

  if (stateQuery.isLoading) {
    return <div className="h-56 animate-pulse rounded-2xl bg-[#F1EFE8]" />;
  }

  if (stateQuery.isError || !group) {
    const err = stateQuery.error as ApiClientError | null;
    return (
      <ErrorBanner
        message={err?.message || "Could not load group session."}
        onRetry={() => void stateQuery.refetch()}
      />
    );
  }

  const isMutable = group.status === "OPEN" || group.status === "PREVIEWED";
  const allAcksChecked =
    !preview || preview.requires_ack.every((req) => Boolean(acks[req]));

  const copyInvite = async () => {
    if (!initialInvitePath) return;
    const url = `${window.location.origin}${initialInvitePath}`;
    try {
      await navigator.clipboard.writeText(url);
      setCopied(true);
      setTimeout(() => setCopied(false), 2000);
      showToast("ok", "Invite link copied!");
    } catch {
      showToast("error", "Could not access clipboard. Copy the URL shown below.");
    }
  };

  return (
    <div className="space-y-5">
      {/* Header Banner */}
      <section className="rounded-2xl border border-[#D7DDD9] bg-white p-5 space-y-3">
        <div className="flex flex-wrap items-start justify-between gap-3">
          <div>
            <div className="flex flex-wrap items-center gap-2">
              <h2 className="text-xl font-extrabold text-[#17211C]">{group.title}</h2>
              <GroupStatusBadge status={group.status} />
              <span className="rounded-full bg-[#FAF8F3] border border-[#D7DDD9] px-2 py-0.5 font-mono text-[11px] font-semibold text-[#56635C]">
                v{group.version}
              </span>
            </div>
            <p className="mt-1 text-xs text-[#56635C]">
              Expires: <strong>{formatIstTime(group.expires_at)}</strong>
              {group.restaurant ? (
                <>
                  {" "}
                  • Locked restaurant: <strong>{group.restaurant.name}</strong> ({group.restaurant.city})
                </>
              ) : (
                " • Restaurant locks when the first dish is added"
              )}
            </p>
          </div>

          <div className="flex flex-wrap items-center gap-2">
            <button
              type="button"
              onClick={() => void stateQuery.refetch()}
              className="inline-flex min-h-[40px] items-center gap-1.5 rounded-xl border border-[#D7DDD9] px-3 text-xs font-semibold text-[#17211C] hover:border-[#1F6B4A]"
            >
              <RefreshCw className="h-3.5 w-3.5" aria-hidden="true" />
              Refresh
            </button>
            {group.my_role === "owner" && isMutable && (
              <button
                type="button"
                disabled={closeGroupMut.isPending}
                onClick={() => closeGroupMut.mutate()}
                className="inline-flex min-h-[40px] items-center gap-1.5 rounded-xl border border-[#A8322A]/40 px-3 text-xs font-semibold text-[#A8322A] hover:bg-[#FDF1F0] disabled:opacity-50"
              >
                <XCircle className="h-3.5 w-3.5" aria-hidden="true" />
                Close Group
              </button>
            )}
          </div>
        </div>

        {initialInvitePath && group.my_role === "owner" && isMutable && (
          <div className="flex flex-wrap items-center justify-between gap-2 rounded-xl border border-[#1F6B4A]/30 bg-[#EEF7F2] px-4 py-2.5 text-xs">
            <div className="min-w-0 flex-1">
              <p className="font-bold text-[#1F6B4A]">Shareable Invite Link</p>
              <p className="truncate font-mono text-[11px] text-[#17211C]">
                {`${window.location.origin}${initialInvitePath}`}
              </p>
            </div>
            <button
              type="button"
              onClick={() => void copyInvite()}
              className="inline-flex min-h-[38px] items-center gap-1.5 rounded-lg bg-[#1F6B4A] px-3 font-semibold text-white hover:bg-[#18543A]"
            >
              {copied ? <Check className="h-3.5 w-3.5" /> : <Copy className="h-3.5 w-3.5" />}
              {copied ? "Copied" : "Copy Link"}
            </button>
          </div>
        )}

        {group.status === "PLACED" && group.placed_order_id && (
          <div className="flex flex-wrap items-center justify-between gap-3 rounded-xl border border-[#1F6B4A] bg-[#EEF7F2] p-3.5 text-xs">
            <p className="font-bold text-[#1F6B4A]">
              Order placed by group host! Live tracking is active.
            </p>
            {group.my_role === "owner" && (
              <Link
                to={`/orders/${group.placed_order_id}`}
                className="inline-flex min-h-[38px] items-center rounded-lg bg-[#1F6B4A] px-4 font-semibold text-white hover:bg-[#18543A]"
              >
                Track Group Order →
              </Link>
            )}
          </div>
        )}

        {group.warnings.length > 0 && (
          <div className="rounded-xl border border-[#F2B441] bg-[#FFF8E6] px-3.5 py-2.5 text-xs text-[#6B4A00]">
            {group.warnings.map((w, idx) => (
              <p key={idx} className="flex items-start gap-1.5">
                <AlertTriangle className="mt-0.5 h-3.5 w-3.5 shrink-0" aria-hidden="true" />
                <span>{w}</span>
              </p>
            ))}
          </div>
        )}

        {actionError && <ErrorBanner message={actionError} />}
      </section>

      <div className="grid gap-5 lg:grid-cols-12">
        {/* Left column: Participants + Basket */}
        <div className="space-y-5 lg:col-span-5">
          <section className="rounded-2xl border border-[#D7DDD9] bg-white p-5 space-y-3">
            <div className="flex items-center justify-between">
              <h3 className="text-sm font-extrabold text-[#17211C]">
                Participants ({group.participants.length})
              </h3>
              {group.per_person_budget && (
                <span className="rounded-full bg-[#FFF1CC] px-2.5 py-0.5 text-[11px] font-bold text-[#6B4A00] tabular-nums">
                  Budget cap: {formatInr(group.per_person_budget)}/person
                </span>
              )}
            </div>
            <p className="rounded-xl bg-[#FAF8F3] px-3 py-2 text-[11px] text-[#56635C]">
              {group.budget_split_note}
            </p>
            <ul className="divide-y divide-[#F1EFE8]">
              {group.participants.map((p) => (
                <li key={p.id} className="flex items-center justify-between gap-2 py-2.5 text-xs">
                  <div className="min-w-0">
                    <div className="flex flex-wrap items-center gap-1.5">
                      <span className="font-bold text-[#17211C]">{p.display_name}</span>
                      <span
                        className={`rounded-full px-2 py-0.5 text-[10px] font-bold uppercase ${
                          p.role === "owner"
                            ? "bg-[#1F6B4A] text-white"
                            : "bg-[#F1EFE8] text-[#56635C]"
                        }`}
                      >
                        {p.role}
                      </span>
                      {p.id === group.my_participant_id && (
                        <span className="rounded-full bg-[#EEF7F2] px-2 py-0.5 text-[10px] font-bold text-[#1F6B4A]">
                          You
                        </span>
                      )}
                    </div>
                    <p className="mt-0.5 text-[11px] text-[#56635C]">
                      Diet: <strong className="uppercase">{p.diet}</strong>
                      {" • "}
                      Allergens:{" "}
                      <strong>{p.allergens.length ? p.allergens.join(", ") : "None"}</strong>
                    </p>
                    {p.budget_status && (
                      <p className="text-[11px] font-semibold text-[#6B4A00]">{p.budget_status}</p>
                    )}
                  </div>
                  <div className="flex shrink-0 items-center gap-2">
                    <span className="font-bold text-[#17211C] tabular-nums">
                      {formatInr(p.subtotal)}
                    </span>
                    {group.my_role === "owner" && p.role !== "owner" && isMutable && (
                      <button
                        type="button"
                        aria-label={`Remove ${p.display_name}`}
                        disabled={removeMemberMut.isPending}
                        onClick={() => removeMemberMut.mutate(p.id)}
                        className="inline-flex min-h-[34px] items-center gap-1 rounded-lg border border-[#D7DDD9] px-2 text-[11px] font-semibold text-[#A8322A] hover:bg-[#FDF1F0]"
                      >
                        <UserMinus className="h-3.5 w-3.5" aria-hidden="true" />
                        Remove
                      </button>
                    )}
                  </div>
                </li>
              ))}
            </ul>
          </section>

          {/* Group Basket */}
          <section className="rounded-2xl border border-[#D7DDD9] bg-white p-5 space-y-3">
            <div className="flex items-center justify-between">
              <h3 className="flex items-center gap-1.5 text-sm font-extrabold text-[#17211C]">
                <ShoppingBag className="h-4 w-4 text-[#1F6B4A]" aria-hidden="true" />
                Group Basket
              </h3>
              <span className="text-sm font-extrabold text-[#17211C] tabular-nums">
                {formatInr(group.total)}
              </span>
            </div>

            {group.items.length === 0 ? (
              <p className="rounded-xl border border-dashed border-[#D7DDD9] bg-[#FAF8F3] p-4 text-xs text-[#56635C]">
                No items in this group basket yet. Use the dish finder to add your safe picks.
              </p>
            ) : (
              <ul className="divide-y divide-[#F1EFE8]">
                {group.items.map((item) => {
                  const isMine = item.participant_id === group.my_participant_id;
                  return (
                    <li key={item.id} className="py-2.5 text-xs space-y-1">
                      <div className="flex items-start justify-between gap-2">
                        <div className="min-w-0">
                          <div className="flex items-center gap-1.5">
                            <DietBadge vegType={item.veg_type} jainFriendly={item.jain_friendly} />
                            <span className="font-bold text-[#17211C]">{item.dish_name}</span>
                          </div>
                          <p className="text-[11px] text-[#56635C]">
                            Added by <strong>{item.participant_name}</strong> •{" "}
                            {formatInr(item.unit_price)} each
                          </p>
                          {!item.eligible && (
                            <p className="font-bold text-[#A8322A]">
                              Blocked: {item.blocked_reasons.join(", ")}
                            </p>
                          )}
                        </div>
                        <span className="font-bold text-[#17211C] tabular-nums">
                          {formatInr(item.line_total)}
                        </span>
                      </div>

                      {isMine && isMutable ? (
                        <div className="flex items-center gap-2 pt-1">
                          <button
                            type="button"
                            aria-label={`Decrease quantity of ${item.dish_name}`}
                            disabled={mutateItemMut.isPending}
                            onClick={() =>
                              mutateItemMut.mutate({
                                dish_id: item.dish_id,
                                quantity: Math.max(0, item.quantity - 1),
                                mode: "set",
                              })
                            }
                            className="inline-flex h-8 w-8 items-center justify-center rounded-lg border border-[#D7DDD9] font-bold hover:border-[#1F6B4A]"
                          >
                            −
                          </button>
                          <span className="min-w-[20px] text-center font-bold tabular-nums">
                            {item.quantity}
                          </span>
                          <button
                            type="button"
                            aria-label={`Increase quantity of ${item.dish_name}`}
                            disabled={mutateItemMut.isPending}
                            onClick={() =>
                              mutateItemMut.mutate({
                                dish_id: item.dish_id,
                                quantity: item.quantity + 1,
                                mode: "set",
                              })
                            }
                            className="inline-flex h-8 w-8 items-center justify-center rounded-lg border border-[#D7DDD9] font-bold hover:border-[#1F6B4A]"
                          >
                            +
                          </button>
                          <button
                            type="button"
                            aria-label={`Remove ${item.dish_name}`}
                            disabled={mutateItemMut.isPending}
                            onClick={() =>
                              mutateItemMut.mutate({
                                dish_id: item.dish_id,
                                quantity: 0,
                                mode: "set",
                              })
                            }
                            className="ml-auto inline-flex h-8 items-center gap-1 rounded-lg px-2 text-[11px] font-semibold text-[#A8322A] hover:bg-[#FDF1F0]"
                          >
                            <Trash2 className="h-3.5 w-3.5" aria-hidden="true" />
                            Remove
                          </button>
                        </div>
                      ) : (
                        <p className="text-[11px] text-[#56635C]">
                          Qty: <strong className="tabular-nums">{item.quantity}</strong>
                          {!isMine && " (owned by another participant)"}
                        </p>
                      )}
                    </li>
                  );
                })}
              </ul>
            )}

            {/* Owner Checkout Box */}
            {group.my_role === "owner" && isMutable && group.items.length > 0 && (
              <div className="border-t border-[#F1EFE8] pt-3 space-y-3">
                <button
                  type="button"
                  disabled={previewMut.isPending}
                  onClick={() => previewMut.mutate()}
                  className="inline-flex min-h-[44px] w-full items-center justify-center rounded-xl bg-[#1F6B4A] px-4 text-xs font-bold text-white hover:bg-[#18543A] disabled:opacity-50"
                >
                  {previewMut.isPending ? "Calculating Preview..." : "Preview Group Order"}
                </button>

                {preview && (
                  <div className="rounded-xl border border-[#1F6B4A]/40 bg-[#FAF8F3] p-3.5 space-y-2.5 text-xs">
                    <div className="flex items-center justify-between font-bold text-[#17211C]">
                      <span>Confirmed Group Total</span>
                      <span className="text-sm tabular-nums">{formatInr(preview.total)}</span>
                    </div>
                    <p className="text-[11px] text-[#56635C]">
                      ETA ~{preview.eta_minutes} mins ({preview.eta_basis}) • Items subtotal{" "}
                      {formatInr(preview.subtotal)}
                    </p>
                    <p className="rounded-lg bg-[#FFF8E6] p-2 text-[11px] text-[#6B4A00]">
                      <ShieldAlert className="mr-1 inline h-3.5 w-3.5" aria-hidden="true" />
                      {preview.cross_contact_warning}
                    </p>
                    {preview.requires_ack.map((req) => (
                      <label
                        key={req}
                        className="flex cursor-pointer items-start gap-2 rounded-lg border border-[#D7DDD9] bg-white p-2 font-semibold text-[#17211C]"
                      >
                        <input
                          type="checkbox"
                          checked={Boolean(acks[req])}
                          onChange={(e) =>
                            setAcks((prev) => ({ ...prev, [req]: e.target.checked }))
                          }
                          className="mt-0.5 h-4 w-4 accent-[#1F6B4A]"
                        />
                        <span>
                          {req === "high_value"
                            ? "Confirm high-value group order above ₹2,000"
                            : req === "over_budget"
                            ? "Acknowledge host budget threshold exceeded"
                            : `Acknowledge ${req.replace("_", " ")}`}
                        </span>
                      </label>
                    ))}
                    <button
                      type="button"
                      disabled={!allAcksChecked || placeOrderMut.isPending}
                      onClick={() => placeOrderMut.mutate()}
                      className="inline-flex min-h-[44px] w-full items-center justify-center rounded-xl bg-[#F2B441] px-4 text-xs font-extrabold text-[#17211C] hover:bg-[#e5a632] disabled:cursor-not-allowed disabled:bg-[#D7DDD9] disabled:text-[#56635C]"
                    >
                      {placeOrderMut.isPending ? "Placing Group Order..." : "Place Group Order"}
                    </button>
                  </div>
                )}
              </div>
            )}

            {group.my_role === "guest" && isMutable && (
              <p className="flex items-center gap-1.5 rounded-xl bg-[#FAF8F3] px-3 py-2 text-[11px] text-[#56635C]">
                <Lock className="h-3.5 w-3.5 shrink-0 text-[#1F6B4A]" aria-hidden="true" />
                Only the group host can preview and place the final group order.
              </p>
            )}
          </section>
        </div>

        {/* Right column: Participant-Filtered Dish Finder */}
        <section className="rounded-2xl border border-[#D7DDD9] bg-white p-5 space-y-4 lg:col-span-7">
          <div>
            <h3 className="text-sm font-extrabold text-[#17211C]">
              Add Dishes for Yourself
            </h3>
            <p className="text-xs text-[#56635C]">
              Results are strictly filtered by your own participant diet & allergen rules.
              {group.restaurant ? ` Locked to ${group.restaurant.name}.` : ""}
            </p>
          </div>

          {!isMutable ? (
            <p className="rounded-xl bg-[#FAF8F3] p-4 text-xs text-[#56635C]">
              This group session is <strong>{group.status}</strong> and no longer accepts item edits.
            </p>
          ) : (
            <>
              <form
                onSubmit={(e) => {
                  e.preventDefault();
                  setSubmittedQuery(dishQuery);
                }}
                className="flex flex-wrap gap-2"
              >
                <div className="relative flex-1 min-w-[200px]">
                  <Search
                    className="pointer-events-none absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-[#56635C]"
                    aria-hidden="true"
                  />
                  <input
                    type="search"
                    value={dishQuery}
                    onChange={(e) => setDishQuery(e.target.value)}
                    placeholder="Search masala dosa, biryani, paneer..."
                    aria-label="Search dishes for group basket"
                    className="min-h-[42px] w-full rounded-xl border border-[#D7DDD9] bg-[#FAF8F3] pl-9 pr-3 text-sm focus:border-[#1F6B4A] focus:outline-none"
                  />
                </div>
                <button
                  type="submit"
                  className="inline-flex min-h-[42px] items-center rounded-xl bg-[#1F6B4A] px-4 text-xs font-semibold text-white hover:bg-[#18543A]"
                >
                  Search
                </button>
              </form>

              {catQuery.data?.warnings.length ? (
                <div className="rounded-xl bg-[#FAF8F3] px-3 py-2 text-[11px] text-[#56635C]">
                  {catQuery.data.warnings.join(" • ")}
                </div>
              ) : null}

              {catQuery.isLoading && (
                <div className="grid gap-3 sm:grid-cols-2">
                  {[1, 2, 3, 4].map((k) => (
                    <div key={k} className="h-28 animate-pulse rounded-xl bg-[#F1EFE8]" />
                  ))}
                </div>
              )}

              {catQuery.data && (
                <div className="grid gap-3 sm:grid-cols-2">
                  {catQuery.data.results.map((dish) => {
                    const myQty = itemsByDishForMe[dish.id] || 0;
                    return (
                      <article
                        key={dish.id}
                        className="flex gap-3 rounded-xl border border-[#D7DDD9] bg-[#FAF8F3]/60 p-3"
                      >
                        <img
                          src={dish.image_url}
                          alt={dish.image_alt}
                          loading="lazy"
                          className="h-20 w-20 shrink-0 rounded-lg object-cover bg-[#F1EFE8]"
                        />
                        <div className="min-w-0 flex-1 space-y-1">
                          <div className="flex items-start justify-between gap-2">
                            <div className="min-w-0">
                              <div className="flex items-center gap-1.5">
                                <DietBadge vegType={dish.veg_type} jainFriendly={dish.jain_friendly} />
                                <p className="truncate text-xs font-bold text-[#17211C]">
                                  {dish.name}
                                </p>
                              </div>
                              <p className="truncate text-[11px] text-[#56635C]">
                                {dish.restaurant_name}
                              </p>
                            </div>
                            <span className="text-xs font-extrabold text-[#17211C] tabular-nums">
                              {formatInr(dish.price)}
                            </span>
                          </div>

                          <div className="flex flex-wrap items-center gap-1 text-[10px] text-[#56635C]">
                            {dish.jain_friendly && (
                              <span className="rounded bg-[#EEF7F2] px-1.5 py-0.5 font-semibold text-[#1F6B4A]">
                                Jain
                              </span>
                            )}
                            {dish.allergens.length > 0 && (
                              <span>Allergens: {dish.allergens.join(", ")}</span>
                            )}
                          </div>

                          {!dish.allowed ? (
                            <p className="text-[11px] font-bold text-[#A8322A]">
                              Blocked: {dish.blocked_reasons.join(", ")}
                            </p>
                          ) : (
                            <button
                              type="button"
                              disabled={mutateItemMut.isPending}
                              onClick={() =>
                                mutateItemMut.mutate({
                                  dish_id: dish.id,
                                  quantity: 1,
                                  mode: "add",
                                })
                              }
                              className="mt-1 inline-flex min-h-[34px] items-center gap-1 rounded-lg bg-[#1F6B4A] px-3 text-[11px] font-semibold text-white hover:bg-[#18543A] disabled:opacity-50"
                            >
                              <Plus className="h-3.5 w-3.5" aria-hidden="true" />
                              {myQty > 0 ? `Add More (${myQty})` : "Add to Group"}
                            </button>
                          )}
                        </div>
                      </article>
                    );
                  })}
                </div>
              )}
            </>
          )}
        </section>
      </div>
    </div>
  );
}

export function GroupOrdersPage() {
  const { id } = useParams<{ id: string }>();
  const navigate = useNavigate();
  const qc = useQueryClient();
  const { showToast } = useAppState();
  const [title, setTitle] = useState("Team Meal Order");
  const [perPersonBudget, setPerPersonBudget] = useState("");
  const [expiresMins, setExpiresMins] = useState("120");
  const [createdInvites, setCreatedInvites] = useState<Record<string, string>>({});

  const listQuery = useQuery({
    queryKey: ["groups-list"],
    queryFn: () => apiRequest<GroupListItemOut[]>("/api/groups"),
  });

  const createMut = useMutation({
    mutationFn: () =>
      apiRequest<CreateGroupResponse>("/api/groups", {
        method: "POST",
        body: JSON.stringify({
          title: title.trim() || "Group Order",
          per_person_budget: perPersonBudget ? Number(perPersonBudget) : null,
          expires_in_minutes: Number(expiresMins) || 120,
        }),
      }),
    onSuccess: (res) => {
      setCreatedInvites((prev) => ({ ...prev, [res.group.id]: res.invite_path }));
      void qc.invalidateQueries({ queryKey: ["groups-list"] });
      showToast("ok", "Group session created! Share the invite link with guests.");
      navigate(`/groups/${res.group.id}`);
    },
    onError: (err) => {
      showToast("error", err instanceof ApiClientError ? err.message : "Could not create group.");
    },
  });

  const selectedId = id || listQuery.data?.[0]?.id || null;

  return (
    <div className="mx-auto max-w-6xl space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="flex items-center gap-2 text-2xl font-extrabold text-[#17211C]">
            <Users className="h-6 w-6 text-[#1F6B4A]" aria-hidden="true" />
            Group Ordering
          </h1>
          <p className="text-sm text-[#56635C]">
            Create an invite link for friends or teammates. Everyone enforces their own diet &
            allergen rules while sharing one restaurant basket.
          </p>
        </div>
      </div>

      {/* Create + Group List */}
      <div className="grid gap-5 lg:grid-cols-12">
        <form
          onSubmit={(e) => {
            e.preventDefault();
            createMut.mutate();
          }}
          className="rounded-2xl border border-[#D7DDD9] bg-white p-5 space-y-3 lg:col-span-5"
        >
          <h2 className="text-sm font-extrabold text-[#17211C]">Start a New Group Order</h2>
          <div>
            <label htmlFor="grp-title" className="block text-xs font-semibold text-[#56635C]">
              Group Title
            </label>
            <input
              id="grp-title"
              type="text"
              required
              minLength={2}
              maxLength={80}
              value={title}
              onChange={(e) => setTitle(e.target.value)}
              className="mt-1 min-h-[42px] w-full rounded-xl border border-[#D7DDD9] bg-[#FAF8F3] px-3 text-sm focus:border-[#1F6B4A] focus:outline-none"
            />
          </div>
          <div className="grid grid-cols-2 gap-3">
            <div>
              <label htmlFor="grp-budget" className="block text-xs font-semibold text-[#56635C]">
                Per-Person Split (₹, optional)
              </label>
              <input
                id="grp-budget"
                type="number"
                min={50}
                max={50000}
                placeholder="Informational only"
                value={perPersonBudget}
                onChange={(e) => setPerPersonBudget(e.target.value)}
                className="mt-1 min-h-[42px] w-full rounded-xl border border-[#D7DDD9] bg-[#FAF8F3] px-3 text-sm focus:border-[#1F6B4A] focus:outline-none"
              />
            </div>
            <div>
              <label htmlFor="grp-expiry" className="block text-xs font-semibold text-[#56635C]">
                Link Expiry
              </label>
              <select
                id="grp-expiry"
                value={expiresMins}
                onChange={(e) => setExpiresMins(e.target.value)}
                className="mt-1 min-h-[42px] w-full rounded-xl border border-[#D7DDD9] bg-[#FAF8F3] px-3 text-sm focus:border-[#1F6B4A] focus:outline-none"
              >
                <option value="60">1 hour</option>
                <option value="120">2 hours</option>
                <option value="240">4 hours</option>
              </select>
            </div>
          </div>
          <button
            type="submit"
            disabled={createMut.isPending}
            className="inline-flex min-h-[44px] w-full items-center justify-center gap-1.5 rounded-xl bg-[#1F6B4A] px-4 text-xs font-bold text-white hover:bg-[#18543A] disabled:opacity-50"
          >
            <Plus className="h-4 w-4" aria-hidden="true" />
            {createMut.isPending ? "Creating Invite..." : "Create Group & Invite Link"}
          </button>
        </form>

        <section className="rounded-2xl border border-[#D7DDD9] bg-white p-5 space-y-3 lg:col-span-7">
          <h2 className="text-sm font-extrabold text-[#17211C]">Your Group Sessions</h2>
          {listQuery.isLoading ? (
            <div className="h-32 animate-pulse rounded-xl bg-[#F1EFE8]" />
          ) : (listQuery.data || []).length === 0 ? (
            <p className="rounded-xl border border-dashed border-[#D7DDD9] bg-[#FAF8F3] p-5 text-xs text-[#56635C]">
              No group orders created yet. Start one on the left to generate an invite link.
            </p>
          ) : (
            <ul className="divide-y divide-[#F1EFE8]">
              {(listQuery.data || []).map((g) => (
                <li
                  key={g.id}
                  className="flex flex-wrap items-center justify-between gap-3 py-2.5 text-xs"
                >
                  <div>
                    <div className="flex items-center gap-2">
                      <span className="font-bold text-[#17211C]">{g.title}</span>
                      <GroupStatusBadge status={g.status} />
                    </div>
                    <p className="text-[11px] text-[#56635C]">
                      {g.restaurant_name || "No restaurant locked yet"} • {g.participant_count}{" "}
                      diner(s) •{" "}
                      <strong className="tabular-nums">{formatInr(g.total)}</strong>
                    </p>
                  </div>
                  <Link
                    to={`/groups/${g.id}`}
                    className={`inline-flex min-h-[38px] items-center rounded-xl px-3.5 font-semibold ${
                      selectedId === g.id
                        ? "bg-[#1F6B4A] text-white"
                        : "border border-[#D7DDD9] text-[#17211C] hover:border-[#1F6B4A]"
                    }`}
                  >
                    Open
                  </Link>
                </li>
              ))}
            </ul>
          )}
        </section>
      </div>

      {selectedId && (
        <GroupSessionWorkspace
          groupId={selectedId}
          initialInvitePath={createdInvites[selectedId] || null}
        />
      )}
    </div>
  );
}

export function GroupInvitePage() {
  const { invite = "" } = useParams<{ invite: string }>();
  const { profile, showToast } = useAppState();
  const [joinedGroupId, setJoinedGroupId] = useState<string | null>(() => {
    const saved = loadStoredTokens().byInvite[invite];
    return saved ? saved.groupId : null;
  });
  const [displayName, setDisplayName] = useState((profile?.email || "").split("@")[0] || "");
  const [diet, setDiet] = useState<DietType>(profile?.diet || "veg");
  const [allergens, setAllergens] = useState<AllergenType[]>(profile?.allergens || []);
  const [joinError, setJoinError] = useState<string | null>(null);

  useEffect(() => {
    if (profile && !displayName) {
      setDisplayName((profile.email || "").split("@")[0] || "");
      setDiet(profile.diet);
      setAllergens(profile.allergens);
    }
  }, [profile]);

  const joinMut = useMutation({
    mutationFn: () =>
      apiRequest<JoinGroupResponse>(`/api/groups/join/${encodeURIComponent(invite)}`, {
        method: "POST",
        body: JSON.stringify({
          display_name: displayName.trim(),
          diet,
          allergens,
        }),
        skipAuthRedirect: true,
      }),
    onSuccess: (res) => {
      setJoinError(null);
      saveGroupToken(res.group.id, res.participant_token, invite);
      setJoinedGroupId(res.group.id);
      showToast("ok", `Joined "${res.group.title}"!`);
    },
    onError: (err) => {
      const msg =
        err instanceof ApiClientError
          ? err.message
          : "This invite link is invalid, expired, or unavailable.";
      setJoinError(msg);
      showToast("error", msg);
    },
  });

  const toggleAllergen = (a: AllergenType) => {
    setAllergens((prev) => (prev.includes(a) ? prev.filter((x) => x !== a) : [...prev, a]));
  };

  return (
    <div className="mx-auto max-w-6xl space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <h1 className="flex items-center gap-2 text-2xl font-extrabold text-[#17211C]">
          <Users className="h-6 w-6 text-[#1F6B4A]" aria-hidden="true" />
          Group Order Invite
        </h1>
        {!profile && (
          <Link
            to={`/login?next=${encodeURIComponent(`/g/${invite}`)}`}
            className="text-xs font-semibold text-[#1F6B4A] hover:underline"
          >
            Host? Sign in →
          </Link>
        )}
      </div>

      {!joinedGroupId ? (
        <form
          onSubmit={(e) => {
            e.preventDefault();
            joinMut.mutate();
          }}
          className="mx-auto max-w-lg rounded-2xl border border-[#D7DDD9] bg-white p-6 space-y-4"
        >
          <div>
            <h2 className="text-lg font-extrabold text-[#17211C]">Join Group Basket</h2>
            <p className="mt-1 text-xs text-[#56635C]">
              Set your own name, diet, and allergens. Your selections apply only to your dishes and
              never alter the host&rsquo;s profile.
            </p>
          </div>

          {joinError && <ErrorBanner message={joinError} />}

          <div>
            <label htmlFor="guest-name" className="block text-xs font-bold text-[#17211C]">
              Display Name
            </label>
            <input
              id="guest-name"
              type="text"
              required
              minLength={1}
              maxLength={48}
              placeholder="e.g. Aarav"
              value={displayName}
              onChange={(e) => setDisplayName(e.target.value)}
              className="mt-1 min-h-[44px] w-full rounded-xl border border-[#D7DDD9] bg-[#FAF8F3] px-3 text-sm focus:border-[#1F6B4A] focus:outline-none"
            />
          </div>

          <div>
            <span className="block text-xs font-bold text-[#17211C]">Your Dietary Preference</span>
            <div className="mt-2 grid grid-cols-2 gap-2 sm:grid-cols-4">
              {ALL_DIETS.map((d) => (
                <button
                  key={d.value}
                  type="button"
                  aria-pressed={diet === d.value}
                  onClick={() => setDiet(d.value)}
                  className={`min-h-[42px] rounded-xl border px-3 text-xs font-bold transition ${
                    diet === d.value
                      ? "border-[#1F6B4A] bg-[#1F6B4A] text-white"
                      : "border-[#D7DDD9] bg-[#FAF8F3] text-[#17211C] hover:border-[#1F6B4A]"
                  }`}
                >
                  {d.label}
                </button>
              ))}
            </div>
          </div>

          <div>
            <span className="block text-xs font-bold text-[#17211C]">Your Allergens (Optional)</span>
            <div className="mt-2 flex flex-wrap gap-2">
              {ALL_ALLERGENS.map((alg) => {
                const active = allergens.includes(alg);
                return (
                  <button
                    key={alg}
                    type="button"
                    aria-pressed={active}
                    onClick={() => toggleAllergen(alg)}
                    className={`min-h-[38px] rounded-full border px-3 text-xs font-semibold capitalize transition ${
                      active
                        ? "border-[#A8322A] bg-[#FDF1F0] text-[#A8322A]"
                        : "border-[#D7DDD9] bg-white text-[#56635C] hover:border-[#1F6B4A]"
                    }`}
                  >
                    {alg.replace("_", " ")}
                  </button>
                );
              })}
            </div>
          </div>

          <button
            type="submit"
            disabled={joinMut.isPending}
            className="inline-flex min-h-[46px] w-full items-center justify-center rounded-xl bg-[#1F6B4A] px-5 text-sm font-bold text-white hover:bg-[#18543A] disabled:opacity-50"
          >
            {joinMut.isPending ? "Joining Group..." : "Join Group Basket"}
          </button>
        </form>
      ) : (
        <GroupSessionWorkspace groupId={joinedGroupId} />
      )}
    </div>
  );
}
