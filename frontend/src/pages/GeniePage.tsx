import React, { useEffect, useRef, useState } from "react";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import {
  AlertTriangle,
  Bot,
  Lock,
  Mic,
  MicOff,
  RotateCcw,
  Send,
  ShieldAlert,
  Sparkles,
  Square,
  Trash2,
  Volume2,
  VolumeX,
} from "lucide-react";
import { Link, useNavigate } from "react-router-dom";
import {
  DietBadge,
  DishCard,
  ErrorBanner,
  TraceTimeline,
} from "../components/ui/Primitives";
import { useAppState } from "../context/AppStateContext";
import { apiRequest, ApiClientError, streamChatSse } from "../lib/api";
import { formatAllergenLabel, formatInr, formatIstTime } from "../lib/format";
import type {
  CartOut,
  ChatMessageOut,
  ConversationStateOut,
  DishOut,
  OrderOut,
  OrderPreviewResponse,
} from "../lib/types";

interface SpeechRecognitionAlternativeLike {
  transcript: string;
}
interface SpeechRecognitionResultLike {
  isFinal: boolean;
  0: SpeechRecognitionAlternativeLike;
}
interface SpeechRecognitionEventLike {
  resultIndex: number;
  results: ArrayLike<SpeechRecognitionResultLike>;
}
interface SpeechRecognitionLike {
  lang: string;
  interimResults: boolean;
  continuous: boolean;
  onresult: ((e: SpeechRecognitionEventLike) => void) | null;
  onerror: ((e: { error?: string }) => void) | null;
  onend: (() => void) | null;
  start: () => void;
  stop: () => void;
}

type SpeechCtor = new () => SpeechRecognitionLike;

function getSpeechRecognitionCtor(): SpeechCtor | null {
  if (typeof window === "undefined") return null;
  const w = window as unknown as {
    SpeechRecognition?: SpeechCtor;
    webkitSpeechRecognition?: SpeechCtor;
  };
  return w.SpeechRecognition || w.webkitSpeechRecognition || null;
}

const EXAMPLE_PROMPTS = [
  "Masala Dosa under 300",
  "Do masala dosa bina moongfali 300 ke andar",
  "Order my usual",
  "Track my order",
];

function LiveGenieOrderCard({ initialOrder }: { initialOrder: OrderOut }) {
  const [order, setOrder] = useState<OrderOut>(initialOrder);
  const [streamState, setStreamState] = useState<"live" | "reconnecting" | "closed">(
    initialOrder.status === "DELIVERED" || initialOrder.status === "CANCELLED"
      ? "closed"
      : "live"
  );

  useEffect(() => {
    setOrder(initialOrder);
  }, [initialOrder]);

  useEffect(() => {
    if (order.status === "DELIVERED" || order.status === "CANCELLED") {
      setStreamState("closed");
      return;
    }
    let closed = false;
    const es = new EventSource(`/api/orders/${order.order_id}/events`, {
      withCredentials: true,
    });
    es.onopen = () => setStreamState("live");
    es.addEventListener("state", (ev) => {
      setStreamState("live");
      try {
        const parsed = JSON.parse((ev as MessageEvent).data) as { order?: OrderOut };
        if (parsed.order) {
          setOrder(parsed.order);
          if (
            parsed.order.status === "DELIVERED" ||
            parsed.order.status === "CANCELLED"
          ) {
            closed = true;
            setStreamState("closed");
            es.close();
          }
        }
      } catch {
        // ignore malformed frame
      }
    });
    es.onerror = () => {
      if (!closed) setStreamState("reconnecting");
    };
    return () => {
      closed = true;
      es.close();
    };
  }, [order.order_id, order.status]);

  return (
    <div className="mt-3 rounded-xl border border-[#1F6B4A]/30 bg-white p-3 text-sm">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div>
          <p className="font-bold text-[#17211C]">
            {order.order_number} • {order.restaurant_name}
          </p>
          <p className="text-xs text-[#56635C]">
            Status: <strong>{order.status.replace(/_/g, " ")}</strong> • Total{" "}
            {formatInr(order.total)} •{" "}
            <span className="text-[11px]">
              {streamState === "closed"
                ? "Simulated"
                : streamState === "reconnecting"
                ? "Reconnecting…"
                : "Live SSE (simulated)"}
            </span>
          </p>
        </div>
        <Link
          to={`/orders/${order.order_id}`}
          className="inline-flex min-h-[38px] items-center rounded-lg bg-[#1F6B4A] px-3 text-xs font-semibold text-white hover:bg-[#18543A]"
        >
          Track Order
        </Link>
      </div>
    </div>
  );
}

