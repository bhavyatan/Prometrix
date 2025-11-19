import type { Metadata } from "next";
import "./globals.css";
import { WorkflowProvider } from "@/providers/workflow-provider";

// (Optional) – include global fonts, theme, etc., if you already have those imports

export const metadata: Metadata = {
  title: "SEO Agent Dashboard",
  description: "AI-powered SEO Content Workflow System",
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en">
      <body>
        {/* 🧠 Wrap entire app inside WorkflowProvider */}
        <WorkflowProvider>
          {children}
        </WorkflowProvider>
      </body>
    </html>
  );
}
