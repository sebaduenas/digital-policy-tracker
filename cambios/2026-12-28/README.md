# Primera lista semanal, 28 de diciembre de 2026

El 1 de enero de 2027 se publicaron las normas 1 a 4 y los cambios a `br-res-bcb-520` y `mx-lfpc`, aprobados por el editor. Siguen sin publicar la 5 y el cambio a `br-mp-1394`. La numeración es la de la lista enviada al editor.

## Normas nuevas

| N.º | Norma | Candidato | Borrador | Falta antes de publicar |
|---|---|---|---|---|
| 1 | Perú, DS 023-2026-MTC | `pe-135dba5c04` | `borradores/pe/decreto-supremo-023-2026-mtc-numeracion-llamadas.mdx` | Nada. La tabla de infracciones se leyó en la copia de la separata que publica LP Derecho |
| 2 | Perú, DS 053-2026-RE (DEPA) | `pe-37090375d8` | `borradores/pe/decreto-supremo-053-2026-re-depa.mdx` | Nada. El decreto no fija desde cuándo obliga el acuerdo y la ficha lo dice |
| 3 | Brasil, Resolução BCB 639 | `br-43a15a759f` | `borradores/br/resolucao-bcb-639-2026-limites-pagos-nocturnos.mdx` | Nada |
| 4 | México, resolución de la CNBV | `mx-ba3d7c9dd7` | `borradores/mx/disposiciones-cnbv-digitalizacion-archivos-2026.mdx` | Nada |
| 5 | Colombia, Resolución CRC 8465 | `co-0beb8a03eb` | `borradores/co/resolucion-crc-8465-2026-internet-fijo-residencial.mdx` | Número y fecha del Diario Oficial: de esa fecha depende la vigencia |

## Cambios a fichas existentes

Cada `.patch` se aplica sobre `main` con `git apply`. Los datos de las fichas los publica quien esté a cargo de `content/regulations`.

| Ficha | Cambio | Fuente |
|---|---|---|
| `br-res-bcb-520` | Regla nueva sobre pago de capital desde el 15 de febrero de 2027 (Resolução BCB 638) | Oficial, leída |
| `mx-lfpc` | Última reforma del 23 de diciembre de 2026, sobre seguros de gastos médicos, y multas de 2027. No cambia el comercio electrónico | Oficial, leída |
| `br-mp-1394` | Plazo hasta el 15 de febrero de 2027 para los operadores (Portaria SPA/MF 3.715) | Solo secundaria: el Diario Oficial de la Unión no admite lectores automáticos |

Pendiente de mirar: la Resolução BCB 637, que altera la 519, mencionada en la ficha de la 520 (`br-bda67c4abf`).
