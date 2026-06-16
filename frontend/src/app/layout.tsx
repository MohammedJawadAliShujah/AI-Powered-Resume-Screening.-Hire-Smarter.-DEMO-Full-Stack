import type { Metadata } from "next";
import { Inter } from "next/font/google";
import Providers from "./providers";
import "./globals.css";

const inter = Inter({
  subsets: ["latin"],
  variable: "--font-inter",
});

export const metadata: Metadata = {
  title: "ResumeAI - Production-Grade AI Resume Screening System",
  description: "Automate resume parsing, semantic matching, and applicant ranking with advanced AI analytics.",
  openGraph: {
    title: "ResumeAI - Production-Grade AI Resume Screening System",
    description: "Automate resume parsing, semantic matching, and applicant ranking with advanced AI analytics.",
    type: "website",
  },
};

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html lang="en" className={`${inter.variable} h-full antialiased dark`}>
      <head>
        <meta name="theme-color" content="#0a0a0f" />
      </head>
      <body className="min-h-full flex flex-col font-sans bg-[#0a0a0f] text-[#e2e8f0]">
        <Providers>{children}</Providers>
      </body>
    </html>
  );
}
