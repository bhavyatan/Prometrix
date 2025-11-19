"use client"

import { useState } from "react"
import { useRouter } from "next/navigation"
import { Button } from "@/components/ui/button"
import { Input } from "@/components/ui/input"
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card"
import { RadioGroup, RadioGroupItem } from "@/components/ui/radio-group"
import { Label } from "@/components/ui/label"
import { Sparkles, ArrowRight, ArrowLeft } from "lucide-react"

export default function OnboardingPage() {
  const router = useRouter()
  const [step, setStep] = useState(1)
  const [formData, setFormData] = useState({
    businessType: "",
    targetAudience: "",
    primaryGoal: "traffic",
    keywords: "",
    publishingFrequency: "weekly",
    timeHorizon: "30",
  })

  const handleChange = (field: string, value: string) => {
    setFormData((prev) => ({ ...prev, [field]: value }))
  }

  const handleNext = () => {
    if (step < 4) {
      setStep(step + 1)
    }
  }

  const handlePrevious = () => {
    if (step > 1) {
      setStep(step - 1)
    }
  }

  const handleFinish = () => {
    localStorage.setItem("seoConfig", JSON.stringify(formData))
    router.push("/dashboard")
  }

  return (
    <div className="min-h-screen flex items-center justify-center bg-gradient-to-br from-background via-primary/5 to-background p-4 relative overflow-hidden">
      {/* Background decorations */}
      <div className="absolute -top-40 -right-40 w-80 h-80 bg-primary/10 rounded-full blur-3xl" />
      <div className="absolute -bottom-40 -left-40 w-80 h-80 bg-accent/5 rounded-full blur-3xl" />

      <Card className="w-full max-w-2xl border-border/30 shadow-2xl relative z-10">
        <CardHeader className="space-y-2 text-center pb-2">
          <div className="flex justify-center mb-4">
            <div className="w-12 h-12 bg-gradient-to-br from-primary to-accent rounded-lg flex items-center justify-center shadow-lg">
              <Sparkles size={24} className="text-white" />
            </div>
          </div>
          <CardTitle className="text-3xl bg-gradient-to-r from-primary to-accent bg-clip-text text-transparent">
            Setup Your SEO Strategy
          </CardTitle>
          <CardDescription className="text-base">Step {step} of 4: Configure your preferences</CardDescription>

          {/* Progress bar */}
          <div className="flex gap-2 justify-center mt-4">
            {[1, 2, 3, 4].map((i) => (
              <div
                key={i}
                className={`h-2 flex-1 rounded-full transition-all ${
                  i <= step ? "bg-gradient-to-r from-primary to-accent" : "bg-border/30"
                }`}
              />
            ))}
          </div>
        </CardHeader>
        <CardContent className="space-y-6">
          {/* Step 1: Business Focus */}
          {step === 1 && (
            <div className="space-y-6 animate-in fade-in">
              <div className="space-y-3">
                <Label className="text-base font-semibold">What's your business focus?</Label>
                <RadioGroup value={formData.primaryGoal} onValueChange={(value) => handleChange("primaryGoal", value)}>
                  {[
                    {
                      value: "traffic",
                      label: "Traffic Growth",
                      desc: "Increase organic visitors - Focus on high-volume keywords",
                    },
                    {
                      value: "authority",
                      label: "Authority Building",
                      desc: "Establish expertise - Target industry-leading topics",
                    },
                    {
                      value: "product",
                      label: "Product Sales",
                      desc: "Drive conversions - Focus on commercial keywords",
                    },
                  ].map((option) => (
                    <div
                      key={option.value}
                      className={`flex items-start space-x-3 p-4 border-2 rounded-lg cursor-pointer transition-all ${
                        formData.primaryGoal === option.value
                          ? "border-primary bg-primary/5 shadow-md"
                          : "border-border/30 hover:border-primary/50 hover:bg-white/30"
                      }`}
                    >
                      <RadioGroupItem value={option.value} id={option.value} className="mt-1" />
                      <Label htmlFor={option.value} className="cursor-pointer flex-1">
                        <div className="font-semibold text-foreground">{option.label}</div>
                        <div className="text-sm text-muted-foreground mt-1">{option.desc}</div>
                      </Label>
                    </div>
                  ))}
                </RadioGroup>
              </div>

              <div className="space-y-2">
                <Label htmlFor="audience" className="font-medium">
                  Target Audience (Optional)
                </Label>
                <Input
                  id="audience"
                  placeholder="e.g., Small business owners, E-commerce merchants"
                  value={formData.targetAudience}
                  onChange={(e) => handleChange("targetAudience", e.target.value)}
                  className="border-border/30 bg-white/50 h-11"
                />
              </div>
            </div>
          )}

          {/* Step 2: Keywords */}
          {step === 2 && (
            <div className="space-y-6 animate-in fade-in">
              <div className="space-y-2">
                <Label htmlFor="keywords" className="font-semibold text-base">
                  Target Keywords
                </Label>
                <Input
                  id="keywords"
                  placeholder="Enter keywords separated by commas"
                  value={formData.keywords}
                  onChange={(e) => handleChange("keywords", e.target.value)}
                  className="border-border/30 bg-white/50 h-11 min-h-20"
                />
                <p className="text-sm text-muted-foreground">
                  e.g., SEO tips, content marketing, digital marketing strategy
                </p>
              </div>
            </div>
          )}

          {/* Step 3: Publishing Frequency */}
          {step === 3 && (
            <div className="space-y-6 animate-in fade-in">
              <div className="space-y-3">
                <Label className="text-base font-semibold">Publishing Frequency</Label>
                <RadioGroup
                  value={formData.publishingFrequency}
                  onValueChange={(value) => handleChange("publishingFrequency", value)}
                >
                  {[
                    { value: "daily", label: "Daily", desc: "Publish content every day for consistent visibility" },
                    { value: "weekly", label: "Weekly", desc: "Publish one article per week for steady growth" },
                    { value: "monthly", label: "Monthly", desc: "One in-depth article per month" },
                  ].map((option) => (
                    <div
                      key={option.value}
                      className={`flex items-start space-x-3 p-4 border-2 rounded-lg cursor-pointer transition-all ${
                        formData.publishingFrequency === option.value
                          ? "border-accent bg-accent/5 shadow-md"
                          : "border-border/30 hover:border-accent/50 hover:bg-white/30"
                      }`}
                    >
                      <RadioGroupItem value={option.value} id={`freq-${option.value}`} className="mt-1" />
                      <Label htmlFor={`freq-${option.value}`} className="cursor-pointer flex-1">
                        <div className="font-semibold text-foreground capitalize">{option.label}</div>
                        <div className="text-sm text-muted-foreground mt-1">{option.desc}</div>
                      </Label>
                    </div>
                  ))}
                </RadioGroup>
              </div>
            </div>
          )}

          {/* Step 4: Campaign Duration */}
          {step === 4 && (
            <div className="space-y-6 animate-in fade-in">
              <div className="space-y-3">
                <Label className="text-base font-semibold">Campaign Duration</Label>
                <RadioGroup value={formData.timeHorizon} onValueChange={(value) => handleChange("timeHorizon", value)}>
                  {[
                    { value: "30", label: "30 Days", desc: "Quick wins and testing strategies" },
                    { value: "60", label: "60 Days", desc: "Build momentum and establish presence" },
                    { value: "90", label: "90 Days", desc: "Comprehensive growth and authority building" },
                  ].map((option) => (
                    <div
                      key={option.value}
                      className={`flex items-start space-x-3 p-4 border-2 rounded-lg cursor-pointer transition-all ${
                        formData.timeHorizon === option.value
                          ? "border-primary bg-primary/5 shadow-md"
                          : "border-border/30 hover:border-primary/50 hover:bg-white/30"
                      }`}
                    >
                      <RadioGroupItem value={option.value} id={`time-${option.value}`} className="mt-1" />
                      <Label htmlFor={`time-${option.value}`} className="cursor-pointer flex-1">
                        <div className="font-semibold text-foreground">{option.label}</div>
                        <div className="text-sm text-muted-foreground mt-1">{option.desc}</div>
                      </Label>
                    </div>
                  ))}
                </RadioGroup>
              </div>

              {/* Summary */}
              <div className="bg-gradient-to-br from-primary/5 to-accent/5 p-4 rounded-lg border border-primary/20">
                <h3 className="font-semibold mb-3 text-foreground">Your Configuration</h3>
                <div className="space-y-2 text-sm">
                  <div className="flex justify-between items-center">
                    <span className="text-muted-foreground">Focus:</span>
                    <span className="font-medium text-foreground capitalize">{formData.primaryGoal}</span>
                  </div>
                  <div className="flex justify-between items-center">
                    <span className="text-muted-foreground">Keywords:</span>
                    <span className="font-medium text-foreground">{formData.keywords.split(",").length} keywords</span>
                  </div>
                  <div className="flex justify-between items-center">
                    <span className="text-muted-foreground">Frequency:</span>
                    <span className="font-medium text-foreground capitalize">{formData.publishingFrequency}</span>
                  </div>
                  <div className="flex justify-between items-center">
                    <span className="text-muted-foreground">Duration:</span>
                    <span className="font-medium text-foreground">{formData.timeHorizon} days</span>
                  </div>
                </div>
              </div>
            </div>
          )}

          {/* Navigation */}
          <div className="flex gap-3 justify-between pt-6 border-t border-border/20">
            <Button
              variant="outline"
              onClick={handlePrevious}
              disabled={step === 1}
              className="gap-2 border-border/30 bg-transparent"
            >
              <ArrowLeft size={16} /> Previous
            </Button>
            {step < 4 ? (
              <Button
                onClick={handleNext}
                className="gap-2 bg-gradient-to-r from-primary to-accent text-white hover:opacity-90"
              >
                Next <ArrowRight size={16} />
              </Button>
            ) : (
              <Button
                onClick={handleFinish}
                className="gap-2 bg-gradient-to-r from-primary to-accent text-white hover:opacity-90 shadow-lg"
              >
                Start Dashboard <ArrowRight size={16} />
              </Button>
            )}
          </div>
        </CardContent>
      </Card>
    </div>
  )
}
