"use client";

import { useLocale, type MessageKey } from "@/lib/i18n";

/** Texto traducible dentro de componentes de servidor. */
export function T({ k }: { k: MessageKey }) {
  const { t, locale } = useLocale();
  return <span lang={locale}>{t(k)}</span>;
}
