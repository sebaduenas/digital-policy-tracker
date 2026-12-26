import type { Metadata } from "next";
import Link from "next/link";
import { AREAS, COUNTRIES, type CountryCode } from "@/lib/taxonomy";
import { FUENTES_OFICIALES } from "@/lib/fuentes";
import { CONFIDENCE } from "@/lib/confianza";
import { hayRevisiones } from "@/lib/novedades";

export const metadata: Metadata = {
  title: "Metodología",
  description:
    "Criterios de inclusión, taxonomía, fuentes oficiales y forma de revisión del Digital Policy Tracker LATAM.",
};

export default function MetodologiaPage() {
  return (
    <div className="container py-10 max-w-3xl">
      <header className="mb-10">
        <p className="text-xs uppercase tracking-wider text-accent font-medium mb-1.5">
          Documentación editorial
        </p>
        <h1 className="font-display text-4xl font-semibold tracking-tight">
          Metodología
        </h1>
        <p className="mt-3 text-fg-muted leading-relaxed">
          Este documento explica cómo construimos y mantenemos el catálogo:
          criterios de inclusión, taxonomía, fuentes oficiales, búsqueda y
          revisión, y niveles de confianza.
        </p>
      </header>

      <article className="prose-ficha max-w-none">
        <h2>1. Criterios de inclusión</h2>
        <p>
          Indexamos normativa con jerarquía de ley, decreto o reglamento que
          regule materia tecnológica con impacto en derechos o mercado.
          Adicionalmente, incluimos proyectos de ley con ingreso formal y
          movimiento legislativo verificable en los últimos veinticuatro meses.
        </p>
        <p>
          Estándares técnicos solo se incluyen si tienen efecto obligatorio o
          han sido referenciados por norma oficial. Reglamentación
          administrativa (resoluciones, circulares) se incluye cuando proviene
          de la autoridad de aplicación principal.
        </p>

        <h2>2. Criterios de exclusión</h2>
        <ul>
          <li>Anteproyectos sin ingreso formal en el órgano legislativo.</li>
          <li>
            Doctrina o jurisprudencia (se referencian como fuentes
            secundarias dentro de cada ficha).
          </li>
          <li>
            Normativa derogada anterior a 2010, salvo relevancia histórica
            documentada.
          </li>
        </ul>

        <h2>3. Taxonomía</h2>
        <p>
          Cada regulación se etiqueta con una o más áreas temáticas. Definimos{" "}
          {Object.keys(AREAS).length} áreas canónicas que cubren el grueso de la
          regulación tecnológica contemporánea:
        </p>
        <ul>
          {Object.values(AREAS).map((a) => (
            <li key={a.name}>
              <strong>{a.name}</strong>: {a.description}
            </li>
          ))}
        </ul>

        <h2>4. Cobertura geográfica</h2>
        <p>
          Cubrimos {Object.keys(COUNTRIES).length} jurisdicciones LATAM. La
          profundidad de cobertura varía según la madurez del ecosistema
          regulatorio nacional y la disponibilidad de fuentes oficiales
          digitalizadas. Los países con más fichas no son necesariamente los que
          más regulan.
        </p>

        <h2>5. Fuentes oficiales</h2>
        <p>
          Las fichas enlazan la publicación oficial de la norma: diario oficial,
          base legislativa del Estado, congreso o regulador. Cuando ese sitio no
          se puede leer, usamos otra publicación oficial de la misma norma, por
          ejemplo WIPO Lex u OEA. Si tampoco existe, la ficha se apoya en fuentes
          secundarias (prensa especializada, estudios), quedan indicadas como
          tales y su nivel de confianza baja.
        </p>
        <details>
          <summary>Publicaciones oficiales por país</summary>
          <ul>
            {(Object.keys(COUNTRIES) as CountryCode[]).map((code) => (
              <li key={code}>
                <strong>{COUNTRIES[code].name}</strong>:{" "}
                {FUENTES_OFICIALES[code].map((f, i) => (
                  <span key={f.name}>
                    {i > 0 && ", "}
                    {f.url ? (
                      <a href={f.url} target="_blank" rel="noopener noreferrer">
                        {f.name}
                      </a>
                    ) : (
                      f.name
                    )}
                    {f.nota && ` (${f.nota})`}
                  </span>
                ))}
              </li>
            ))}
          </ul>
        </details>

        <h2 id="revision">6. Búsqueda y revisión</h2>
        <p>
          <strong>Cómo encontramos normas.</strong> Buscamos por país y por
          materia en las publicaciones oficiales de la sección anterior y en
          prensa especializada, que sirve de pista y no de fuente. Cada norma
          candidata se incluye solo si cumple los criterios de la sección 1 y se
          confirma en una publicación oficial. Si el sitio oficial no se puede
          leer, exigimos dos fuentes independientes y la ficha queda con un
          nivel de confianza menor.
        </p>
        <p>
          <strong>Con qué frecuencia.</strong> No hay una frecuencia fija. El
          catálogo se cargó entre el 22 de mayo y el 3 de junio de 2026.{" "}
          {hayRevisiones() && (
            <>
              El 26 de diciembre de 2026 se contrastaron las fichas existentes y
              se agregaron normas que faltaban; la fecha de la última revisión
              de cada país aparece en <Link href="/paises">Países</Link>.{" "}
            </>
          )}
          Los cambios publicados están en{" "}
          <Link href="/novedades">Novedades</Link>.
        </p>
        <p>
          <strong>Cómo se redactan.</strong> Las fichas se preparan con
          asistencia de inteligencia artificial, que busca, resume y contrasta
          con la publicación enlazada. Puede haber errores: por eso cada ficha
          muestra su fuente.
        </p>
        <p>
          <strong>Cómo se versionan.</strong> Los cambios de una ficha suben su
          número de versión y su fecha de actualización. Las fichas
          corregidas desde diciembre de 2026 muestran qué decían antes. Si encuentras un error,{" "}
          <a href="mailto:sebastian.duenas@uc.cl">escríbenos</a>.
        </p>

        <h2 id="confianza">7. Niveles de confianza</h2>
        <p>
          Las fichas revisadas desde el 26 de diciembre de 2026 muestran su nivel
          en el recuadro «Ficha». Las anteriores aún no lo tienen.
        </p>
        <ul>
          {Object.values(CONFIDENCE).map((c) => (
            <li key={c.label}>
              <strong>{c.label}</strong>: {c.description}
            </li>
          ))}
        </ul>

        <h2>8. Texto oficial integrado</h2>
        <p>
          Cuando es técnicamente posible, cada ficha incluye una sección{" "}
          <strong>Texto oficial</strong> con la versión íntegra del documento
          extraída automáticamente desde la URL oficial. Esta sección está
          pensada para investigadores que requieren el texto completo para
          análisis cuantitativos (lexicométrico, NLP, comparación entre
          jurisdicciones). El mismo texto se incluye como columna{" "}
          <code>officialText</code> en la descarga CSV.
        </p>
        <p>
          Limitaciones: el texto se extrae automáticamente de PDFs o páginas
          HTML, por lo que puede contener imperfecciones de formato, pérdidas de
          tablas y errores menores de OCR. Para cualquier uso jurídico debe
          remitirse a la versión publicada en la fuente oficial. Algunos textos
          no pudieron extraerse por bloqueos de servidor, formato no
          procesable o ausencia de versión digital estable. En esos casos la
          ficha muestra solo el enlace a la fuente oficial.
        </p>

        <h2>9. Licencias</h2>
        <p>
          El contenido editorial (resúmenes, análisis editoriales, taxonomía) se
          publica bajo licencia <strong>Creative Commons BY 4.0</strong>. El
          código fuente de la plataforma se publica bajo licencia{" "}
          <strong>MIT</strong>. Los textos oficiales mantienen su licencia de
          origen.
        </p>

        <h2 id="limitaciones">10. Limitaciones</h2>
        <p>
          Este tracker no constituye asesoría legal. La información publicada
          puede no estar actualizada respecto a modificaciones recientes. Los
          usuarios deben verificar siempre la versión vigente en la fuente
          oficial correspondiente.
        </p>

        <h2>11. Cómo contribuir</h2>
        <p>
          Aceptamos contribuciones externas mediante pull request en el
          repositorio público. Las fichas propuestas son revisadas por el editor
          principal antes de su publicación. Para errores, sugerencias o
          colaboración como editor invitado, escríbenos.
        </p>
      </article>
    </div>
  );
}
