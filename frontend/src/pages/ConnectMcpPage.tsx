import React, { useState } from "react";
import * as Dialog from "@radix-ui/react-dialog";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import {
  Activity,
  Check,
  Copy,
  KeyRound,
  Plug,
  Trash2,
  X,
} from "lucide-react";
import { ErrorBanner } from "../components/ui/Primitives";
import { useAppState } from "../context/AppStateContext";
import { apiRequest, ApiClientError } from "../lib/api";
import { formatIstTime } from "../lib/format";
import type { TokenCreatedResponse, TokenListItem } from "../lib/types";

export function ConnectMcpPage() {
  const qc = useQueryClient();
  const { showToast } = useAppState();
  const [label, setLabel] = useState("Claude Desktop");
  const [days, setDays] = useState(30);
  const [minted, setMinted] = useState<TokenCreatedResponse | null>(null);
  const [copiedKey, setCopiedKey] = useState<string | null>(null);
  const [healthResult, setHealthResult] = useState<string | null>(null);

  const origin = typeof window !== "undefined" ? window.location.origin : "http://localhost:8000";
  const mcpUrl = `${origin}/mcp`;

  const tokensQuery = useQuery({
    queryKey: ["tokens"],
    queryFn: () => apiRequest<TokenListItem[]>("/api/tokens"),
  });

  const createMut = useMutation({
    mutationFn: () =>
      apiRequest<TokenCreatedResponse>("/api/tokens", {
        method: "POST",
        body: JSON.stringify({
          label: label.trim() || "MCP Client",
          expires_in_days: days,
        }),
      }),
    onSuccess: async (created) => {
      setMinted(created);
      await qc.invalidateQueries({ queryKey: ["tokens"] });
    },
    onError: (err) => {
      showToast("error", err instanceof ApiClientError ? err.message : "Token mint failed");
    },
  });

  const revokeMut = useMutation({
    mutationFn: (id: string) =>
      apiRequest<{ ok: boolean }>(`/api/tokens/${id}`, { method: "DELETE" }),
    onSuccess: async () => {
      await qc.invalidateQueries({ queryKey: ["tokens"] });
      showToast("ok", "Token revoked immediately");
    },
  });

  async function copyText(key: string, value: string) {
    try {
      await navigator.clipboard.writeText(value);
      setCopiedKey(key);
      setTimeout(() => setCopiedKey(null), 2000);
    } catch {
      showToast("error", "Clipboard write blocked; copy manually.");
    }
  }

  async function testConnectivity() {
    setHealthResult("Testing /health/ready…");
    try {
      const res = await apiRequest<{ status: string; db?: boolean }>("/health/ready");
      setHealthResult(`Backend ready (${res.status}). Streamable HTTP MCP active at ${mcpUrl}.`);
    } catch (err) {
      setHealthResult(
        err instanceof ApiClientError
          ? `Probe returned ${err.status}: ${err.message}`
          : "Health probe failed."
      );
    }
  }

  const claudeConfig = JSON.stringify(
    {
      mcpServers: {
        twiggy: {
          command: "npx",
          args: [
            "mcp-remote",
            mcpUrl,
            "--header",
            `Authorization: Bearer ${minted?.token_once || "<PASTE_YOUR_TWIGGY_TOKEN>"}`,
          ],
        },
      },
    },
    null,
    2
  );

  return (
    <div className="mx-auto max-w-4xl space-y-6">
      <div>
        <h1 className="flex items-center gap-2 text-2xl font-extrabold text-[#17211C]">
          <Plug className="h-6 w-6 text-[#1F6B4A]" aria-hidden="true" />
          Connect AI Assistant (MCP)
        </h1>
        <p className="mt-1 text-sm text-[#56635C]">
          Streamable HTTP MCP server exposing 8 typed tools bound strictly to your bearer
          token&apos;s user account and guardrails.
        </p>
      </div>

      {/* Endpoint & Health Test */}
      <section className="rounded-2xl border border-[#D7DDD9] bg-white p-5 space-y-3">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div>
            <p className="text-xs font-bold uppercase tracking-wider text-[#56635C]">
              MCP Endpoint URL
            </p>
            <code className="mt-1 block text-sm font-bold text-[#1F6B4A] break-all">
              {mcpUrl}
            </code>
          </div>
          <div className="flex flex-wrap gap-2">
            <button
              type="button"
              onClick={() => void copyText("url", mcpUrl)}
              className="inline-flex min-h-[40px] items-center gap-1.5 rounded-xl border border-[#D7DDD9] px-3 text-xs font-semibold text-[#17211C] hover:bg-[#F1EFE8]"
            >
              {copiedKey === "url" ? <Check className="h-4 w-4 text-[#1F6B4A]" /> : <Copy className="h-4 w-4" />}
              Copy URL
            </button>
            <button
              type="button"
              onClick={() => void testConnectivity()}
              className="inline-flex min-h-[40px] items-center gap-1.5 rounded-xl bg-[#1F6B4A] px-3.5 text-xs font-semibold text-white hover:bg-[#18543A]"
            >
              <Activity className="h-4 w-4" />
              Test Connection
            </button>
          </div>
        </div>
        {healthResult && (
          <p className="rounded-xl bg-[#EEF7F2] px-3.5 py-2 text-xs font-semibold text-[#1F6B4A]">
            {healthResult}
          </p>
        )}
      </section>

      {/* Mint Bearer Token */}
      <section className="rounded-2xl border border-[#D7DDD9] bg-white p-5 space-y-4">
        <h2 className="flex items-center gap-2 text-lg font-bold text-[#17211C]">
          <KeyRound className="h-5 w-5 text-[#1F6B4A]" />
          Personal Bearer Tokens
        </h2>
        <form
          onSubmit={(e) => {
            e.preventDefault();
            createMut.mutate();
          }}
          className="flex flex-wrap items-end gap-3"
        >
          <label className="flex-1 min-w-[180px] text-xs font-bold text-[#17211C]">
            Client Label
            <input
              type="text"
              required
              value={label}
              onChange={(e) => setLabel(e.target.value)}
              className="mt-1 h-11 w-full rounded-xl border border-[#D7DDD9] bg-[#FAF8F3] px-3 text-sm"
            />
          </label>
          <label className="w-36 text-xs font-bold text-[#17211C]">
            Expiry (days)
            <select
              value={days}
              onChange={(e) => setDays(Number(e.target.value))}
              className="mt-1 h-11 w-full rounded-xl border border-[#D7DDD9] bg-[#FAF8F3] px-3 text-sm"
            >
              <option value={7}>7 days</option>
              <option value={30}>30 days</option>
              <option value={90}>90 days</option>
            </select>
          </label>
          <button
            type="submit"
            disabled={createMut.isPending}
            className="h-11 rounded-xl bg-[#1F6B4A] px-5 text-sm font-semibold text-white hover:bg-[#18543A]"
          >
            {createMut.isPending ? "Generating..." : "Generate Token"}
          </button>
        </form>

        {tokensQuery.isError && (
          <ErrorBanner
            message="Could not fetch tokens."
            onRetry={() => void tokensQuery.refetch()}
          />
        )}

        <ul className="divide-y divide-[#F1EFE8] border-t border-[#F1EFE8]">
          {(tokensQuery.data || []).map((tok) => (
            <li
              key={tok.id}
              className="flex flex-wrap items-center justify-between gap-3 py-3 text-sm"
            >
              <div>
                <div className="flex items-center gap-2">
                  <span className="font-bold text-[#17211C]">{tok.label}</span>
                  <code className="rounded bg-[#F1EFE8] px-1.5 py-0.5 text-xs">
                    {tok.prefix}…
                  </code>
                  <span
                    className={`rounded-full px-2 py-0.5 text-[11px] font-bold ${
                      tok.active
                        ? "bg-[#EEF7F2] text-[#1F6B4A]"
                        : "bg-[#FDF1F0] text-[#A8322A]"
                    }`}
                  >
                    {tok.active ? "Active" : "Revoked / Expired"}
                  </span>
                </div>
                <p className="text-xs text-[#56635C]">
                  Created {formatIstTime(tok.created_at)} • Expires{" "}
                  {formatIstTime(tok.expires_at)}
                  {tok.last_used_at ? ` • Last used ${formatIstTime(tok.last_used_at)}` : ""}
                </p>
              </div>
              {tok.active && (
                <button
                  type="button"
                  disabled={revokeMut.isPending}
                  onClick={() => revokeMut.mutate(tok.id)}
                  className="inline-flex min-h-[38px] items-center gap-1 rounded-lg border border-[#A8322A]/40 px-3 text-xs font-semibold text-[#A8322A] hover:bg-[#FDF1F0]"
                >
                  <Trash2 className="h-3.5 w-3.5" />
                  Revoke
                </button>
              )}
            </li>
          ))}
        </ul>
      </section>

      {/* Client Snippets */}
      <section className="rounded-2xl border border-[#D7DDD9] bg-white p-5 space-y-3">
        <div className="flex items-center justify-between">
          <h2 className="text-base font-bold text-[#17211C]">
            Claude Desktop / Cursor / MCP Inspector Config
          </h2>
          <button
            type="button"
            onClick={() => void copyText("snippet", claudeConfig)}
            className="inline-flex min-h-[36px] items-center gap-1.5 rounded-lg border border-[#D7DDD9] px-3 text-xs font-semibold hover:bg-[#F1EFE8]"
          >
            {copiedKey === "snippet" ? <Check className="h-3.5 w-3.5 text-[#1F6B4A]" /> : <Copy className="h-3.5 w-3.5" />}
            Copy JSON
          </button>
        </div>
        <pre className="overflow-x-auto rounded-xl bg-[#17211C] p-4 text-xs text-[#FAF8F3]">
          {claudeConfig}
        </pre>
      </section>

      {/* Copy-once modal */}
      <Dialog.Root open={Boolean(minted)} onOpenChange={(open) => !open && setMinted(null)}>
        <Dialog.Portal>
          <Dialog.Overlay className="fixed inset-0 z-50 bg-black/50" />
          <Dialog.Content className="fixed left-1/2 top-1/2 z-50 w-[92vw] max-w-lg -translate-x-1/2 -translate-y-1/2 rounded-2xl border border-[#D7DDD9] bg-white p-6 shadow-xl">
            <div className="flex items-start justify-between">
              <Dialog.Title className="text-lg font-extrabold text-[#17211C]">
                Copy Your Bearer Token Once
              </Dialog.Title>
              <button
                type="button"
                onClick={() => setMinted(null)}
                aria-label="Close"
                className="rounded-lg p-1 text-[#56635C] hover:bg-[#F1EFE8]"
              >
                <X className="h-5 w-5" />
              </button>
            </div>
            <p className="mt-2 text-xs text-[#A8322A] font-semibold">
              For security, Twiggy stores only a hash of this token. It will never be shown
              again after you close this modal.
            </p>
            <div className="mt-3 rounded-xl border border-[#D7DDD9] bg-[#FAF8F3] p-3 font-mono text-xs break-all text-[#17211C]">
              {minted?.token_once}
            </div>
            <div className="mt-4 flex justify-end gap-2">
              <button
                type="button"
                onClick={() => minted && void copyText("raw", minted.token_once)}
                className="inline-flex min-h-[42px] items-center gap-1.5 rounded-xl bg-[#1F6B4A] px-4 text-xs font-semibold text-white hover:bg-[#18543A]"
              >
                {copiedKey === "raw" ? <Check className="h-4 w-4" /> : <Copy className="h-4 w-4" />}
                {copiedKey === "raw" ? "Copied!" : "Copy Bearer Token"}
              </button>
              <button
                type="button"
                onClick={() => setMinted(null)}
                className="min-h-[42px] rounded-xl border border-[#D7DDD9] px-4 text-xs font-semibold"
              >
                Done
              </button>
            </div>
          </Dialog.Content>
        </Dialog.Portal>
      </Dialog.Root>
    </div>
  );
}
