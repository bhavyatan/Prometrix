"use client";
import React, { createContext, useContext, useEffect, useState, useCallback } from "react";

// ---------------------------------------------
// 🧠 Define Strong Typings for Workflow Data
// ---------------------------------------------
export type WorkflowData = {
  keywords?: string[];
  enriched_keywords?: string[];
  content_briefs?: any[];
  completed_articles?: any[];
  user_preferences?: {
    frequency?: string;
    business_focus?: string;
    time_horizon?: number;
  };
  [key: string]: any; // allows extra fields from backend without error
};

export type WorkflowContextType = {
  status: "idle" | "loading" | "running" | "error" | "completed";
  liveData: WorkflowData | null;
  startWorkflow: (payload: any) => Promise<void>;
  stopWorkflow: () => void;
  error: string | null;
};

// ---------------------------------------------
// ⚙️ Create Context
// ---------------------------------------------
const WorkflowContext = createContext<WorkflowContextType | undefined>(undefined);

// ---------------------------------------------
// 🧩 Provider Component
// ---------------------------------------------
export const WorkflowProvider = ({ children }: { children: React.ReactNode }) => {
  const [status, setStatus] = useState<WorkflowContextType["status"]>("idle");
  const [liveData, setLiveData] = useState<WorkflowData | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [intervalId, setIntervalId] = useState<NodeJS.Timeout | null>(null);

  const API_BASE = process.env.NEXT_PUBLIC_API_BASE || "http://127.0.0.1:5000";

  // ---------------------------------------------
  // ▶ Start Workflow (POST)
  // ---------------------------------------------
  const startWorkflow = useCallback(async (payload: any) => {
    try {
      setStatus("loading");
      const response = await fetch(`${API_BASE}/api/start-workflow`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(payload),
      });

      if (!response.ok) throw new Error(`Start workflow failed: ${response.statusText}`);

      const data = await response.json();
      setStatus("running");
      setLiveData(data);
    } catch (err: any) {
      setStatus("error");
      setError(err.message || "Unknown error starting workflow");
    }
  }, [API_BASE]);

  // ---------------------------------------------
  // ⏸ Stop Workflow (clear interval)
  // ---------------------------------------------
  const stopWorkflow = useCallback(() => {
    if (intervalId) clearInterval(intervalId);
    setIntervalId(null);
    setStatus("idle");
  }, [intervalId]);

  // ---------------------------------------------
  // 🔄 Polling Backend for Updates
  // ---------------------------------------------
  useEffect(() => {
    if (status === "running") {
      const id = setInterval(async () => {
        try {
          const res = await fetch(`${API_BASE}/api/workflow-status`);
          if (!res.ok) throw new Error("Failed to fetch status");
          const updated = await res.json();

          setLiveData((prev) => ({ ...prev, ...updated }));

          if (updated?.status === "completed") {
            setStatus("completed");
            clearInterval(id);
          }
        } catch (err) {
          console.error("Polling error:", err);
        }
      }, 4000); // poll every 4s

      setIntervalId(id);
      return () => clearInterval(id);
    }
  }, [status, API_BASE]);

  // ---------------------------------------------
  // 🧩 Provide Context Value
  // ---------------------------------------------
  const value: WorkflowContextType = {
    status,
    liveData,
    startWorkflow,
    stopWorkflow,
    error,
  };

  return (
    <WorkflowContext.Provider value={value}>
      {children}
    </WorkflowContext.Provider>
  );
};

// ---------------------------------------------
// 🪄 Custom Hook
// ---------------------------------------------
export const useWorkflow = (): WorkflowContextType => {
  const context = useContext(WorkflowContext);
  if (!context) {
    throw new Error("useWorkflow must be used within a WorkflowProvider");
  }
  return context;
};
