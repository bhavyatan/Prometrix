"use client";
import { useWorkflow } from "@/providers/workflow-provider";
import { Card, CardHeader, CardTitle, CardContent } from "@/components/ui/card";
import { Loader2 } from "lucide-react";
import { motion, AnimatePresence } from "framer-motion";

export default function KeywordResearch() {
  const { status, liveData } = useWorkflow();
  const enriched = liveData?.enriched_keywords || [];
  const topics = liveData?.topics || [];
  const loading = status === "running";

  return (
    <div className="space-y-6">
      <Card>
        <CardHeader className="flex items-center justify-between">
          <CardTitle>Enriched Keywords</CardTitle>
          {loading && <Loader2 className="animate-spin h-4 w-4 text-blue-500" />}
        </CardHeader>
        <CardContent className="space-y-1">
          <AnimatePresence>
            {enriched.length > 0 ? (
              enriched.slice(0, 80).map((k: any, i: number) => (
                <motion.div
                  key={i}
                  initial={{ opacity: 0, y: 4 }}
                  animate={{ opacity: 1, y: 0 }}
                  exit={{ opacity: 0 }}
                  className="text-sm"
                >
                  {k.keyword} — <span className="text-muted-foreground">vol:</span> {k.volume ?? "-"}{" "}
                  <span className="text-muted-foreground">comp:</span> {k.competition ?? "-"}{" "}
                  <span className="text-muted-foreground">src:</span> {k.source ?? "-"}
                </motion.div>
              ))
            ) : (
              <div className="text-sm text-muted-foreground">
                {loading ? "Fetching keywords..." : "No data yet. Run a workflow first."}
              </div>
            )}
          </AnimatePresence>
        </CardContent>
      </Card>

      <Card>
        <CardHeader className="flex items-center justify-between">
          <CardTitle>Scored & Clustered Topics</CardTitle>
          {loading && <Loader2 className="animate-spin h-4 w-4 text-blue-500" />}
        </CardHeader>
        <CardContent className="space-y-1">
          <AnimatePresence>
            {topics.length > 0 ? (
              topics.slice(0, 50).map((c: any, i: number) => (
                <motion.div
                  key={i}
                  initial={{ opacity: 0, y: 4 }}
                  animate={{ opacity: 1, y: 0 }}
                  exit={{ opacity: 0 }}
                  className="text-sm"
                >
                  <span className="font-medium">{c.topic_title || "Topic"}</span>
                  {c.priority_tags && (
                    <span className="ml-2 text-muted-foreground">[{c.priority_tags}]</span>
                  )}
                  {typeof c.cos !== "undefined" && <span className="ml-2">COS: {c.cos}</span>}
                </motion.div>
              ))
            ) : (
              <div className="text-sm text-muted-foreground">
                {loading ? "Analyzing topics..." : "No topics available yet."}
              </div>
            )}
          </AnimatePresence>
        </CardContent>
      </Card>
    </div>
  );
}
