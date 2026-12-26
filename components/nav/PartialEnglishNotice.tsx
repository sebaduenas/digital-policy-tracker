"use client";

import { useLocale } from "@/lib/i18n";

/** Avisa que la versión en inglés no cubre el contenido de las fichas. */
export function PartialEnglishNotice() {
  const { locale, t } = useLocale();
  if (locale !== "en") return null;
  return (
    <div lang="en" className="border-b border-border bg-bg-mint">
      <p className="container-app py-2 text-xs text-fg">
        {t("locale.partial")}
      </p>
    </div>
  );
}