function nextUuid(): string {
  if (typeof crypto !== "undefined" && typeof crypto.randomUUID === "function") {
    return crypto.randomUUID();
  }
  return `msg-${Date.now()}-${Math.random().toString(16).slice(2, 10)}`;
}

export function GeniePage() {
  const qc = useQueryClient();
  const navigate = useNavigate();
  const { profile, cart, isOnline, addToCart, addMutating, showToast, announce } =
    useAppState();

  const [input, setInput] = useState("");
  const [inputMode, setInputMode] = useState<"text" | "voice">("text");
  const [streaming, setStreaming] = useState(false);
  const [liveTraces, setLiveTraces] = useState<
    Array<{ event: string; data: Record<string, unknown> }>
  >([]);
  const [liveCards, setLiveCards] = useState<Array<Record<string, unknown>>>([]);
  const [liveText, setLiveText] = useState("");
  const [pendingUserText, setPendingUserText] = useState<string | null>(null);
  const [failedAttempt, setFailedAttempt] = useState<{
    messageId: string;
    text: string;
    inputMode: "text" | "voice";
    code: string;
    message: string;
  } | null>(null);

  // Voice Genie (S19)
  const speechCtor = getSpeechRecognitionCtor();
  const ttsSupported =
    typeof window !== "undefined" && "speechSynthesis" in window;
  const [listening, setListening] = useState(false);
  const [voiceNotice, setVoiceNotice] = useState<string | null>(null);
  const [voiceLang, setVoiceLang] = useState<"en-IN" | "hi-IN">("en-IN");
  const [autoSpeak, setAutoSpeak] = useState(false);
  const [speaking, setSpeaking] = useState(false);
  const recognitionRef = useRef<SpeechRecognitionLike | null>(null);

  const abortRef = useRef<AbortController | null>(null);
  const feedEndRef = useRef<HTMLDivElement | null>(null);

  const chatQuery = useQuery({
    queryKey: ["chat"],
    queryFn: () => apiRequest<ConversationStateOut>("/api/chat"),
    staleTime: 10_000,
  });

  const conversation = chatQuery.data;
  const messages: ChatMessageOut[] = conversation?.messages || [];

  useEffect(() => {
    feedEndRef.current?.scrollIntoView({ behavior: "smooth", block: "end" });
  }, [messages.length, liveText, liveCards.length, pendingUserText]);

  useEffect(() => {
    return () => {
      recognitionRef.current?.stop();
      if (ttsSupported) window.speechSynthesis.cancel();
      abortRef.current?.abort();
    };
  }, [ttsSupported]);

  function stopSpeaking() {
    if (ttsSupported) {
      window.speechSynthesis.cancel();
      setSpeaking(false);
    }
  }

  function speakText(text: string) {
    if (!ttsSupported || !text.trim()) return;
    stopSpeaking();
    const utter = new SpeechSynthesisUtterance(text.slice(0, 600));
    utter.lang = "en-IN";
    utter.onstart = () => setSpeaking(true);
    utter.onend = () => setSpeaking(false);
    utter.onerror = () => setSpeaking(false);
    window.speechSynthesis.speak(utter);
  }

  function toggleVoiceMic() {
    // Barge-in (V2): starting voice input immediately stops TTS output
    stopSpeaking();
    setVoiceNotice(null);

    if (!speechCtor) {
      setVoiceNotice(
        "Voice recognition is not supported in this browser; please type your message below."
      );
      return;
    }

    if (listening) {
      recognitionRef.current?.stop();
      setListening(false);
      return;
    }

    try {
      const rec = new speechCtor();
      rec.lang = voiceLang;
      rec.interimResults = true;
      rec.continuous = false;
      rec.onresult = (ev) => {
        let transcript = "";
        for (let i = 0; i < ev.results.length; i += 1) {
          transcript += ev.results[i][0]?.transcript || "";
        }
        setInput(transcript.trimStart());
        setInputMode("voice");
      };
      rec.onerror = (ev) => {
        setListening(false);
        setVoiceNotice(
          ev.error === "not-allowed"
            ? "Microphone permission was denied. Type your message instead."
            : `Voice unavailable (${ev.error || "mic error"}). Type your message instead.`
        );
      };
      rec.onend = () => {
        setListening(false);
      };
      recognitionRef.current = rec;
      rec.start();
      setListening(true);
    } catch {
      setListening(false);
      setVoiceNotice("Voice unavailable on this device. Please use text input.");
    }
  }

  async function sendTurn(opts: {
    text: string;
    messageId?: string;
    mode?: "text" | "voice";
  }) {
    const cleanText = opts.text.trim();
    if (!cleanText || streaming) return;
    if (!isOnline) {
      showToast("error", "You are offline. Reconnect to message Genie.");
      return;
    }

    stopSpeaking();
    const messageId = opts.messageId || nextUuid();
    const mode = opts.mode || inputMode;
    if (!opts.messageId) {
      setInput("");
    }
    setInputMode("text");
    setFailedAttempt(null);
    setPendingUserText(cleanText);
    setLiveTraces([]);
    setLiveCards([]);
    setLiveText("");
    setStreaming(true);

    const ctrl = new AbortController();
    abortRef.current = ctrl;

    let finalReplyText = "";
    let streamErrored: { code: string; message: string } | null = null;

    try {
      await streamChatSse(
        {
          message_id: messageId,
          conversation_id: conversation?.conversation_id || undefined,
          text: cleanText,
          input_mode: mode,
        },
        (ev) => {
          if (ev.event === "tool_start" || ev.event === "tool_result") {
            setLiveTraces((prev) => [...prev, ev]);
          } else if (ev.event === "cards") {
            const incoming = (ev.data.cards as Array<Record<string, unknown>>) || [];
            setLiveCards((prev) => [...prev, ...incoming]);
          } else if (ev.event === "preview") {
            setLiveCards((prev) => [...prev, { type: "preview", preview: ev.data }]);
          } else if (ev.event === "clarify" && typeof ev.data.question === "string") {
            finalReplyText = ev.data.question;
            setLiveText(ev.data.question);
          } else if (ev.event === "text_delta" && typeof ev.data.delta === "string") {
            finalReplyText += ev.data.delta;
            setLiveText((prev) => prev + String(ev.data.delta));
          } else if (ev.event === "error") {
            streamErrored = {
              code: String(ev.data.code || "LLM_ERROR"),
              message: String(ev.data.message || "Genie encountered an error."),
            };
            setFailedAttempt({
              messageId,
              text: cleanText,
              inputMode: mode,
              code: streamErrored.code,
              message: streamErrored.message,
            });
          }
        },
        ctrl.signal
      );

      await Promise.all([
        qc.invalidateQueries({ queryKey: ["chat"] }),
        qc.invalidateQueries({ queryKey: ["cart"] }),
        qc.invalidateQueries({ queryKey: ["orders"] }),
      ]);
      if (autoSpeak && finalReplyText && !streamErrored) {
        speakText(finalReplyText);
      }
      announce("Genie response received");
    } catch (err) {
      if ((err as Error).name === "AbortError") {
        await Promise.all([
          qc.invalidateQueries({ queryKey: ["chat"] }),
          qc.invalidateQueries({ queryKey: ["cart"] }),
          qc.invalidateQueries({ queryKey: ["orders"] }),
        ]);
        showToast(
          "ok",
          "Stopped Genie response stream — any completed server tool actions (such as cart updates) remain synced."
        );
      } else if (err instanceof ApiClientError) {
        setFailedAttempt({
          messageId,
          text: cleanText,
          inputMode: mode,
          code: err.code,
          message: err.message,
        });
      } else {
        setFailedAttempt({
          messageId,
          text: cleanText,
          inputMode: mode,
          code: "NETWORK_ERROR",
          message: "Connection interrupted. Retry with the same message ID.",
        });
      }
    } finally {
      setStreaming(false);
      setPendingUserText(null);
      setLiveText("");
      setLiveCards([]);
      setLiveTraces([]);
      abortRef.current = null;
    }
  }

  async function handleResetConversation() {
    try {
      await apiRequest("/api/chat", { method: "DELETE" });
      setFailedAttempt(null);
      await qc.invalidateQueries({ queryKey: ["chat"] });
      showToast("ok", "Started a fresh conversation");
    } catch (err) {
      showToast(
        "error",
        err instanceof ApiClientError ? err.message : "Could not reset conversation"
      );
    }
  }

  async function handleConfirmPreviewInline(confirmationId: string, ack: string[]) {
    try {
      const order = await apiRequest<OrderOut>("/api/orders", {
        method: "POST",
        body: JSON.stringify({
          confirmation_id: confirmationId,
          acknowledge: ack,
          idempotency_key: `genie-${confirmationId}`,
        }),
      });
      await Promise.all([
        qc.invalidateQueries({ queryKey: ["cart"] }),
        qc.invalidateQueries({ queryKey: ["orders"] }),
        qc.invalidateQueries({ queryKey: ["chat"] }),
      ]);
      showToast("ok", `Order ${order.order_number} placed!`);
      navigate(`/orders/${order.order_id}`);
    } catch (err) {
      if (err instanceof ApiClientError) {
        showToast("error", err.message);
        if (err.code === "CONFIRMATION_ACK_REQUIRED") {
          navigate("/checkout");
        }
      }
    }
  }

  function renderCardBlock(card: Record<string, unknown>, idx: number) {
    const type = String(card.type || "");
    if (type === "dishes" && Array.isArray(card.dishes)) {
      const dishes = card.dishes as DishOut[];
      return (
        <div key={idx} className="mt-3 grid gap-3 sm:grid-cols-2">
          {dishes.slice(0, 6).map((dish) => {
            const cartQty =
              cart?.items.find((i) => i.dish_id === dish.id)?.quantity ?? 0;
            return (
              <DishCard
                key={dish.id}
                dish={dish}
                cartQty={cartQty}
                disabled={addMutating}
                onAdd={() =>
                  void addToCart({ dishId: dish.id, dishName: dish.name, quantity: 1 })
                }
                onSetQty={(q) =>
                  void addToCart({
                    dishId: dish.id,
                    dishName: dish.name,
                    quantity: q,
                    mode: "set",
                  })
                }
              />
            );
          })}
        </div>
      );
    }

    if (type === "cart" && card.cart) {
      const c = card.cart as CartOut;
      return (
        <div
          key={idx}
          className="mt-3 rounded-xl border border-[#1F6B4A]/30 bg-[#EEF7F2] p-3 text-sm"
        >
          <div className="flex flex-wrap items-center justify-between gap-2">
            <div>
              <p className="font-bold text-[#17211C]">
                Cart • {c.restaurant?.name || "Empty"} ({c.item_count} item
                {c.item_count === 1 ? "" : "s"})
              </p>
              <p className="text-xs text-[#56635C] tabular-nums">
                Total {formatInr(c.total)} (Budget {formatInr(c.budget)})
              </p>
            </div>
            <Link
              to="/checkout"
              className="inline-flex min-h-[38px] items-center rounded-lg bg-[#1F6B4A] px-3 text-xs font-semibold text-white hover:bg-[#18543A]"
            >
              Review Order →
            </Link>
          </div>
        </div>
      );
    }

    if (type === "preview" && card.preview) {
      const p = card.preview as OrderPreviewResponse;
      return (
        <div
          key={idx}
          className="mt-3 rounded-xl border border-[#F2B441] bg-[#FFFDF7] p-4 text-sm shadow-xs"
        >
          <div className="flex flex-wrap items-center justify-between gap-2">
            <h4 className="font-bold text-[#17211C]">
              Order Preview • {p.restaurant?.name}
            </h4>
            <span className="font-extrabold text-[#1F6B4A] tabular-nums">
              {formatInr(p.total)}
            </span>
          </div>
          <p className="mt-1 text-xs text-[#56635C]">
            ETA ~{p.eta_minutes} min ({p.eta_basis}) • {p.address_summary?.address_text}
          </p>
          <p className="mt-2 rounded-lg bg-[#FFF1CC] px-2.5 py-1.5 text-xs text-[#6B4A00]">
            {p.cross_contact_warning}
          </p>
          <div className="mt-3 flex flex-wrap gap-2">
            {p.requires_ack.length === 0 ? (
              <button
                type="button"
                onClick={() => void handleConfirmPreviewInline(p.confirmation_id, [])}
                className="min-h-[40px] rounded-lg bg-[#1F6B4A] px-4 text-xs font-semibold text-white hover:bg-[#18543A]"
              >
                Confirm & Place Order
              </button>
            ) : null}
            <Link
              to="/checkout"
              className="inline-flex min-h-[40px] items-center rounded-lg border border-[#1F6B4A] px-3 text-xs font-semibold text-[#1F6B4A] hover:bg-[#EEF7F2]"
            >
              Open Full Checkout
            </Link>
          </div>
        </div>
      );
    }

    if (type === "order" && card.order) {
      const o = card.order as OrderOut;
      return <LiveGenieOrderCard key={idx} initialOrder={o} />;
    }
    return null;
  }

  return (
    <div className="mx-auto flex max-w-4xl flex-col gap-4">
      {/* Header + Voice controls */}
      <div className="flex flex-wrap items-center justify-between gap-3 rounded-2xl border border-[#D7DDD9] bg-white px-4 py-3">
        <div>
          <h1 className="flex items-center gap-2 text-lg font-extrabold text-[#17211C]">
            <Sparkles className="h-5 w-5 text-[#1F6B4A]" aria-hidden="true" />
            Twiggy Genie
          </h1>
          <p className="text-xs text-[#56635C]">
            Strict dietary & allergen guardrails enforced server-side on every action.
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          <label className="sr-only" htmlFor="voice-lang">
            Voice recognition language
          </label>
          <select
            id="voice-lang"
            aria-label="Voice recognition language"
            value={voiceLang}
            onChange={(e) => setVoiceLang(e.target.value as "en-IN" | "hi-IN")}
            className="h-10 rounded-lg border border-[#D7DDD9] bg-[#FAF8F3] px-2.5 text-xs font-semibold text-[#17211C]"
          >
            <option value="en-IN">Voice: English / Hinglish (IN)</option>
            <option value="hi-IN">Voice: Hindi (IN)</option>
          </select>
          {ttsSupported && (
            <button
              type="button"
              onClick={() => {
                if (speaking) stopSpeaking();
                setAutoSpeak((s) => !s);
              }}
              aria-pressed={autoSpeak}
              className={`inline-flex min-h-[40px] items-center gap-1.5 rounded-lg border px-3 text-xs font-semibold ${
                autoSpeak
                  ? "border-[#1F6B4A] bg-[#EEF7F2] text-[#1F6B4A]"
                  : "border-[#D7DDD9] text-[#56635C] hover:bg-[#F1EFE8]"
              }`}
            >
              {autoSpeak ? <Volume2 className="h-4 w-4" /> : <VolumeX className="h-4 w-4" />}
              {autoSpeak ? "Voice Reply On" : "Voice Reply Off"}
            </button>
          )}
          <button
            type="button"
            onClick={handleResetConversation}
            disabled={streaming}
            className="inline-flex min-h-[40px] items-center gap-1.5 rounded-lg border border-[#D7DDD9] px-3 text-xs font-semibold text-[#56635C] hover:bg-[#F1EFE8] disabled:opacity-50"
          >
            <Trash2 className="h-3.5 w-3.5" aria-hidden="true" />
            New Chat
          </button>
        </div>
      </div>

      {/* Guardrails Pill Bar */}
      {profile && (
        <div className="flex flex-wrap items-center gap-2 rounded-xl border border-[#D7DDD9] bg-white px-4 py-2.5 text-xs">
          <span className="inline-flex items-center gap-1 font-bold text-[#1F6B4A]">
            <Lock className="h-3.5 w-3.5" aria-hidden="true" />
            Profile Guardrails:
          </span>
          <span className="rounded-full bg-[#EEF7F2] px-2.5 py-0.5 font-semibold text-[#1F6B4A]">
            Diet: {profile.diet}
          </span>
          <span className="rounded-full bg-[#F1EFE8] px-2.5 py-0.5 font-medium text-[#17211C] tabular-nums">
            City: {profile.city} • Budget {formatInr(profile.budget)}
          </span>
          {profile.allergens.length > 0 && (
            <span className="rounded-full bg-[#FDF1F0] px-2.5 py-0.5 font-semibold text-[#A8322A]">
              No: {profile.allergens.map(formatAllergenLabel).join(", ")}
            </span>
          )}
          {cart?.order_exclude_allergens?.map((alg) => (
            <span
              key={alg}
              className="rounded-full bg-[#FFF1CC] px-2.5 py-0.5 font-semibold text-[#6B4A00]"
            >
              Order Exclude: {formatAllergenLabel(alg)}
            </span>
          ))}
        </div>
      )}

      {voiceNotice && (
        <div className="flex items-center justify-between gap-2 rounded-xl border border-[#F2B441] bg-[#FFF1CC] px-4 py-2.5 text-xs font-medium text-[#6B4A00]">
          <span>{voiceNotice}</span>
          <button
            type="button"
            onClick={() => setVoiceNotice(null)}
            className="font-bold underline"
          >
            Dismiss
          </button>
        </div>
      )}

      {/* Conversation feed */}
      <div className="min-h-[380px] space-y-4 rounded-2xl border border-[#D7DDD9] bg-white p-4 sm:p-5">
        {chatQuery.isError && (
          <ErrorBanner
            message="Could not load conversation history."
            onRetry={() => void chatQuery.refetch()}
          />
        )}

        {!chatQuery.isLoading && messages.length === 0 && !pendingUserText && (
          <div className="py-8 text-center">
            <div className="mx-auto flex h-12 w-12 items-center justify-center rounded-2xl bg-[#EEF7F2] text-[#1F6B4A]">
              <Bot className="h-6 w-6" aria-hidden="true" />
            </div>
            <h2 className="mt-3 text-base font-bold text-[#17211C]">
              Ask Genie in natural language or voice
            </h2>
            <p className="mx-auto mt-1 max-w-md text-xs text-[#56635C]">
              Genie searches real menus, checks your allergens & budget, updates your cart,
              and prepares an explicit order preview before anything is placed.
            </p>
            <div className="mt-4 flex flex-wrap justify-center gap-2">
              {EXAMPLE_PROMPTS.map((prompt) => (
                <button
                  key={prompt}
                  type="button"
                  onClick={() => void sendTurn({ text: prompt, mode: "text" })}
                  className="min-h-[40px] rounded-full border border-[#D7DDD9] bg-[#FAF8F3] px-3.5 text-xs font-semibold text-[#17211C] hover:border-[#1F6B4A] hover:text-[#1F6B4A]"
                >
                  “{prompt}”
                </button>
              ))}
            </div>
          </div>
        )}

        {messages.map((m) => (
          <div
            key={m.id}
            className={`flex flex-col ${
              m.role === "user" ? "items-end" : "items-start"
            }`}
          >
            <div
              className={`max-w-[92%] rounded-2xl px-4 py-3 text-sm sm:max-w-[85%] ${
                m.role === "user"
                  ? "bg-[#1F6B4A] text-white"
                  : "border border-[#D7DDD9] bg-[#FAF8F3] text-[#17211C]"
              }`}
            >
              <p className="whitespace-pre-wrap leading-relaxed">{m.content}</p>
              {m.role === "assistant" && Array.isArray(m.cards) && m.cards.length > 0 && (
                <div>{m.cards.map((c, idx) => renderCardBlock(c, idx))}</div>
              )}
              {m.role === "assistant" && m.trace_events?.length > 0 && (
                <TraceTimeline traces={m.trace_events} />
              )}
            </div>
            <span className="mt-1 px-1 text-[11px] text-[#56635C]">
              {m.role === "user" ? "You" : "Genie"} • {formatIstTime(m.created_at)}
            </span>
          </div>
        ))}

        {pendingUserText && (
          <div className="flex flex-col items-end">
            <div className="max-w-[85%] rounded-2xl bg-[#1F6B4A] px-4 py-3 text-sm text-white">
              {pendingUserText}
            </div>
          </div>
        )}

        {streaming && (
          <div className="flex flex-col items-start">
            <div className="w-full max-w-[92%] rounded-2xl border border-[#D7DDD9] bg-[#FAF8F3] px-4 py-3 text-sm text-[#17211C]">
              {liveText ? (
                <p className="whitespace-pre-wrap leading-relaxed">{liveText}</p>
              ) : (
                <p className="text-xs font-medium text-[#56635C]">
                  Genie is checking real menus & guardrails…
                </p>
              )}
              {liveCards.length > 0 && (
                <div>{liveCards.map((c, i) => renderCardBlock(c, i))}</div>
              )}
              {liveTraces.length > 0 && <TraceTimeline traces={liveTraces} />}
            </div>
          </div>
        )}

        {failedAttempt && (
          <div
            role="alert"
            className="rounded-xl border border-[#A8322A]/30 bg-[#FDF1F0] p-4 text-sm text-[#A8322A]"
          >
            <div className="flex items-start gap-2">
              <ShieldAlert className="mt-0.5 h-4 w-4 shrink-0" />
              <div className="flex-1">
                <p className="font-bold">
                  {failedAttempt.code === "LLM_UNAVAILABLE"
                    ? "Conversational AI is temporarily unavailable"
                    : "Message could not complete"}
                </p>
                <p className="mt-0.5 text-xs">{failedAttempt.message}</p>
                <div className="mt-3 flex flex-wrap gap-2">
                  <button
                    type="button"
                    onClick={() =>
                      void sendTurn({
                        text: failedAttempt.text,
                        messageId: failedAttempt.messageId,
                        mode: failedAttempt.inputMode,
                      })
                    }
                    className="inline-flex min-h-[38px] items-center gap-1.5 rounded-lg bg-[#A8322A] px-3 text-xs font-semibold text-white hover:bg-[#8E2821]"
                  >
                    <RotateCcw className="h-3.5 w-3.5" />
                    Retry Same Turn
                  </button>
                  <Link
                    to="/search"
                    className="inline-flex min-h-[38px] items-center rounded-lg border border-[#1F6B4A] bg-white px-3 text-xs font-semibold text-[#1F6B4A] hover:bg-[#EEF7F2]"
                  >
                    Browse Deterministic Search →
                  </Link>
                </div>
              </div>
            </div>
          </div>
        )}

        <div ref={feedEndRef} />
      </div>

      {/* Composer */}
      <form
        onSubmit={(e) => {
          e.preventDefault();
          void sendTurn({ text: input, mode: inputMode });
        }}
        className="sticky bottom-16 z-20 rounded-2xl border border-[#D7DDD9] bg-white p-3 shadow-sm md:bottom-4"
      >
        {listening && (
          <div className="mb-2 flex items-center justify-between rounded-lg bg-[#FFF1CC] px-3 py-1.5 text-xs font-semibold text-[#6B4A00]">
            <span>Listening… edit transcript below before sending (V1).</span>
            <button type="button" onClick={toggleVoiceMic} className="underline">
              Stop Mic
            </button>
          </div>
        )}
        {!listening && inputMode === "voice" && input.trim() && (
          <div className="mb-2 flex items-center justify-between rounded-lg bg-[#EEF7F2] px-3 py-1.5 text-xs font-semibold text-[#1F6B4A]">
            <span>Voice transcript ready — check dishes, quantities &amp; &quot;no/bina&quot; words before sending (V1).</span>
            <button
              type="button"
              onClick={() => {
                setInput("");
                setInputMode("text");
              }}
              className="underline"
            >
              Clear
            </button>
          </div>
        )}
        <div className="flex items-end gap-2">
          <button
            type="button"
            onClick={toggleVoiceMic}
            aria-label={listening ? "Stop voice input" : "Start voice input"}
            className={`flex h-11 w-11 shrink-0 items-center justify-center rounded-xl border transition ${
              listening
                ? "border-[#A8322A] bg-[#FDF1F0] text-[#A8322A]"
                : "border-[#D7DDD9] bg-[#FAF8F3] text-[#1F6B4A] hover:bg-[#EEF7F2]"
            }`}
          >
            {listening ? <MicOff className="h-5 w-5" /> : <Mic className="h-5 w-5" />}
          </button>

          <label className="sr-only" htmlFor="genie-composer">
            Message Twiggy Genie
          </label>
          <textarea
            id="genie-composer"
            rows={1}
            value={input}
            maxLength={4000}
            onChange={(e) => {
              if (speaking) stopSpeaking();
              setInput(e.target.value);
            }}
            onKeyDown={(e) => {
              if (e.key === "Enter" && !e.shiftKey) {
                e.preventDefault();
                void sendTurn({ text: input, mode: inputMode });
              }
            }}
            placeholder="Ask for veg masala dosa under ₹250, swap dish, preview, or track…"
            className="min-h-[44px] max-h-32 flex-1 resize-y rounded-xl border border-[#D7DDD9] bg-[#FAF8F3] px-3.5 py-2.5 text-sm text-[#17211C] focus:border-[#1F6B4A] focus:outline-none"
          />

          {streaming ? (
            <button
              type="button"
              onClick={() => abortRef.current?.abort()}
              className="inline-flex h-11 shrink-0 items-center gap-1.5 rounded-xl bg-[#A8322A] px-4 text-sm font-semibold text-white hover:bg-[#8E2821]"
            >
              <Square className="h-4 w-4" />
              Stop
            </button>
          ) : (
            <button
              type="submit"
              disabled={!input.trim() || !isOnline}
              className="inline-flex h-11 shrink-0 items-center gap-1.5 rounded-xl bg-[#1F6B4A] px-4 text-sm font-semibold text-white hover:bg-[#18543A] disabled:opacity-50"
            >
              <Send className="h-4 w-4" />
              Send
            </button>
          )}
        </div>
        <div className="mt-1.5 flex items-center justify-between text-[11px] text-[#56635C]">
          <span>
            <AlertTriangle className="mr-1 inline h-3 w-3 text-[#9E6B00]" />
            Genie never places orders without your explicit preview confirmation.
          </span>
          {speaking && (
            <button type="button" onClick={stopSpeaking} className="font-semibold text-[#1F6B4A]">
              Stop Speaking
            </button>
          )}
        </div>
      </form>
    </div>
  );
}
