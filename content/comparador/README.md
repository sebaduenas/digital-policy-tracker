# Datos del comparador por pregunta

Las páginas `/comparar/<materia>` y `/comparar/<materia>/<pregunta>` se arman con estos archivos. Cada materia tiene su carpeta:

- `preguntas.json`: libro de códigos. Definición, valores, casos difíciles, resumen y lo que quedó fuera.
- `datos.json`: una respuesta por país, régimen y pregunta.
- `fichas.json`: ficha del catálogo que corresponde a cada país y régimen.
- `calidad.json`: resultado de la segunda lectura y vacíos conocidos.

Para sumar una materia: crear la carpeta con los cuatro archivos y registrarla en `lib/comparador-datos.ts`. La clave de la carpeta es la de `AREAS` en `lib/taxonomy.ts`.

## Reglas de `datos.json`

- `resultado`: `dato`, `no-regula` (se leyó la norma y no trata el tema), `sin-norma` (el país no tiene ley general y sus reglas parciales no lo tratan) o `no-verificado` (falta leer la fuente). No son intercambiables.
- `regimen`: `hoy` o `futuro`, para leyes publicadas que aún no rigen, con `rigeDesde`. Cuando la fecha llega, la respuesta futura pasa a `hoy` y la anterior se retira.
- `alcance`: `general`, `sectorial` o `sector-publico`. Una regla parcial no se ordena junto a las generales.
- `orden`: número para ordenar en la `unidadOrden` de la pregunta. Un día hábil vale 7/5 de día corrido.
- Un `dato` lleva siempre `norma`, `articulo`, `cita` literal, `url` y `consultado`.
- `lecturas`: 2 si la respuesta pasó por la segunda lectura.
- Si cambia un dato, hay que releer el `resumen` de su pregunta.
