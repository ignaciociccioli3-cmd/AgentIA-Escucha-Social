# Dashboard PBA

Ruta local:

- `/`

El dashboard PBA vive dentro de la app all-in-one. La vista se activa con el selector interno `Mapa PBA`, sin crear una ruta separada.

## Flujo general -> granular

`Mapa PBA` funciona como landing territorial: muestra una lectura general por partido/localidad o sección electoral. Al seleccionar una zona y tocar `Ver detalle granular`, la app cambia al módulo `Escucha granular` dentro de la misma ruta `/`.

El módulo granular recibe automáticamente:

- modo territorial (`municipality` o `electoralSection`);
- id de la zona seleccionada;
- nombre visible de la zona.

Desde `Escucha granular` el usuario puede cambiar el filtro a otra localidad/partido o sección electoral sin volver al mapa.

## GeoJSON

Los polígonos se cargan desde:

- `public/data/geo/pba_partidos.geojson`
- `public/data/geo/pba_secciones_electorales.geojson`

Ambos archivos fueron normalizados desde datasets de Datos Abiertos de la Provincia de Buenos Aires.

Propiedades esperadas por feature:

```json
{
  "id": "la-plata",
  "name": "La Plata",
  "municipality_name": "La Plata",
  "electoral_section_id": "capital",
  "electoral_section_name": "Sección Electoral Capital"
}
```

La capa de secciones funciona como capa agrupada por `electoral_section_id`. Si se quiere un contorno externo sin divisiones internas, reemplazar `pba_secciones_electorales.geojson` por una capa disuelta por sección manteniendo las mismas propiedades.

## Datos de noticias/opiniones

Hoy se usan mocks en:

- `data/pbaSentimentMock.ts`

Formato esperado:

```ts
type NewsOpinionItem = {
  id: string;
  title: string;
  summary?: string;
  source?: string;
  url?: string;
  publishedAt: string;
  municipalityId: string;
  municipalityName: string;
  electoralSectionId: string;
  electoralSectionName: string;
  category: "seguridad" | "transporte" | "politica_municipal" | "transito" | "educacion" | "vivienda" | "inflacion" | "salud";
  sentiment: "positiva" | "media" | "negativa";
  sentimentScore?: number;
};
```

Para conectar datos reales, reemplazar `getPbaSentimentData()` en:

- `lib/pba/getPbaSentimentData.ts`

por un `fetch()` a un endpoint propio.

## Thresholds de color

La escala está en:

- `lib/pba/getRegionColor.ts`

Constantes ajustables:

```ts
POSITIVE_START_GREEN = 25;
POSITIVE_STRONG_GREEN = 50;
NEGATIVE_STRONG_RED = 50;
```

Reglas actuales:

- sin datos: gris claro;
- positiva desde 25%: verde moderado;
- positiva desde 50%: verde fuerte;
- negativa mayoritaria: rojo;
- media/mixta: amarillo grisáceo suave.
