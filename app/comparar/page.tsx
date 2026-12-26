import type { Metadata } from "next";
import Link from "next/link";
import { Suspense } from "react";
import { ArrowRight } from "lucide-react";
import { CompareClient } from "@/components/compare/CompareClient";

export const metadata: Metadata = {
  title: "Comparador",
  description:
    "Compara hasta 4 regulaciones tecnológicas LATAM lado a lado con secciones equivalentes alineadas.",
};

export default function ComparePage() {
  return (
    <div className="container py-8">
      <header className="mb-6">
        <h1 className="font-display text-3xl sm:text-4xl font-semibold tracking-tight">
          Comparador
        </h1>
        <p className="mt-2 text-fg-muted max-w-2xl">
          Visualiza hasta cuatro regulaciones lado a lado. Comparte el resultado
          con el enlace de la página.
        </p>
      </header>
      <Link
        href="/comparar/pdp"
        className="mb-8 flex items-center justify-between gap-4 rounded-lg bg-bg-mint p-4 text-fg transition-colors hover:text-accent sm:p-5"
      >
        <span>
          <span className="block font-semibold">Comparar 20 países por pregunta</span>
          <span className="mt-0.5 block text-sm text-fg-muted">
            Protección de datos: multa máxima, plazo para avisar una brecha, autoridad y
            nueve preguntas más, con su artículo.
          </span>
        </span>
        <ArrowRight className="h-5 w-5 shrink-0" aria-hidden />
      </Link>
      <Suspense fallback={<div className="text-sm text-fg-muted">Cargando…</div>}>
        <CompareClient />
      </Suspense>
    </div>
  );
}
