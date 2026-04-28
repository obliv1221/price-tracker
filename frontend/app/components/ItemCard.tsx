"use client";

import Image from "next/image";
import { useState } from "react";
import type { TrackedItem, PricePoint } from "@/lib/api";
import { api } from "@/lib/api";
import PriceChart from "./PriceChart";

interface Props {
  item: TrackedItem;
  onRefreshed: (id: number, price: number | null, priceText: string) => void;
}

export default function ItemCard({ item, onRefreshed }: Props) {
  const [expanded, setExpanded] = useState(false);
  const [history, setHistory] = useState<PricePoint[] | null>(null);
  const [refreshing, setRefreshing] = useState(false);
  const [loadingHistory, setLoadingHistory] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function handleExpand() {
    if (expanded) {
      setExpanded(false);
      return;
    }
    setExpanded(true);
    if (!history) {
      setLoadingHistory(true);
      try {
        const h = await api.getHistory(item.id);
        setHistory(h);
      } catch (e) {
        setError((e as Error).message);
      } finally {
        setLoadingHistory(false);
      }
    }
  }

  async function handleRefresh(e: React.MouseEvent) {
    e.stopPropagation();
    setRefreshing(true);
    setError(null);
    try {
      const result = await api.refreshItem(item.id);
      onRefreshed(item.id, result.price, result.price_text);
      setHistory(null);
    } catch (e) {
      setError((e as Error).message);
    } finally {
      setRefreshing(false);
    }
  }

  return (
    <div className="bg-white dark:bg-zinc-900 rounded-xl border border-zinc-200 dark:border-zinc-800 overflow-hidden">
      <div
        className="flex items-center gap-4 p-4 cursor-pointer hover:bg-zinc-50 dark:hover:bg-zinc-800/50 transition-colors"
        onClick={handleExpand}
      >
        {item.image_url ? (
          <div className="relative w-16 h-16 flex-shrink-0 rounded-lg overflow-hidden bg-zinc-100">
            <Image
              src={item.image_url}
              alt={item.title ?? "Product"}
              fill
              className="object-contain"
              unoptimized
            />
          </div>
        ) : (
          <div className="w-16 h-16 flex-shrink-0 rounded-lg bg-zinc-100 dark:bg-zinc-800 flex items-center justify-center text-zinc-400 text-xs">
            No img
          </div>
        )}

        <div className="flex-1 min-w-0">
          <p className="font-medium text-sm text-zinc-900 dark:text-zinc-100 truncate">
            {item.title ?? item.url}
          </p>
          <p className="text-xs text-zinc-500 dark:text-zinc-400 truncate mt-0.5">
            {item.url}
          </p>
          {item.price_text && (
            <p className="text-lg font-bold text-indigo-600 dark:text-indigo-400 mt-1">
              {item.price_text}
            </p>
          )}
        </div>

        <div className="w-28 flex-shrink-0">
          {history && history.length > 1 ? (
            <PriceChart history={history} sparkline />
          ) : (
            <div className="h-12 flex items-center justify-center text-xs text-zinc-400">
              {history?.length === 1 ? "1 data point" : "—"}
            </div>
          )}
        </div>

        <button
          onClick={handleRefresh}
          disabled={refreshing}
          className="ml-2 px-3 py-1.5 text-xs rounded-lg bg-zinc-100 dark:bg-zinc-800 text-zinc-700 dark:text-zinc-300 hover:bg-zinc-200 dark:hover:bg-zinc-700 disabled:opacity-50 transition-colors flex-shrink-0"
        >
          {refreshing ? "..." : "Refresh"}
        </button>

        <span className="text-zinc-400 text-xs ml-1">{expanded ? "▲" : "▼"}</span>
      </div>

      {expanded && (
        <div className="border-t border-zinc-100 dark:border-zinc-800 p-4">
          {error && (
            <p className="text-red-500 text-sm mb-3">{error}</p>
          )}
          {loadingHistory ? (
            <div className="h-40 flex items-center justify-center text-zinc-400 text-sm">
              Loading history...
            </div>
          ) : history && history.length > 0 ? (
            <PriceChart history={history} />
          ) : (
            <p className="text-zinc-400 text-sm text-center py-8">
              No price history yet. Hit Refresh to add a data point.
            </p>
          )}
        </div>
      )}
    </div>
  );
}
