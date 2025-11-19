"use client"

import { useEffect, useState } from "react"
import { useRouter } from "next/navigation"
import { Button } from "@/components/ui/button"
import { Input } from "@/components/ui/input"
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card"
import { Label } from "@/components/ui/label"
import { Textarea } from "@/components/ui/textarea"
import { ArrowLeft, User, Settings, Lock, Bell } from "lucide-react"
import Link from "next/link"

export default function ProfilePage() {
  const router = useRouter()
  const [user, setUser] = useState<any>(null)
  const [config, setConfig] = useState<any>(null)
  const [activeTab, setActiveTab] = useState("profile")
  const [formData, setFormData] = useState({
    name: "",
    email: "",
    company: "",
    bio: "",
  })

  useEffect(() => {
    const userData = localStorage.getItem("user")
    const configData = localStorage.getItem("seoConfig")

    if (!userData) {
      router.push("/login")
      return
    }

    setUser(JSON.parse(userData))
    if (configData) setConfig(JSON.parse(configData))

    const parsedUser = JSON.parse(userData)
    setFormData({
      name: parsedUser.name || "",
      email: parsedUser.email || "",
      company: parsedUser.company || "",
      bio: parsedUser.bio || "",
    })
  }, [router])

  const handleInputChange = (e: any) => {
    const { name, value } = e.target
    setFormData((prev) => ({ ...prev, [name]: value }))
  }

  const handleSave = () => {
    const updatedUser = { ...user, ...formData }
    localStorage.setItem("user", JSON.stringify(updatedUser))
    setUser(updatedUser)
    alert("Profile updated successfully!")
  }

  if (!user) return null

  return (
    <div className="min-h-screen bg-background">
      <header className="border-b border-border/30 bg-gradient-to-r from-background via-primary/5 to-background backdrop-blur-2xl sticky top-0 z-40">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-6 flex justify-between items-center">
          <Link href="/dashboard" className="flex items-center gap-2 text-primary hover:text-primary/80 transition">
            <ArrowLeft size={20} />
            Back to Dashboard
          </Link>
          <h1 className="text-2xl font-bold text-foreground">Profile Settings</h1>
          <div className="w-20" />
        </div>
      </header>

      <main className="max-w-4xl mx-auto px-4 sm:px-6 lg:px-8 py-8">
        <div className="grid grid-cols-1 md:grid-cols-4 gap-6">
          {/* Sidebar Navigation */}
          <div className="md:col-span-1">
            <div className="space-y-2">
              {[
                { id: "profile", label: "Profile", icon: User },
                { id: "settings", label: "Settings", icon: Settings },
                { id: "notifications", label: "Notifications", icon: Bell },
                { id: "security", label: "Security", icon: Lock },
              ].map((tab) => (
                <button
                  key={tab.id}
                  onClick={() => setActiveTab(tab.id)}
                  className={`w-full flex items-center gap-3 px-4 py-3 rounded-lg transition-colors text-left ${
                    activeTab === tab.id ? "bg-primary text-white" : "hover:bg-accent text-foreground"
                  }`}
                >
                  <tab.icon size={18} />
                  <span className="font-medium">{tab.label}</span>
                </button>
              ))}
            </div>
          </div>

          {/* Content */}
          <div className="md:col-span-3 space-y-6">
            {/* Profile Tab */}
            {activeTab === "profile" && (
              <Card className="border-border/40 bg-card/50">
                <CardHeader>
                  <CardTitle>Personal Information</CardTitle>
                  <CardDescription>Update your profile details</CardDescription>
                </CardHeader>
                <CardContent className="space-y-6">
                  <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                    <div className="space-y-2">
                      <Label htmlFor="name">Full Name</Label>
                      <Input
                        id="name"
                        name="name"
                        value={formData.name}
                        onChange={handleInputChange}
                        placeholder="John Doe"
                      />
                    </div>
                    <div className="space-y-2">
                      <Label htmlFor="email">Email</Label>
                      <Input
                        id="email"
                        name="email"
                        type="email"
                        value={formData.email}
                        onChange={handleInputChange}
                        placeholder="john@example.com"
                      />
                    </div>
                  </div>
                  <div className="space-y-2">
                    <Label htmlFor="company">Company</Label>
                    <Input
                      id="company"
                      name="company"
                      value={formData.company}
                      onChange={handleInputChange}
                      placeholder="Your Company"
                    />
                  </div>
                  <div className="space-y-2">
                    <Label htmlFor="bio">Bio</Label>
                    <Textarea
                      id="bio"
                      name="bio"
                      value={formData.bio}
                      onChange={handleInputChange}
                      placeholder="Tell us about yourself..."
                      rows={4}
                    />
                  </div>
                  <Button onClick={handleSave} className="w-full bg-gradient-to-r from-primary to-accent">
                    Save Changes
                  </Button>
                </CardContent>
              </Card>
            )}

            {/* Settings Tab */}
            {activeTab === "settings" && (
              <Card className="border-border/40 bg-card/50">
                <CardHeader>
                  <CardTitle>SEO Configuration</CardTitle>
                  <CardDescription>Your current optimization settings</CardDescription>
                </CardHeader>
                <CardContent className="space-y-4">
                  {config && (
                    <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
                      <div className="p-4 border border-border/40 rounded-lg">
                        <p className="text-sm text-muted-foreground">Business Focus</p>
                        <p className="text-lg font-semibold text-primary capitalize mt-1">{config.primaryGoal}</p>
                      </div>
                      <div className="p-4 border border-border/40 rounded-lg">
                        <p className="text-sm text-muted-foreground">Publishing Frequency</p>
                        <p className="text-lg font-semibold text-primary capitalize mt-1">
                          {config.publishingFrequency}
                        </p>
                      </div>
                      <div className="p-4 border border-border/40 rounded-lg">
                        <p className="text-sm text-muted-foreground">Time Horizon</p>
                        <p className="text-lg font-semibold text-primary mt-1">{config.timeHorizon} days</p>
                      </div>
                      <div className="p-4 border border-border/40 rounded-lg">
                        <p className="text-sm text-muted-foreground">Keywords</p>
                        <p className="text-lg font-semibold text-primary mt-1">
                          {config.keywords?.split(",").length || 0} keywords
                        </p>
                      </div>
                    </div>
                  )}
                  <Link href="/onboarding">
                    <Button variant="outline" className="w-full bg-transparent">
                      Reconfigure Settings
                    </Button>
                  </Link>
                </CardContent>
              </Card>
            )}

            {/* Notifications Tab */}
            {activeTab === "notifications" && (
              <Card className="border-border/40 bg-card/50">
                <CardHeader>
                  <CardTitle>Notification Preferences</CardTitle>
                  <CardDescription>Manage how you receive updates</CardDescription>
                </CardHeader>
                <CardContent className="space-y-4">
                  {[
                    { label: "New Article Published", desc: "Get notified when new articles are published" },
                    { label: "Ranking Updates", desc: "Daily ranking position changes" },
                    { label: "Traffic Milestones", desc: "Significant traffic changes" },
                    { label: "Weekly Reports", desc: "Get weekly SEO performance reports" },
                  ].map((notif, idx) => (
                    <div key={idx} className="flex items-center justify-between p-4 border border-border/40 rounded-lg">
                      <div>
                        <p className="font-medium">{notif.label}</p>
                        <p className="text-sm text-muted-foreground">{notif.desc}</p>
                      </div>
                      <input type="checkbox" defaultChecked className="w-5 h-5 cursor-pointer" />
                    </div>
                  ))}
                </CardContent>
              </Card>
            )}

            {/* Security Tab */}
            {activeTab === "security" && (
              <Card className="border-border/40 bg-card/50">
                <CardHeader>
                  <CardTitle>Security & Privacy</CardTitle>
                  <CardDescription>Manage your account security</CardDescription>
                </CardHeader>
                <CardContent className="space-y-4">
                  <div className="space-y-2">
                    <Label htmlFor="password">Change Password</Label>
                    <Input id="password" type="password" placeholder="••••••••" />
                  </div>
                  <div className="space-y-2">
                    <Label htmlFor="confirmPassword">Confirm Password</Label>
                    <Input id="confirmPassword" type="password" placeholder="••••••••" />
                  </div>
                  <Button className="w-full bg-gradient-to-r from-primary to-accent">Update Password</Button>
                  <div className="pt-4 border-t border-border/40">
                    <h3 className="font-semibold mb-3">Two-Factor Authentication</h3>
                    <Button variant="outline" className="w-full bg-transparent">
                      Enable 2FA
                    </Button>
                  </div>
                </CardContent>
              </Card>
            )}
          </div>
        </div>
      </main>
    </div>
  )
}
