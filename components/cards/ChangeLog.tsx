import { getCambios } from "@/lib/novedades";
import { formatDate } from "@/lib/utils";

/** Correcciones publicadas de la ficha: qué decía antes y qué dice ahora. */
export function ChangeLog({ slug }: { slug: string }) {
  const entradas = getCambios(slug);
  if (!entradas.length) return null;
  return (
    <details className="mt-8 rounded-lg border border-border bg-bg-elevated/40 p-4 text-sm">
      <summary className="cursor-pointer font-medium">
        Registro de cambios de la ficha
      </summary>
      {entradas.map((e) => (
        <div key={e.fecha} className="mt-4">
          <p className="text-xs text-fg-muted">
            <time dateTime={e.fecha}>{formatDate(e.fecha)}</time>
          </p>
          <ul className="mt-2 space-y-2">
            {e.cambios.map((c, i) => (
              <li key={i} className="leading-relaxed">
                <strong className="font-medium">{c.campo}:</strong> {c.ahora}
                {c.antes && (
                  <span className="text-fg-muted"> Antes: {c.antes}</span>
                )}
              </li>
            ))}
          </ul>
        </div>
      ))}
    </details>
  );
}
