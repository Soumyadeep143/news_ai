import type { Metadata } from "next";
import "@/globals.css";

export const metadata: Metadata = {
  title: "AI News Dashboard - Curated AI & ML News",
  description: "Real-time curated AI and machine learning news aggregation platform with advanced filtering and insights",
  keywords: "AI, machine learning, news, aggregator, LLM, deep learning",
};

export default function RootLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  return (
    <html lang="en">
      <head>
        <meta name="viewport" content="width=device-width, initial-scale=1" />
        <meta name="theme-color" content="#2563eb" media="(prefers-color-scheme: light)" />
        <meta name="theme-color" content="#1e293b" media="(prefers-color-scheme: dark)" />
      </head>
      <body className="bg-slate-50 antialiased">
        <div className="min-h-screen">
          {children}
        </div>
      </body>
    </html>
  );
}
