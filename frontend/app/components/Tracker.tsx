"use client";

import { useState, useEffect, useCallback } from "react";
import { api, type TrackedItem } from "@/lib/api";
import ItemCard from "./ItemCard";

export default function Tracker() {
  const [url, setUrl] = useState("");
  const [items, setItems] = useState<TrackedItem[]>([]);
  const [tracking, setTracking] = useState(false);
  const [refreshingAll, setRefreshingAll] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);

  const loadItems = useCallback(async () => {
    try {
      const data = await api.listItems();
      setItems(data);
    } catch {
      // silently fail on load
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    loadItems();
  }, [loadItems]);

  async function handleTrack(e: React.FormEvent) {
    e.preventDefault();
    if (!url.trim()) return;
    setTracking(true);
    setError(null);
    try {
      const item = await api.addItem(url.trim());
      setItems((prev) => {
        if (prev.find((i) => i.id === item.id)) return prev;
        return [item, ...prev];
      });
      setUrl("");
    } catch (e) {
      setError((e as Error).message);
    } finally {
      setTracking(false);
    }
  }

  async function handleRefreshAll() {
    setRefreshingAll(true);
    setError(null);
    try {
      await api.refreshAll();
      await loadItems();
    } catch (e) {
      setError((e as Error).message);
    } finally {
      setRefreshingAll(false);
    }
  }

  function handleItemRefreshed(id: number, price: number | null, priceText: string) {
    setItems((prev) =>
      prev.map((item) =>
        item.id === id ? { ...item, price, price_text: priceText } : item
      )
    );
  }

  return (
    <div className="min-h-screen bg-zinc-50 dark:bg-zinc-950 py-10 px-4">
      <div className="max-w-2xl mx-auto space-y-6">
        <div className="text-center space-y-1">
          <h1 className="text-3xl font-bold text-zinc-900 dark:text-zinc-50 tracking-tight">
            Price Tracker
          </h1>
          <p className="text-zinc-500 dark:text-zinc-400 text-sm">
            Paste a product URL to track its price over time
          </p>
        </div>

        <form onSubmit={handleTrack} className="flex gap-2">
          <input
            type="url"
            value={url}
            onChange={(e) => setUrl(e.target.value)}
            placeholder="https://www.bestbuy.com/site/..."
            required
            className="flex-1 rounded-xl border border-zinc-200 dark:border-zinc-700 bg-white dark:bg-zinc-900 px-4 py-2.5 text-sm text-zinc-900 dark:text-zinc-100 placeholder-zinc-400 focus:outline-none focus:ring-2 focus:ring-indigo-500"
          />
          <button
            type="submit"
            disabled={tracking}
            className="px-5 py-2.5 rounded-xl bg-indigo-600 text-white text-sm font-medium hover:bg-indigo-700 disabled:opacity-60 transition-colors"
          >
            {tracking ? "Tracking..." : "Track"}
          </button>
          <button
            type="button"
            onClick={handleRefreshAll}
            disabled={refreshingAll || items.length === 0}
            className="px-4 py-2.5 rounded-xl bg-zinc-200 dark:bg-zinc-800 text-zinc-700 dark:text-zinc-300 text-sm font-medium hover:bg-zinc-300 dark:hover:bg-zinc-700 disabled:opacity-50 transition-colors"
          >
            {refreshingAll ? "..." : "Refresh all"}
          </button>
        </form>

        {error && (
          <div className="rounded-xl bg-red-50 dark:bg-red-950/30 border border-red-200 dark:border-red-800 px-4 py-3 text-sm text-red-700 dark:text-red-400">
            {error}
          </div>
        )}

        {loading ? (
          <div className="text-center text-zinc-400 text-sm py-16">Loading...</div>
        ) : items.length === 0 ? (
          <div className="text-center text-zinc-400 text-sm py-16">
            No items tracked yet. Paste a URL above to get started.
          </div>
        ) : (
          <div className="space-y-3">
            {items.map((item) => (
              <ItemCard
                key={item.id}
                item={item}
                onRefreshed={handleItemRefreshed}
              />
            ))}
          </div>
        )}
      </div>
    </div>
  );
}
