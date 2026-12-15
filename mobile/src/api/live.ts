import { z } from 'zod';

/** A change the server tells the app about (API_CONVENTIONS §14): what kind, and ids only. */
export interface LiveMessage {
  type: string;
  data: Record<string, unknown>;
}

export interface LiveConnectionOptions {
  url: string;
  accessToken: () => string | null;
  /** Renews the access token, sharing a refresh under way; null when the session is gone. */
  refresh: () => Promise<string | null>;
  onMessage: (message: LiveMessage) => void;
  /** After a lost connection is back: something may have been missed, so refetch over REST. */
  onReconnect: () => void;
}

export interface LiveConnection {
  start: () => void;
  stop: () => void;
  /** Sends the new token after a refresh, so the server keeps the connection open. */
  renew: () => void;
}

const envelope = z.object({ type: z.string(), data: z.record(z.string(), z.unknown()) });

const PING_EVERY_MS = 30_000;
const FIRST_RETRY_MS = 1_000;
const LONGEST_RETRY_MS = 60_000;

// The server's close codes (API_CONVENTIONS §14). A revoked session, a suspended account, and a
// message the server doesn't take won't work better a second time.
const TOKEN_EXPIRED = 4401;
const REFUSED: ReadonlySet<number> = new Set([1008, 4403]);

function read(text: unknown): LiveMessage | null {
  try {
    return envelope.parse(JSON.parse(String(text)));
  } catch {
    return null;
  }
}

/**
 * The app's one live connection (D-033, D-091). It only signals that something changed: the app
 * then refetches over REST, which stays the source of truth. The access token goes in the first
 * message, never in the URL. A lost connection comes back by itself, waiting longer each time.
 */
export function createLiveConnection(options: LiveConnectionOptions): LiveConnection {
  let socket: WebSocket | null = null;
  let ping: ReturnType<typeof setInterval> | undefined;
  let retry: ReturnType<typeof setTimeout> | undefined;
  let failures = 0;
  let connectedBefore = false;
  let running = false;

  const authenticate = () => {
    const token = options.accessToken();
    if (token && socket?.readyState === WebSocket.OPEN) {
      socket.send(JSON.stringify({ type: 'auth', data: { access_token: token } }));
    }
  };
  const forget = () => {
    clearInterval(ping);
    clearTimeout(retry);
    ping = undefined;
    socket = null;
  };
  const accepted = () => {
    failures = 0;
    ping = setInterval(() => socket?.send(JSON.stringify({ type: 'ping' })), PING_EVERY_MS);
    if (connectedBefore) options.onReconnect();
    connectedBefore = true;
  };
  const connectLater = () => {
    const longest = Math.min(LONGEST_RETRY_MS, FIRST_RETRY_MS * 2 ** failures);
    failures += 1;
    // Spread out, so a restarted server isn't met by every device at once.
    retry = setTimeout(connect, longest / 2 + (Math.random() * longest) / 2);
  };
  const lost = async (code: number) => {
    forget();
    if (!running || REFUSED.has(code)) return;
    if (code === TOKEN_EXPIRED) {
      // A rejected refresh has ended the session; a failed one is tried again later.
      const token = await options.refresh().catch(() => undefined);
      if (token === null || !running || socket !== null) return;
    }
    connectLater();
  };
  function connect() {
    const opened = new WebSocket(options.url);
    socket = opened;
    opened.onopen = authenticate;
    opened.onmessage = (event) => {
      const message = read(event.data);
      if (socket !== opened || message === null) return;
      if (message.type !== 'auth.ok') options.onMessage(message);
      else if (ping === undefined) accepted();
    };
    opened.onclose = (event) => {
      if (socket === opened) void lost(event.code ?? 0);
    };
  }
  return {
    start() {
      if (running) return;
      running = true;
      connect();
    },
    stop() {
      running = false;
      const closing = socket;
      forget();
      closing?.close();
    },
    renew: authenticate,
  };
}
