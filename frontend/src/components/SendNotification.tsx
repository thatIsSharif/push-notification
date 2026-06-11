"use client";

import { useState } from "react";
import {
  sendNotification,
  type NotificationPayload,
  type NotificationResponse,
} from "@/lib/api";
import { ResponseViewer } from "./ResponseViewer";

export function SendNotification() {
  const [form, setForm] = useState<NotificationPayload>({
    user_id: "",
    title: "",
    body: "",
    data: {},
  });
  const [dataJson, setDataJson] = useState("{}");
  const [loading, setLoading] = useState(false);
  const [response, setResponse] = useState<NotificationResponse | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [payloadPreview, setPayloadPreview] = useState<string | null>(null);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    setResponse(null);

    let data: Record<string, unknown> = {};
    try {
      data = JSON.parse(dataJson || "{}");
    } catch {
      setError("Invalid JSON in Data field");
      return;
    }

    const payload: NotificationPayload = { ...form, data };
    setPayloadPreview(JSON.stringify(payload, null, 2));
    setLoading(true);

    try {
      const res = await sendNotification(payload);
      setResponse(res);
    } catch (err) {
      setError(err instanceof Error ? err.message : "An error occurred");
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="space-y-6">
      <form onSubmit={handleSubmit} className="space-y-4">
        <div>
          <label className="block text-sm font-medium mb-1">User ID *</label>
          <input
            type="text"
            value={form.user_id}
            onChange={(e) => setForm({ ...form, user_id: e.target.value })}
            required
            className="w-full px-3 py-2 border rounded-lg bg-white dark:bg-gray-800 border-gray-300 dark:border-gray-600 focus:ring-2 focus:ring-blue-500 focus:border-transparent outline-none"
            placeholder="e.g. user_123"
          />
        </div>

        <div>
          <label className="block text-sm font-medium mb-1">Title *</label>
          <input
            type="text"
            value={form.title}
            onChange={(e) => setForm({ ...form, title: e.target.value })}
            required
            className="w-full px-3 py-2 border rounded-lg bg-white dark:bg-gray-800 border-gray-300 dark:border-gray-600 focus:ring-2 focus:ring-blue-500 focus:border-transparent outline-none"
            placeholder="Notification title"
          />
        </div>

        <div>
          <label className="block text-sm font-medium mb-1">Body</label>
          <textarea
            value={form.body || ""}
            onChange={(e) => setForm({ ...form, body: e.target.value })}
            rows={3}
            className="w-full px-3 py-2 border rounded-lg bg-white dark:bg-gray-800 border-gray-300 dark:border-gray-600 focus:ring-2 focus:ring-blue-500 focus:border-transparent outline-none"
            placeholder="Notification body text"
          />
        </div>

        <div>
          <label className="block text-sm font-medium mb-1">
            Data (JSON)
          </label>
          <textarea
            value={dataJson}
            onChange={(e) => setDataJson(e.target.value)}
            rows={3}
            className="w-full px-3 py-2 border rounded-lg bg-white dark:bg-gray-800 border-gray-300 dark:border-gray-600 focus:ring-2 focus:ring-blue-500 focus:border-transparent outline-none font-mono text-sm"
            placeholder='{"key": "value"}'
          />
        </div>

        <button
          type="submit"
          disabled={loading}
          className="w-full py-2.5 px-4 bg-blue-600 hover:bg-blue-700 disabled:bg-blue-400 text-white font-medium rounded-lg transition-colors"
        >
          {loading ? "Sending..." : "Send Notification"}
        </button>
      </form>

      <ResponseViewer
        response={response}
        error={error}
        payload={payloadPreview}
      />
    </div>
  );
}
