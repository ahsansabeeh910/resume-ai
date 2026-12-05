import type { Metadata } from "next";
import "./globals.css";
import Navbar from "@/components/Navbar";

export const metadata: Metadata = {
  title: "Resume Analyzer & AI Career Chatbot",
  description: "NLP-powered resume analysis with AI career guidance. Upload your resume, get skill recommendations, match against job descriptions, and chat with an AI career advisor.",
};

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html lang="en" suppressHydrationWarning>
      <body suppressHydrationWarning>
        <Navbar />
        <main className="page-container">
          {children}
        </main>
      </body>
    </html>
  );
}
