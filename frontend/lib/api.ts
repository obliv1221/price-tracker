const BASE_URL = process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000";

export interface PricePoint {
  price: number | null;
  price_text: string;
  scraped_at: number;
}

export interface TrackedItem {
  id: number;
  url: string;
  title: string | null;
  image_url: string | null;
  created_at: number;
  price: number | null;
  price_text: string | null;
  scraped_at: number | null;
}

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const res = await fetch(`${BASE_URL}${path}`, init);
  if (!res.ok) {
    const body = await res.json().catch(() => ({}));
    throw new Error(body.detail ?? `HTTP ${res.status}`);
  }
  return res.json();
}

export const api = {
  addItem: (url: string) =>
    request<TrackedItem>("/items", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ url }),
    }),

  listItems: () => request<TrackedItem[]>("/items"),

  getHistory: (id: number) => request<PricePoint[]>(`/items/${id}/history`),

  refreshItem: (id: number) => request<{ id: number; price: number; price_text: string }>(`/items/${id}/refresh`, { method: "POST" }),

  refreshAll: () => request<{ id: number; price?: number; error?: string }[]>("/refresh-all", { method: "POST" }),
};
