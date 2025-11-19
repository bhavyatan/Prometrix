"use client"

import { useEffect, useState } from "react"
import { useRouter } from "next/navigation"
import { Button } from "@/components/ui/button"
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs"
import { LogOut, BarChart3, Calendar, FileText, Search, Sparkles, User } from "lucide-react"
import KeywordResearch from "@/components/dashboard/keyword-research"
import ArticleGenerator from "@/components/dashboard/article-generator"
import EditorialCalendar from "@/components/dashboard/editorial-calendar"
import PerformanceTracker from "@/components/dashboard/performance-tracker"
import Link from "next/link"

export default function DashboardPage() {
  const router = useRouter()
  const [user, setUser] = useState<any>(null)
  const [config, setConfig] = useState<any>(null)
  const [activeTab, setActiveTab] = useState("research")

  useEffect(() => {
    const userData = localStorage.getItem("user")
    const configData = localStorage.getItem("seoConfig")

    if (!userData) {
      router.push("/login")
      return
    }

    setUser(JSON.parse(userData))
    if (configData) setConfig(JSON.parse(configData))
  }, [router])

  const handleLogout = () => {
    localStorage.removeItem("user")
    router.push("/")
  }

  if (!user) return null

  return (
    <div className="min-h-screen bg-background">
      <header className="border-b border-border/30 bg-gradient-to-r from-background via-primary/5 to-background backdrop-blur-2xl sticky top-0 z-40">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-6 flex justify-between items-center">
          <div className="flex items-center gap-4">
            <div className="w-11 h-11 bg-gradient-to-br from-primary to-accent rounded-lg flex items-center justify-center shadow-lg">
              <Sparkles size={22} className="text-white" />
            </div>
            <div>
              <h1 className="text-2xl font-bold text-foreground">Dashboard</h1>
              <p className="text-sm text-muted-foreground">Welcome back, {user.name || user.email}</p>
            </div>
          </div>
          <div className="flex items-center gap-3">
            <Link href="/profile">
              <Button variant="outline" size="sm" className="gap-2 hover:bg-primary/10 border-border/30 bg-white/50">
                <User size={16} /> Profile
              </Button>
            </Link>
            <Button
              variant="outline"
              size="sm"
              onClick={handleLogout}
              className="gap-2 hover:bg-primary/10 border-border/30 bg-white/50"
            >
              <LogOut size={16} /> Logout
            </Button>
          </div>
        </div>
      </header>

      <main className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8">
        <Tabs value={activeTab} onValueChange={setActiveTab} className="space-y-6">
          <div className="flex overflow-x-auto">
            <TabsList className="grid grid-cols-4 w-full bg-white/50 border border-border/30 rounded-lg p-1 shadow-sm">
              <TabsTrigger
                value="research"
                className="gap-2 data-[state=active]:bg-gradient-to-r data-[state=active]:from-primary data-[state=active]:to-accent data-[state=active]:text-white data-[state=active]:shadow-md"
              >
                <Search size={18} /> Research
              </TabsTrigger>
              <TabsTrigger
                value="articles"
                className="gap-2 data-[state=active]:bg-gradient-to-r data-[state=active]:from-primary data-[state=active]:to-accent data-[state=active]:text-white data-[state=active]:shadow-md"
              >
                <FileText size={18} /> Articles
              </TabsTrigger>
              <TabsTrigger
                value="calendar"
                className="gap-2 data-[state=active]:bg-gradient-to-r data-[state=active]:from-primary data-[state=active]:to-accent data-[state=active]:text-white data-[state=active]:shadow-md"
              >
                <Calendar size={18} /> Calendar
              </TabsTrigger>
              <TabsTrigger
                value="analytics"
                className="gap-2 data-[state=active]:bg-gradient-to-r data-[state=active]:from-primary data-[state=active]:to-accent data-[state=active]:text-white data-[state=active]:shadow-md"
              >
                <BarChart3 size={18} /> Analytics
              </TabsTrigger>
            </TabsList>
          </div>

          <div className="space-y-6">
            <TabsContent value="research" className="space-y-6">
              <KeywordResearch  />
            </TabsContent>

            <TabsContent value="articles" className="space-y-6">
              <ArticleGenerator  />
            </TabsContent>

            <TabsContent value="calendar" className="space-y-6">
              <EditorialCalendar  />
            </TabsContent>

            <TabsContent value="analytics" className="space-y-6">
              <PerformanceTracker />
            </TabsContent>
          </div>
        </Tabs>
      </main>
    </div>
  );
}
