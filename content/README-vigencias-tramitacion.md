# Datos del calendario de vigencias y del seguimiento de proyectos

Las páginas `/calendario` y `/proyectos` leen primero las fichas de `content/regulations`. Una ficha nueva o revisada desde el 26 de diciembre de 2026 aparece sola:

- en el calendario, si tiene `effectiveDate` de los últimos 12 meses o futura;
- en proyectos, si su `normType` empieza con `proyecto` o su `status` es de tramitación. Los tratados no entran.

Estos dos archivos agregan lo que no cabe en la ficha. Se enlazan por `slug` y una entrada sin ficha no se muestra.

## vigencias.json

```json
{
  "slug": "cl/ley-21719-proteccion-datos-personales",
  "general": {
    "fecha": "2027-10-15",
    "base": "Artículo que fija la fecha",
    "fuente": "https://...",
    "fuenteTipo": "oficial",
    "verificado": "2026-12-26",
    "calculada": true,
    "nota": "Aclaración breve"
  },
  "hitos": [
    { "id": "h1", "tipo": "etapa", "fecha": "2027-11-01", "precision": "mes", "que": "...", "fuente": "...", "fuenteTipo": "oficial", "verificado": "..." },
    { "id": "h2", "tipo": "condicionada", "condicion": "30 días después de que se publique el reglamento", "que": "...", "fuente": "...", "fuenteTipo": "oficial", "verificado": "..." }
  ],
  "noConfirmado": "Lo que no se pudo leer en fuente oficial"
}
```

- `general.fecha` debe calzar con `effectiveDate` de la ficha. Si no calza, manda la que se verificó después (`verificado` o `lastUpdated`); el mismo día, la ficha.
- `tipo`: `etapa`, `plazo` o `condicionada`. Una condicionada nunca lleva fecha.
- `precision`: `mes` o `anio` si la norma no fija el día. Sin el campo, la fecha es exacta.
- `calculada`: la fecha es una suma nuestra sobre el plazo de la norma.
- `id` no se reutiliza ni se cambia: identifica el evento en los calendarios suscritos.

## tramitacion.json

```json
{
  "slug": "cl/proyecto-ley-ia-boletin-16821-19",
  "etapa": "primera-aprobacion",
  "etapaLocal": "Segundo trámite constitucional",
  "camaraActual": "Senado de la República",
  "ingreso": { "fecha": "2024-05-07", "fuente": "https://...", "fuenteTipo": "oficial" },
  "movimiento": { "fecha": "2026-12-22", "que": "...", "fuente": "https://...", "fuenteTipo": "secundaria" },
  "proximo": { "fecha": "2027-01-08", "que": "Vence el plazo de indicaciones", "fuente": "https://..." },
  "verificado": "2026-12-26"
}
```

- `etapa`: `sin-ingreso`, `ingreso`, `comision`, `informe`, `primera-aprobacion`, `aprobado`, `ley` o `archivado`. Las definiciones están en `lib/plazos.ts`.
- Si la ficha se actualizó después de `verificado`, se muestran los datos de la ficha y la etapa queda "por clasificar" hasta que se revise esta entrada.
- Sin `ingreso` o `movimiento`, la página dice que la fecha está sin confirmar.

## Revisión semanal

`scripts/vistas/revisar.py` compara estos datos con las fuentes que se pueden leer solas y reparte en semanas lo que se mira a mano. `scripts/vistas/fuentes.json` dice, para cada proyecto, de dónde se lee y cada cuánto:

- `lector` e `id`: la tramitación se lee sola;
- `avisos` y `palabras`: se buscan noticias del congreso con esas palabras;
- `mano`: `semanal`, `mensual` o `trimestral`, con la dirección en `donde`.

Un proyecto nuevo en `tramitacion.json` necesita su entrada ahí; `python3 scripts/vistas/prueba.py` avisa si falta. El resultado queda en la rama `vigilancia-datos` (`vistas.json` y `RESUMEN-VISTAS.md`) y no cambia nada publicado.

Cada cambio de fecha o de etapa se publica solo con aprobación del editor. Al aplicarlo, `verificado` pasa al día en que se abrió la fuente, también en las entradas que se miraron y siguen igual: de ese campo salen las fechas de verificación que muestran las páginas. Un proyecto aprobado o archivado cambia de etapa y no se quita.

## Comprobación

`python3 scripts/validar_vigencias.py` revisa formato, fechas y coherencia con las fichas.
