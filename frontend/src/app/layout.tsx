import type { Metadata } from "next";
import { Inter } from "next/font/google";
import "./globals.css";

const inter = Inter({ subsets: ["latin"], variable: "--font-sans" });

export const metadata: Metadata = {
  title: "ContextCrunch — File to Token-Optimised Markdown",
  description:
    "Convert PDFs, Word docs, spreadsheets, images, and code into context-dense Markdown optimised for LLM chat interfaces.",
  keywords: ["markdown", "LLM", "token optimization", "PDF", "AI tools"],
};

export default function RootLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  return (
    <html lang="en" suppressHydrationWarning>
      <body className={`${inter.variable} font-sans`}>{children}</body>
    </html>
  );
}
