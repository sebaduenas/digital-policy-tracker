import Link from "next/link";
import { ExternalLink } from "lucide-react";
import { fechaCorta, numero, usd, type Multa, type Respuesta } from "@/lib/comparador";

/** Detalle de una respuesta: explicación, cita, conversión, nota y fuente. */
export function DetalleRespuesta({
  r,
  ficha,
  titulo,
}: {
  r: Respuesta;
  ficha?: string;
  titulo?: string;
}) {
  return (
    <div className="mt-3 max-w-2xl space-y-3 rounded-lg bg-bg-sunken p-4 text-sm leading-relaxed">
      {titulo && <p className="font-semibold">{titulo}</p>}
      {r.detalle && <p>{r.detalle}</p>}
      {r.cita && (
        <blockquote
          lang={r.idioma ?? "es"}
          className="border-l-2 border-accent pl-3 text-fg-muted"
        >
          «{r.cita}»
        </blockquote>
      )}
      {r.multa && <Conversion m={r.multa} />}
      {r.nota && (
        <p>
          <span className="font-medium">Nota:</span> {r.nota}
        </p>
      )}
      <p className="flex flex-wrap gap-x-4 gap-y-1 text-xs text-fg-muted">
        {r.url && (
          <a
            href={r.url}
            target="_blank"
            rel="noopener noreferrer"
            className="inline-flex items-center gap-1 text-accent hover:underline"
          >
            {r.fuenteTipo === "secundaria" ? "Fuente secundaria" : "Fuente oficial"}
            <ExternalLink className="h-3 w-3" aria-hidden />
          </a>
        )}
        {ficha && (
          <Link href={`/regulaciones/${ficha}`} prefetch={false} className="hover:underline">
            Ficha de la ley en el catálogo
          </Link>
        )}
        <span>Consultado el {fechaCorta(r.consultado)}</span>
        {r.lecturas > 1 && <span>Con segunda lectura</span>}
      </p>
    </div>
  );
}

function Conversion({ m }: { m: Multa }) {
  if (m.sinConversion) return <p>{m.sinConversion}</p>;
  if (m.usd == null) return null;
  const { valorUnidad: u, cambio: c } = m;
  const enDolares = m.moneda === "USD";
  return (
    <div>
      <p className="font-medium">Conversión a dólares</p>
      <ul className="mt-1 list-disc space-y-0.5 pl-5">
        {u && m.cantidad != null && (
          <li>
            {numero(m.cantidad)} × {numero(u.valor, 5)} {u.moneda}, valor de una unidad (
            {m.unidad}),{" "}
            <a
              href={u.url}
              target="_blank"
              rel="noopener noreferrer"
              className="hover:underline"
            >
              {u.periodo}
            </a>
          </li>
        )}
        {m.montoLocal != null && m.moneda && !enDolares && (
          <li>
            Monto en moneda local: {numero(m.montoLocal)} {m.moneda}
          </li>
        )}
        {c ? (
          <li>
            Tipo de cambio: {numero(c.porUSD, 4)} {m.moneda} por dólar, {fechaCorta(c.fecha)},{" "}
            <a
              href={c.url}
              target="_blank"
              rel="noopener noreferrer"
              className="hover:underline"
            >
              {c.fuente}
            </a>
          </li>
        ) : (
          !enDolares && <li>El balboa equivale a un dólar.</li>
        )}
        <li>Resultado: {usd(m.usd)}</li>
      </ul>
    </div>
  );
}
