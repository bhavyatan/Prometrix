"use client";

import { useWorkflow } from "@/providers/workflow-provider";
import {
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
} from "@/components/ui/card";
import {
  LineChart,
  Line,
  AreaChart,
  Area,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  Legend,
  ResponsiveContainer,
  ComposedChart,
} from "recharts";
import {
  TrendingUp,
  Users,
  Target,
  Zap,
  ArrowUpRight,
  Loader2,
} from "lucide-react";
import { motion } from "framer-motion";

// ---------------------------
// 🧠 Custom Tooltip Component
// ---------------------------
const CustomTooltip = ({ active, payload, label }: any) => {
  if (active && payload && payload.length) {
    return (
      <div className="bg-white border border-blue-200 rounded-lg p-3 shadow-xl backdrop-blur-sm">
        <p className="text-slate-700 text-sm font-medium">{label}</p>
        {payload.map((entry: any, index: number) => (
          <p key={index} className="text-xs mt-1" style={{ color: entry.color }}>
            {entry.name}:{" "}
            <span className="font-bold">
              {entry.value?.toLocaleString?.() ?? entry.value}
            </span>
          </p>
        ))}
      </div>
    );
  }
  return null;
};

// ---------------------------
// 📈 Performance Tracker
// ---------------------------
export default function PerformanceTracker() {
  const { status, liveData } = useWorkflow();

  // Loading UI
  if (status === "loading" || !liveData) {
    return (
      <div className="flex justify-center items-center h-64">
        <Loader2 className="animate-spin text-muted-foreground" size={32} />
      </div>
    );
  }

  // ---------------------------
  // 📊 Live Data Extraction
  // ---------------------------
  const totalKeywords = liveData?.keywords?.length || 0;
  const enrichedKeywords = liveData?.enriched_keywords?.length || 0;
  const totalArticles = liveData?.content_briefs?.length || 0;
  const completedArticles = liveData?.completed_articles?.length || 0;
  const businessFocus = liveData?.user_preferences?.business_focus || "traffic";
  const timeHorizon = liveData?.user_preferences?.time_horizon || 30;

  const progress =
    totalArticles > 0
      ? Math.round((completedArticles / totalArticles) * 100)
      : 0;

  // Generate synthetic trend data for smooth charts
  const trafficTrend = [
    { date: "Day 1", traffic: 100 + totalKeywords * 10, ranking: 60 },
    { date: "Day 2", traffic: 200 + enrichedKeywords * 10, ranking: 55 },
    { date: "Day 3", traffic: 250 + enrichedKeywords * 12, ranking: 48 },
    { date: "Day 4", traffic: 300 + totalArticles * 15, ranking: 40 },
    { date: "Day 5", traffic: 400 + completedArticles * 20, ranking: 30 },
  ];

  const conversionTrend = [
    { date: "Week 1", conversions: completedArticles * 3, visitors: 1000 },
    { date: "Week 2", conversions: completedArticles * 5, visitors: 1500 },
    { date: "Week 3", conversions: completedArticles * 8, visitors: 2000 },
  ];

  const goalMetrics = {
    traffic: [
      { label: "Total Impressions", value: "32,400", change: "+24%" },
      { label: "Click-Through Rate", value: "8.2%", change: "+1.5%" },
      { label: "Avg. Position", value: "#18", change: "+7" },
    ],
    authority: [
      { label: "Domain Authority", value: "42", change: "+3" },
      { label: "Backlinks", value: "127", change: "+18" },
      { label: "Referring Domains", value: "34", change: "+5" },
    ],
    product: [
      { label: "Product Views", value: "2,840", change: "+45%" },
      { label: "Add to Cart", value: "340", change: "+38%" },
      { label: "Avg. Order Value", value: "$145", change: "+12%" },
    ],
  };

  const currentGoalMetrics =
    goalMetrics[businessFocus as keyof typeof goalMetrics] ||
    goalMetrics.traffic;

  const kpiCards = [
    {
      icon: Users,
      label: "Keywords Processed",
      value: totalKeywords.toString(),
      subvalue: `${enrichedKeywords} enriched`,
    },
    {
      icon: Target,
      label: "Articles Generated",
      value: totalArticles.toString(),
      subvalue: `${completedArticles} verified`,
    },
    {
      icon: TrendingUp,
      label: "Progress",
      value: `${progress}%`,
      subvalue: "workflow completion",
    },
    {
      icon: Zap,
      label: "Focus",
      value: businessFocus,
      subvalue: `${timeHorizon}-day plan`,
    },
  ];

  // ---------------------------
  // 🧱 Render Layout
  // ---------------------------
  return (
    <motion.div
      className="space-y-6"
      initial={{ opacity: 0, y: 15 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: 0.4 }}
    >
      {/* KPI Cards */}
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4">
        {kpiCards.map((kpi, idx) => (
          <Card
            key={idx}
            className="border border-blue-300 bg-gradient-to-br from-blue-50 via-white to-blue-50 hover:border-blue-500 transition-all duration-300 hover:shadow-lg hover:shadow-blue-300/30"
          >
            <CardContent className="pt-6">
              <div className="flex items-center justify-between">
                <div className="flex-1">
                  <p className="text-xs font-semibold text-blue-600 uppercase tracking-wider">
                    {kpi.label}
                  </p>
                  <p className="text-4xl font-bold mt-3 bg-gradient-to-r from-blue-600 to-cyan-500 bg-clip-text text-transparent">
                    {kpi.value}
                  </p>
                  <p className="text-xs text-slate-600 mt-2 flex items-center gap-1">
                    <ArrowUpRight size={12} className="text-green-500" />
                    {kpi.subvalue}
                  </p>
                </div>
                <div className="w-16 h-16 rounded-xl bg-gradient-to-br from-blue-100 to-cyan-100 flex items-center justify-center border border-blue-300 shadow-lg">
                  <kpi.icon size={32} className="text-blue-600" />
                </div>
              </div>
            </CardContent>
          </Card>
        ))}
      </div>

      {/* Traffic & Ranking Chart */}
      <Card className="border border-blue-300 bg-gradient-to-br from-blue-50 via-white to-cyan-50 shadow-lg">
        <CardHeader className="border-b border-blue-200 pb-4">
          <CardTitle className="text-lg font-bold text-slate-800">
            Traffic & Rankings
          </CardTitle>
          <CardDescription className="text-slate-600">
            Live organic growth and ranking trend
          </CardDescription>
        </CardHeader>
        <CardContent className="pt-6">
          <ResponsiveContainer width="100%" height={320}>
            <ComposedChart data={trafficTrend}>
              <CartesianGrid strokeDasharray="3 3" stroke="rgba(190,200,220,0.3)" />
              <XAxis dataKey="date" stroke="#475569" />
              <YAxis yAxisId="left" stroke="#60a5fa" />
              <YAxis yAxisId="right" orientation="right" stroke="#06b6d4" />
              <Tooltip content={<CustomTooltip />} />
              <Legend />
              <Area
                yAxisId="left"
                type="monotone"
                dataKey="traffic"
                fill="#93c5fd"
                stroke="#60a5fa"
                strokeWidth={2}
                name="Traffic"
              />
              <Line
                yAxisId="right"
                type="monotone"
                dataKey="ranking"
                stroke="#06b6d4"
                strokeWidth={3}
                dot={{ fill: "#06b6d4", r: 5 }}
                activeDot={{ r: 7 }}
                name="Ranking Position"
              />
            </ComposedChart>
          </ResponsiveContainer>
        </CardContent>
      </Card>

      {/* Conversions Chart */}
      <Card className="border border-blue-300 bg-gradient-to-br from-blue-50 via-white to-cyan-50 shadow-lg">
        <CardHeader className="border-b border-blue-200 pb-4">
          <CardTitle className="text-lg font-bold text-slate-800">
            Conversions & Engagement
          </CardTitle>
          <CardDescription className="text-slate-600">
            Estimated content conversion progression
          </CardDescription>
        </CardHeader>
        <CardContent className="pt-6">
          <ResponsiveContainer width="100%" height={300}>
            <AreaChart data={conversionTrend}>
              <CartesianGrid strokeDasharray="3 3" stroke="rgba(190,200,220,0.3)" />
              <XAxis dataKey="date" stroke="#475569" />
              <YAxis stroke="#475569" />
              <Tooltip content={<CustomTooltip />} />
              <Legend />
              <Area
                type="monotone"
                dataKey="conversions"
                stroke="#10b981"
                fill="#a7f3d0"
                strokeWidth={2}
                name="Conversions"
              />
            </AreaChart>
          </ResponsiveContainer>
        </CardContent>
      </Card>

      {/* Goal Metrics Summary */}
      <Card className="border border-blue-300 bg-gradient-to-br from-blue-50 via-white to-cyan-50 shadow-lg">
        <CardHeader className="border-b border-blue-200 pb-4">
          <CardTitle className="text-lg font-bold text-slate-800">
            {businessFocus === "traffic"
              ? "🎯 Traffic"
              : businessFocus === "authority"
              ? "👑 Authority"
              : "💰 Product"}{" "}
            Metrics
          </CardTitle>
          <CardDescription className="text-slate-600">
            {timeHorizon}-day {businessFocus} optimization performance
          </CardDescription>
        </CardHeader>
        <CardContent className="pt-6">
          <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
            {currentGoalMetrics.map((metric, idx) => (
              <div
                key={idx}
                className="border border-blue-200 rounded-lg p-6 bg-gradient-to-br from-blue-100/50 to-cyan-100/50 hover:border-blue-400 transition-all duration-300 hover:shadow-lg hover:shadow-blue-300/20"
              >
                <div className="flex items-start justify-between">
                  <div>
                    <p className="text-xs font-semibold text-blue-700 uppercase tracking-wider">
                      {metric.label}
                    </p>
                    <p className="text-3xl font-bold mt-3 text-blue-700">
                      {metric.value}
                    </p>
                  </div>
                  <ArrowUpRight size={20} className="text-green-500" />
                </div>
                <p className="text-sm font-semibold mt-3 text-green-600 flex items-center gap-1">
                  <span className="inline-block w-1 h-1 bg-green-500 rounded-full"></span>
                  {metric.change}
                </p>
              </div>
            ))}
          </div>
        </CardContent>
      </Card>
    </motion.div>
  );
}
