"use client"

import Link from "next/link"
import { Button } from "@/components/ui/button"
import { ArrowRight, Zap, TrendingUp, Brain, BarChart3, Sparkles } from "lucide-react"

export default function HomePage() {
  return (
    <div className="min-h-screen bg-background">
      {/* Navigation */}
      <nav className="border-b border-border/30 bg-background/50 backdrop-blur-2xl sticky top-0 z-40">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-4 flex justify-between items-center">
          <div className="flex items-center gap-3">
            <div className="w-9 h-9 bg-gradient-to-br from-primary via-accent to-primary rounded-lg flex items-center justify-center shadow-lg">
              <Sparkles size={20} className="text-white" />
            </div>
            <div className="text-2xl font-bold bg-gradient-to-r from-primary to-accent bg-clip-text text-transparent">
              SEO Agent
            </div>
          </div>
          <div className="flex gap-2">
            <Link href="/login">
              <Button variant="ghost" className="hover:bg-primary/10 text-foreground">
                Login
              </Button>
            </Link>
            <Link href="/signup">
              <Button className="bg-gradient-to-r from-primary to-accent hover:opacity-90 text-white shadow-lg shadow-primary/30">
                Get Started <ArrowRight size={16} />
              </Button>
            </Link>
          </div>
        </div>
      </nav>

      {/* Hero Section with enhanced visuals */}
      <section className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-24 sm:py-32 relative overflow-hidden">
        <div className="absolute -top-40 -right-40 w-80 h-80 bg-primary/10 rounded-full blur-3xl" />
        <div className="absolute top-1/2 -left-60 w-96 h-96 bg-accent/5 rounded-full blur-3xl" />

        <div className="text-center space-y-8 relative z-10">
          <div className="space-y-4">
            <div className="inline-block">
              <div className="px-4 py-2 rounded-full bg-primary/10 border border-primary/30 text-sm font-medium text-primary">
                ✨ Intelligent SEO Optimization
              </div>
            </div>
            <h1 className="text-5xl sm:text-7xl font-bold text-balance leading-tight text-foreground">
              AI-Powered{" "}
              <span className="bg-gradient-to-r from-primary via-accent to-primary bg-clip-text text-transparent">
                SEO Growth
              </span>
            </h1>
          </div>
          <p className="text-lg sm:text-xl text-muted-foreground max-w-3xl mx-auto text-balance leading-relaxed">
            Automate keyword research, generate SEO-optimized content, plan your editorial calendar, and track
            performance—all with intelligent AI guidance tailored to your business goals.
          </p>
          <div className="flex gap-4 justify-center flex-wrap">
            <Link href="/signup">
              <Button
                size="lg"
                className="gap-2 bg-gradient-to-r from-primary to-accent hover:opacity-90 text-white px-8 shadow-lg shadow-primary/20"
              >
                Start Free Trial <ArrowRight size={20} />
              </Button>
            </Link>
            <Button
              size="lg"
              variant="outline"
              className="gap-2 px-8 border-primary/30 hover:bg-primary/5 bg-transparent"
            >
              Watch Demo
            </Button>
          </div>
        </div>
      </section>

      {/* Features Section */}
      <section className="border-y border-border/30 py-20 sm:py-28 bg-gradient-to-b from-background to-primary/5">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
          <div className="text-center mb-16 space-y-4">
            <h2 className="text-3xl sm:text-4xl font-bold">Powerful Features for SEO Success</h2>
            <p className="text-muted-foreground text-lg max-w-2xl mx-auto">
              Everything you need to optimize, create, and scale your organic reach
            </p>
          </div>
          <div className="grid md:grid-cols-2 lg:grid-cols-4 gap-6">
            {[
              {
                icon: Brain,
                title: "Smart Keyword Research",
                description: "AI-powered keyword discovery with search volume, difficulty, and opportunity analysis",
              },
              {
                icon: Zap,
                title: "Content Generation",
                description: "Generate SEO-optimized articles tailored to your target audience and goals",
              },
              {
                icon: BarChart3,
                title: "Editorial Calendar",
                description: "Plan and schedule content with intelligent recommendations based on your strategy",
              },
              {
                icon: TrendingUp,
                title: "Performance Tracking",
                description: "Real-time analytics showing rankings, traffic, and optimization impact",
              },
            ].map((feature, idx) => (
              <div
                key={idx}
                className="p-6 rounded-xl border border-border/30 bg-white/50 hover:bg-card hover:border-primary/30 hover:shadow-lg transition-all duration-300 space-y-4 group"
              >
                <div className="w-12 h-12 bg-gradient-to-br from-primary/20 to-accent/20 rounded-lg flex items-center justify-center group-hover:from-primary/30 group-hover:to-accent/30 transition-all">
                  <feature.icon className="w-6 h-6 text-primary" />
                </div>
                <div>
                  <h3 className="text-lg font-semibold text-foreground">{feature.title}</h3>
                  <p className="text-sm text-muted-foreground mt-2 leading-relaxed">{feature.description}</p>
                </div>
              </div>
            ))}
          </div>
        </div>
      </section>

      {/* Stats Section */}
      <section className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-20 sm:py-28">
        <div className="grid md:grid-cols-3 gap-8">
          {[
            { value: "10K+", label: "Active Users" },
            { value: "500K+", label: "Articles Generated" },
            { value: "35%", label: "Avg. Traffic Growth" },
          ].map((stat, idx) => (
            <div
              key={idx}
              className="text-center space-y-2 p-8 rounded-xl border border-border/20 hover:border-primary/30 bg-gradient-to-br from-white/50 to-primary/5 transition-all"
            >
              <p className="text-4xl sm:text-5xl font-bold bg-gradient-to-r from-primary to-accent bg-clip-text text-transparent">
                {stat.value}
              </p>
              <p className="text-muted-foreground text-lg">{stat.label}</p>
            </div>
          ))}
        </div>
      </section>

      {/* CTA Section */}
      <section className="max-w-4xl mx-auto px-4 sm:px-6 lg:px-8 py-20 sm:py-28">
        <div className="bg-gradient-to-r from-primary/90 to-accent/90 rounded-2xl p-12 sm:p-16 text-center space-y-6 border border-primary/30 shadow-2xl shadow-primary/20">
          <h2 className="text-3xl sm:text-4xl font-bold text-white">Ready to Transform Your SEO Strategy?</h2>
          <p className="text-lg text-white/90 max-w-2xl mx-auto leading-relaxed">
            Join thousands of marketers using SEO Agent to achieve higher rankings and drive organic growth.
          </p>
          <Link href="/signup">
            <Button size="lg" className="gap-2 px-8 bg-white text-primary hover:bg-white/90 shadow-lg">
              Get Started Now <ArrowRight size={20} />
            </Button>
          </Link>
        </div>
      </section>

      {/* Footer */}
      <footer className="border-t border-border/30 bg-background/50 py-12 mt-20">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 text-center space-y-4">
          <p className="text-sm text-muted-foreground">&copy; 2025 SEO Agent. All rights reserved.</p>
          <div className="flex gap-6 justify-center text-sm text-muted-foreground">
            <a href="#" className="hover:text-primary transition-colors">
              Privacy
            </a>
            <a href="#" className="hover:text-primary transition-colors">
              Terms
            </a>
            <a href="#" className="hover:text-primary transition-colors">
              Contact
            </a>
          </div>
        </div>
      </footer>
    </div>
  )
}
