"use client";

import { useEffect, useMemo, useRef, useState } from "react";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Textarea } from "@/components/ui/textarea";
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "@/components/ui/select";
import { Progress } from "@/components/ui/progress";
import { startWorkflow, getStatus, getResult, downloadArticleUrl, type Preferences } from "@/lib/seoAgentAPI";
import { Download, Play, Upload } from "lucide-react";

export default function ArticleGenerator() {
  const [keywords, setKeywords] = useState<string>("");
  const [frequency, setFrequency] = useState<Preferences["frequency"]>("weekly");
  const [focus, setFocus] = useState<Preferences["business_focus"]>("traffic");
  const [horizon, setHorizon] = useState<number>(30);
  const [sessionId, setSessionId] = useState<string | null>(null);
  const [status, setStatus] = useState<{ status: string; progress: number; error?: string } | null>(null);
  const [result, setResult] = useState<any>(null);
  const [file, setFile] = useState<File | null>(null);

  const pollingRef = useRef<any>(null);

  const preferences = useMemo<Preferences>(() => ({
    frequency,
    business_focus: focus,
    time_horizon: horizon,
  }), [frequency, focus, horizon]);

  const canStart = (keywords?.trim().length ?? 0) > 0 || !!file;

  const start = async () => {
    if (!canStart) return;
    setResult(null);
    setStatus({ status: "running", progress: 0 });
    const { session_id } = await startWorkflow(keywords.trim(), preferences, file || undefined);
    setSessionId(session_id);

    if (pollingRef.current) clearInterval(pollingRef.current);
    pollingRef.current = setInterval(async () => {
      try {
        const st = await getStatus(session_id);
        setStatus(st);
        if (st.status === "completed" || st.status === "error") {
          clearInterval(pollingRef.current);
          const rs = await getResult(session_id);
          setResult(rs);
        }
      } catch (e) {
        console.error(e);
      }
    }, 1500);
  };

  useEffect(() => {
    return () => {
      if (pollingRef.current) clearInterval(pollingRef.current);
    };
  }, []);

  return (
    <div className="space-y-6">
      <Card className="border border-blue-300 bg-gradient-to-br from-blue-50 via-white to-cyan-50">
        <CardHeader>
          <CardTitle className="text-lg">Start SEO Workflow</CardTitle>
        </CardHeader>
        <CardContent className="space-y-4">
          <div className="grid md:grid-cols-2 gap-4">
            <div className="space-y-2">
              <Label>Keywords (comma-separated)</Label>
              <Textarea
                placeholder="seo tools, content marketing, keyword research"
                value={keywords}
                onChange={(e) => setKeywords(e.target.value)}
                className="min-h-[90px]"
              />
            </div>
            <div className="space-y-2">
              <Label>Or Upload CSV/XLSX</Label>
              <Input type="file" accept=".csv,.xlsx,.xls" onChange={(e) => setFile(e.target.files?.[0] || null)} />
              {file ? <div className="text-sm text-muted-foreground">Selected: {file.name}</div> : null}
            </div>
          </div>

          <div className="grid md:grid-cols-3 gap-4">
            <div>
              <Label>Publishing Frequency</Label>
              <Select value={frequency} onValueChange={(v: any) => setFrequency(v)}>
                <SelectTrigger className="mt-1">
                  <SelectValue />
                </SelectTrigger>
                <SelectContent>
                  <SelectItem value="daily">daily</SelectItem>
                  <SelectItem value="weekly">weekly</SelectItem>
                  <SelectItem value="monthly">monthly</SelectItem>
                </SelectContent>
              </Select>
            </div>
            <div>
              <Label>Business Focus</Label>
              <Select value={focus} onValueChange={(v: any) => setFocus(v)}>
                <SelectTrigger className="mt-1">
                  <SelectValue />
                </SelectTrigger>
                <SelectContent>
                  <SelectItem value="traffic">traffic</SelectItem>
                  <SelectItem value="authority">authority</SelectItem>
                  <SelectItem value="product">product</SelectItem>
                </SelectContent>
              </Select>
            </div>
            <div>
              <Label>Time Horizon</Label>
              <Select value={String(horizon)} onValueChange={(v: any) => setHorizon(parseInt(v))}>
                <SelectTrigger className="mt-1">
                  <SelectValue />
                </SelectTrigger>
                <SelectContent>
                  <SelectItem value="30">30 days</SelectItem>
                  <SelectItem value="60">60 days</SelectItem>
                  <SelectItem value="90">90 days</SelectItem>
                </SelectContent>
              </Select>
            </div>
          </div>

          <div className="flex items-center gap-3">
            <Button disabled={!canStart} onClick={start} className="gap-2">
              <Play size={16} /> Start Workflow
            </Button>
            {file && (
              <div className="inline-flex items-center text-sm text-muted-foreground gap-1">
                <Upload size={14} /> using file upload
              </div>
            )}
          </div>

          {status ? (
            <div className="space-y-2">
              <div className="text-sm">Status: {status.status}{status.error ? ` — ${status.error}` : ""}</div>
              <Progress value={(status.progress || 0) * 100} />
            </div>
          ) : null}
        </CardContent>
      </Card>

      {/* Results */}
      {result ? (
        <>
          {/* Editorial Plan */}
          {Array.isArray(result.plan) && result.plan.length > 0 && (
            <Card>
              <CardHeader><CardTitle>Editorial Plan</CardTitle></CardHeader>
              <CardContent className="space-y-2">
                {result.plan.map((p: any, i: number) => (
                  <div key={i} className="text-sm">
                    <span className="font-medium">{p.topic_title}</span>
                    {p.priority_tags ? <span className="ml-2 text-muted-foreground">[{p.priority_tags}]</span> : null}
                    {typeof p.cos !== "undefined" ? <span className="ml-2">COS: {p.cos}</span> : null}
                  </div>
                ))}
              </CardContent>
            </Card>
          )}

          {/* Articles */}
          <Card>
            <CardHeader><CardTitle>Generated Articles</CardTitle></CardHeader>
            <CardContent className="space-y-4">
              {Array.isArray(result.articles) && result.articles.length > 0 ? (
                result.articles.map((a: any, i: number) => {
                  const brief = a.brief || {};
                  const title = brief.topic || brief.meta_title || `Article ${i+1}`;
                  const score = a.verification_score ?? "-";
                  const downloadUrl = sessionId ? downloadArticleUrl(sessionId, i) : "#";
                  return (
                    <div key={i} className="border rounded-lg p-3">
                      <div className="flex items-center justify-between">
                        <div className="font-medium">{title}</div>
                        <div className="text-sm text-muted-foreground">Score: {score}/100</div>
                      </div>
                      <div className="mt-2">
                        <a href={downloadUrl}>
                          <Button size="sm" variant="secondary" className="gap-2">
                            <Download size={14} /> Download .md
                          </Button>
                        </a>
                      </div>
                    </div>
                  );
                })
              ) : (
                <div className="text-sm text-muted-foreground">No articles yet.</div>
              )}
            </CardContent>
          </Card>
        </>
      ) : null}
    </div>
  );
}
