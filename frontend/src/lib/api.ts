import type { ApiErrorPayload } from "./types";

let inMemoryCsrfToken: string | null = null;

export function setCsrfToken(token: string | null): void {
  inMemoryCsrfToken = token;
}

export function getCsrfToken(): string | null {
  if (typeof document !== "undefined") {
    const cookies = document.cookie.split(";").map((c) => c.trim());
    for (const c of cookies) {
      if (c.startsWith("twiggy_csrf=")) {
        return decodeURIComponent(c.slice("twiggy_csrf=".length));
      }
    }
  }
  return inMemoryCsrfToken;
}

export class ApiClientError extends Error {
  status: number;
  code: string;
  field?: string | null;
  suggestion?: string | null;
  details?: Record<string, unknown>;

  constructor(status: number, payload: ApiErrorPayload) {
    super(payload.message || "Request failed");
    this.status = status;
    this.code = payload.code || "REQUEST_ERROR";
    this.field = payload.field;
    this.suggestion = payload.suggestion;
    this.details = payload.details;
  }
}

export async function apiRequest<T>(
  path: string,
  options: RequestInit & { skipAuthRedirect?: boolean } = {}
): Promise<T> {
  const { skipAuthRedirect, headers, method = "GET", ...rest } = options;
  const isMutation = !["GET", "HEAD", "OPTIONS"].includes(method.toUpperCase());

  const reqHeaders = new Headers(headers);
  if (!reqHeaders.has("Content-Type") && rest.body && typeof rest.body === "string") {
    reqHeaders.set("Content-Type", "application/json");
  }
  if (isMutation) {
    const csrf = getCsrfToken();
    if (csrf) {
      reqHeaders.set("X-CSRF-Token", csrf);
    }
  }

  const resp = await fetch(path, {
    method,
    credentials: "same-origin",
    headers: reqHeaders,
    ...rest,
  });

  if (!resp.ok) {
    let payload: ApiErrorPayload = { code: `HTTP_${resp.status}`, message: resp.statusText };
    try {
      const parsed = await resp.json();
      if (parsed?.error) {
        payload = parsed.error;
      }
    } catch {
      // non-JSON fallback
    }
    if (
      resp.status === 401 &&
      !skipAuthRedirect &&
      typeof window !== "undefined" &&
      !window.location.pathname.startsWith("/login") &&
      !window.location.pathname.startsWith("/signup")
    ) {
      const next = encodeURIComponent(window.location.pathname + window.location.search);
      window.location.assign(`/login?next=${next}`);
    }
    throw new ApiClientError(resp.status, payload);
  }

  return (await resp.json()) as T;
}

export interface StreamEvent {
  event: string;
  data: Record<string, unknown>;
}

export async function streamChatSse(
  body: {
    message_id: string;
    conversation_id?: string | null;
    text: string;
    input_mode: "text" | "voice";
  },
  onEvent: (ev: StreamEvent) => void,
  signal?: AbortSignal
): Promise<void> {
  const csrf = getCsrfToken();
  const headers: Record<string, string> = {
    "Content-Type": "application/json",
    Accept: "text/event-stream",
  };
  if (csrf) {
    headers["X-CSRF-Token"] = csrf;
  }

  const resp = await fetch("/api/chat", {
    method: "POST",
    credentials: "same-origin",
    headers,
    body: JSON.stringify(body),
    signal,
  });

  if (!resp.ok) {
    let payload: ApiErrorPayload = { code: `HTTP_${resp.status}`, message: resp.statusText };
    try {
      const parsed = await resp.json();
      if (parsed?.error) payload = parsed.error;
    } catch {
      // ignore
    }
    throw new ApiClientError(resp.status, payload);
  }

  const reader = resp.body?.getReader();
  if (!reader) return;

  const decoder = new TextDecoder();
  let buffer = "";

  while (true) {
    const { done, value } = await reader.read();
    if (done) break;
    buffer += decoder.decode(value, { stream: true });

    const blocks = buffer.split("\n\n");
    buffer = blocks.pop() ?? "";

    for (const block of blocks) {
      if (!block.trim()) continue;
      let evName = "message";
      const dataLines: string[] = [];
      for (const line of block.split("\n")) {
        if (line.startsWith("event:")) {
          evName = line.slice("event:".length).trim();
        } else if (line.startsWith("data:")) {
          dataLines.push(line.slice("data:".length).trim());
        }
      }
      if (dataLines.length > 0) {
        try {
          onEvent({ event: evName, data: JSON.parse(dataLines.join("")) });
        } catch {
          // ignore malformed SSE chunk
        }
      }
    }
  }
}
