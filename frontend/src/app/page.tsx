"use client";

import { useState } from "react";
import { SendNotification } from "@/components/SendNotification";
import { BroadcastNotification } from "@/components/BroadcastNotification";

type Tab = "send" | "broadcast";

export default function Home() {
  const [activeTab, setActiveTab] = useState<Tab>("send");

  return (
    <div className="min-h-screen bg-gray-50 dark:bg-gray-950">
      <header className="bg-white dark:bg-gray-900 border-b border-gray-200 dark:border-gray-800">
        <div className="max-w-4xl mx-auto px-4 py-6">
          <h1 className="text-2xl font-bold">Push Notification Dashboard</h1>
          <p className="text-gray-500 dark:text-gray-400 text-sm mt-1">
            Send and broadcast push notifications through the API
          </p>
        </div>
      </header>

      <main className="max-w-4xl mx-auto px-4 py-8">
        <div className="bg-white dark:bg-gray-900 rounded-xl shadow-sm border border-gray-200 dark:border-gray-800">
          <div className="border-b border-gray-200 dark:border-gray-800">
            <nav className="flex">
              <button
                onClick={() => setActiveTab("send")}
                className={`px-6 py-3 text-sm font-medium border-b-2 transition-colors ${
                  activeTab === "send"
                    ? "border-blue-600 text-blue-600"
                    : "border-transparent text-gray-500 hover:text-gray-700 dark:hover:text-gray-300"
                }`}
              >
                Send Notification
              </button>
              <button
                onClick={() => setActiveTab("broadcast")}
                className={`px-6 py-3 text-sm font-medium border-b-2 transition-colors ${
                  activeTab === "broadcast"
                    ? "border-blue-600 text-blue-600"
                    : "border-transparent text-gray-500 hover:text-gray-700 dark:hover:text-gray-300"
                }`}
              >
                Broadcast Notification
              </button>
            </nav>
          </div>

          <div className="p-6">
            {activeTab === "send" ? (
              <SendNotification />
            ) : (
              <BroadcastNotification />
            )}
          </div>
        </div>
      </main>
    </div>
  );
}
