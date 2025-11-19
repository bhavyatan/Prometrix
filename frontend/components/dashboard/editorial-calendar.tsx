"use client";
import { useWorkflow } from "@/providers/workflow-provider";
import { Card, CardHeader, CardTitle, CardContent } from "@/components/ui/card";
import { Loader2 } from "lucide-react";
import { motion, AnimatePresence } from "framer-motion";

export default function EditorialCalendar() {
  const { status, liveData } = useWorkflow();
  const plan = liveData?.content_plan || [];
  const loading = status === "running";

  return (
    <Card>
      <CardHeader className="flex items-center justify-between">
        <CardTitle>Editorial Calendar</CardTitle>
        {loading && <Loader2 className="animate-spin h-4 w-4 text-blue-500" />}
      </CardHeader>
      <CardContent className="space-y-2">
        <AnimatePresence>
          {plan.length > 0 ? (
            plan.map((p: any, i: number) => (
              <motion.div
                key={i}
                initial={{ opacity: 0, y: 3 }}
                animate={{ opacity: 1, y: 0 }}
                exit={{ opacity: 0 }}
                className="text-sm border-b last:border-0 border-border/50 pb-1"
              >
                <span className="font-medium">{p.topic_title}</span>
                {p.priority_tags && (
                  <span className="ml-2 text-muted-foreground">[{p.priority_tags}]</span>
                )}
                {p.publish_date && (
                  <span className="ml-2 text-blue-600">
                    ({new Date(p.publish_date).toLocaleDateString()})
                  </span>
                )}
              </motion.div>
            ))
          ) : (
            <div className="text-sm text-muted-foreground">
              {loading ? "Building your calendar..." : "No calendar data yet."}
            </div>
          )}
        </AnimatePresence>
      </CardContent>
    </Card>
  );
}
