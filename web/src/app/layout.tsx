import type { Metadata } from "next";
import { Inter, JetBrains_Mono, Manrope } from "next/font/google";
import "./globals.css";

// Mongolian uses Cyrillic letters (incl. Ө, Ү), so load the Cyrillic subsets.
const inter = Inter({ variable: "--font-inter", subsets: ["latin", "cyrillic", "cyrillic-ext"] });
// Headings.
const manrope = Manrope({ variable: "--font-manrope", subsets: ["latin", "cyrillic", "cyrillic-ext"] });
// Code in chat answers.
const mono = JetBrains_Mono({ variable: "--font-mono-code", subsets: ["latin", "cyrillic"] });

export const metadata: Metadata = {
  title: "AI Сургалтын Туслах",
  description:
    "Багшийн материалд суурилсан AI сургалтын туслах: оюутанд эх сурвалжтай хариулт, багшид хичээл бэлдэх хэрэгсэл.",
};

export default function RootLayout({ children }: LayoutProps<"/">) {
  return (
    <html
      lang="mn"
      className={`${inter.variable} ${manrope.variable} ${mono.variable} h-full antialiased`}
    >
      <body className="flex min-h-full flex-col font-sans">{children}</body>
    </html>
  );
}
