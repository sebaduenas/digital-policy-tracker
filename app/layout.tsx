import type { Metadata, Viewport } from "next";
import { Inter, JetBrains_Mono } from "next/font/google";
import "./globals.css";
import { AppShell } from "@/components/AppShell";
import { Analytics } from "@/components/Analytics";

const inter = Inter({
  subsets: ["latin"],
  variable: "--font-sans",
  display: "swap",
  weight: ["400", "500", "600", "700", "800"],
});

const mono = JetBrains_Mono({
  subsets: ["latin"],
  variable: "--font-mono",
  display: "swap",
});

export const metadata: Metadata = {
  metadataBase: new URL(
    process.env.NEXT_PUBLIC_SITE_URL || "https://policytracker.lat",
  ),
  title: {
    default: "Digital Policy Tracker LATAM",
    template: "%s · Digital Policy Tracker LATAM",
  },
  description:
    "Mapa interactivo y curado de la regulación de nuevas tecnologías en América Latina: IA, datos personales, ciberseguridad, plataformas, fintech y más.",
  keywords: [
    "regulación tecnológica",
    "LATAM",
    "inteligencia artificial",
    "protección de datos",
    "ciberseguridad",
    "policy tracker",
    "América Latina",
  ],
  authors: [{ name: "Policy Tracker LATAM" }],
  openGraph: {
    type: "website",
    locale: "es_CL",
    title: "Digital Policy Tracker LATAM",
    description:
      "Mapa de la regulación tecnológica en América Latina.",
    siteName: "Digital Policy Tracker LATAM",
  },
  twitter: {
    card: "summary_large_image",
  },
  alternates: {
    types: {
      "application/rss+xml": [
        { url: "/novedades/rss.xml", title: "Policy Tracker LATAM · Novedades" },
      ],
    },
  },
  robots: { index: true, follow: true },
};

export const viewport: Viewport = {
  themeColor: "#FFFFFF",
};

export default function RootLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  return (
    <html lang="es" className={`${inter.variable} ${mono.variable}`}>
      <body>
        <AppShell>{children}</AppShell>
        <Analytics />
      </body>
    </html>
  );
}
