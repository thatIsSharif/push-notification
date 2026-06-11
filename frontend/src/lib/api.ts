const BACKEND_URL = process.env.NEXT_PUBLIC_BACKEND_URL || "http://localhost:8000";

export interface NotificationPayload {
  user_id: string;
  title: string;
  body?: string;
  data?: Record<string, unknown>;
  badge?: number;
  sound?: string;
  priority?: "high" | "normal";
}

export interface NotificationResponse {
  event_id: string;
  status: string;
  user_id: string;
  timestamp: string;
  message: string;
}

export interface BroadcastPayload {
  title: string;
  body?: string;
  data?: Record<string, unknown>;
  badge?: number;
  sound?: string;
  priority?: "high" | "normal";
}

export interface BroadcastResponse {
  event_ids: string[];
  status: string;
  user_ids: string[];
  timestamp: string;
  message: string;
}

export interface ApiError {
  detail: string;
}

export async function sendNotification(
  payload: NotificationPayload
): Promise<NotificationResponse> {
  const res = await fetch(`${BACKEND_URL}/notify`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });

  if (!res.ok) {
    const error: ApiError = await res.json();
    throw new Error(error.detail || `HTTP ${res.status}`);
  }

  return res.json();
}

export async function broadcastNotification(
  payload: BroadcastPayload
): Promise<BroadcastResponse> {
  const res = await fetch(`${BACKEND_URL}/notify/broadcast`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });

  if (!res.ok) {
    const error: ApiError = await res.json();
    throw new Error(error.detail || `HTTP ${res.status}`);
  }

  return res.json();
}
