// frontend/lib/seoAgentAPI.ts
export const API_BASE = process.env.NEXT_PUBLIC_API_BASE || "http://localhost:5000";

export type Preferences = {
  frequency: "daily" | "weekly" | "monthly";
  business_focus: "traffic" | "authority" | "product";
  time_horizon: number; // 30|60|90
};

export async function startWorkflow(
  keywords: string,
  preferences: Preferences,
  file?: File | null
): Promise<{ session_id: string }> {
  if (file) {
    const form = new FormData();
    form.append("keywords", keywords || "");
    form.append("preferences", JSON.stringify(preferences || {}));
    form.append("file", file);
    const res = await fetch(`${API_BASE}/api/start-workflow`, {
      method: "POST",
      body: form,
    });
    if (!res.ok) throw new Error("Failed to start workflow (upload)");
    return res.json();
  } else {
    const res = await fetch(`${API_BASE}/api/start-workflow`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ keywords, preferences }),
    });
    if (!res.ok) throw new Error("Failed to start workflow");
    return res.json();
  }
}

export async function getStatus(sessionId: string) {
  const res = await fetch(`${API_BASE}/api/status/${sessionId}`, { cache: "no-store" });
  if (!res.ok) throw new Error("Failed to get status");
  return res.json();
}

export async function getResult(sessionId: string) {
  const res = await fetch(`${API_BASE}/api/result/${sessionId}`, { cache: "no-store" });
  if (!res.ok) throw new Error("Failed to get result");
  return res.json();
}

export function downloadArticleUrl(sessionId: string, index: number) {
  return `${API_BASE}/api/download/${sessionId}/${index}`;
}
