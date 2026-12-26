import Script from "next/script";

/**
 * Medición de visitas de Vercel Web Analytics: sin cookies y sin identificar a
 * quien visita. Apagada salvo que NEXT_PUBLIC_ANALYTICS sea "1", porque se cobra
 * por evento. Al encenderla aparece también la página /privacidad.
 */
export const ANALYTICS_ON = process.env.NEXT_PUBLIC_ANALYTICS === "1";

export function Analytics() {
  if (!ANALYTICS_ON) return null;
  return <Script src="/_vercel/insights/script.js" strategy="afterInteractive" />;
}
