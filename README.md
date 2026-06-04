# Agentia Social Listening MVP

MVP de escucha social regional para Merlo, Buenos Aires. El sistema trabaja con datos publicos por vias autorizadas o importaciones controladas, procesa posts/comentarios con un pipeline rule-based y expone metricas agregadas para un dashboard web.

## Estado

- Backend: FastAPI, SQLAlchemy, Alembic, PostgreSQL.
- Jobs: Celery + Redis preparado para ejecuciones asincronas.
- Frontend: Next.js + React + TypeScript + Recharts.
- Seed: 6 fuentes de Facebook de Merlo, 30 posts ficticios y 500 comentarios ficticios.
- NLP MVP: reglas deterministicas con interfaces reemplazables por modelos/LLM.
- Privacidad: IDs externos hasheados con salt, textos anonimizados, sin nombres/perfiles/fotos/bios/edad/genero inferidos.

## Correr con Docker

```bash
docker compose up --build
```

Servicios:

- Dashboard: http://localhost:3000
- API: http://localhost:8000
- Healthcheck: http://localhost:8000/health
- Swagger: http://localhost:8000/docs

El backend ejecuta migraciones y carga el mock de Merlo al iniciar. Tambien se puede recargar desde el dashboard con `Cargar mock` o por API:

```bash
curl -X POST http://localhost:8000/api/admin/run-pipeline
```

## Desarrollo local

Backend:

```bash
cd backend
python -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"
alembic upgrade head
python -m app.cli seed-merlo
uvicorn app.main:app --reload
```

Frontend:

```bash
cd frontend
npm install
npm run dev
```

Tests:

```bash
cd backend
pytest

cd ../frontend
npm run typecheck
```

## Arquitectura

```mermaid
flowchart LR
  A["Fuentes autorizadas\nMeta APIs / proveedor / CSV / mock"] --> B["ingestion"]
  B --> C["normalization"]
  C --> D["privacy\nanonimizacion + hashing"]
  D --> E["nlp\nclasificadores rule-based"]
  E --> F["aggregation\nmetricas + drivers"]
  F --> G["PostgreSQL"]
  G --> H["FastAPI REST"]
  H --> I["Next.js dashboard"]
  J["Celery worker"] --> B
```

Modulos principales:

- `backend/app/ingestion`: interfaces para Meta/Instagram/proveedores autorizados, CSV y mock.
- `backend/app/privacy`: hashing irreversible y remocion de emails, telefonos, DNI, URLs y direcciones.
- `backend/app/nlp`: interfaces `TopicClassifier`, `SubtopicClassifier`, `SentimentClassifier`, `EmotionClassifier`, `StanceClassifier`, `LocalityDetector`, `GeoRelevanceScorer`, `SpamDetector`.
- `backend/app/aggregation`: metricas diarias y drivers/eventos disparadores.
- `backend/app/api`: endpoints REST para dashboard y admin.
- `frontend/components/Dashboard.tsx`: dashboard navegable del MVP.

## Modelo de datos

Tablas implementadas:

- `regions`, `localities`, `sources`
- `posts`, `comments`
- `topics`, `comment_classifications`
- `drivers`, `daily_metrics`
- `survey_respondents`, `survey_answers`

La encuesta opt-in queda preparada para edad/genero/localidad declarados por consentimiento. El MVP no infiere edad, genero ni residencia real desde perfiles.

## Endpoints principales

- `GET /api/regions`
- `GET /api/regions/{region_id}/sources`
- `GET /api/regions/{region_id}/summary?from=&to=`
- `GET /api/regions/{region_id}/topics?from=&to=`
- `GET /api/regions/{region_id}/topics/{topic_id}/subtopics?from=&to=`
- `GET /api/regions/{region_id}/drivers?date=`
- `GET /api/regions/{region_id}/sentiment?from=&to=`
- `GET /api/regions/{region_id}/localities?from=&to=`
- `GET /api/regions/{region_id}/sources/performance?from=&to=`
- `POST /api/admin/sources`
- `POST /api/admin/import/csv?region_id=1`
- `POST /api/admin/run-pipeline`

## Dashboard PBA

El frontend incluye el dashboard territorial de Provincia de Buenos Aires dentro de la ruta principal:

- `http://localhost:3000`

La app es all-in-one: desde esa misma URL se alterna entre `Mapa PBA` y `Escucha Merlo` sin navegar a otra ruta.

Usa polígonos vectoriales reales normalizados en:

- `frontend/public/data/geo/pba_partidos.geojson`
- `frontend/public/data/geo/pba_secciones_electorales.geojson`

Los datos mock de noticias/opiniones están en `frontend/data/pbaSentimentMock.ts`.
La lógica pura de agregación y color está en `frontend/lib/pba`.
Para detalles de formato, thresholds y conexión futura a API real ver `frontend/docs/pba-dashboard.md`.

## CSV temporal

Columnas requeridas:

```csv
post_external_id,source_account_url,post_published_at,post_text,comment_external_id,author_external_id,comment_published_at,comment_text
```

Columnas opcionales: `post_url`, `reactions_count`, `comments_count`, `shares_count`, `media_type`, `language`.

## Privacidad y cumplimiento

- No hay scraping evasivo, rotacion de proxies, login automation, cuentas falsas ni lectura de perfiles personales.
- No se guardan nombres reales, fotos, URLs de perfiles, biografias, genero inferido, edad inferida ni historiales identificables.
- Los IDs externos se guardan como SHA-256 con salt configurable (`EXTERNAL_ID_HASH_SALT`).
- Los textos se almacenan ya anonimizados; el mock incluye PII ficticia para testear remocion.
- El dashboard consume agregados y solo muestra comentarios anonimizados cuando el segmento supera `MIN_AGGREGATION_COUNT`.
- Segmentos demograficos quedan `unavailable`, `unknown` u opt-in por encuesta.

## Integracion futura Meta autorizada

TODOs:

- Implementar adaptador `MetaContentLibraryAdapter` sobre Meta Content Library API.
- Implementar adaptador `FacebookPagePublicContentAdapter` con Page Public Content Access y Pages API.
- Implementar adaptador `InstagramGraphAdapter` para cuentas y permisos disponibles via Instagram Graph API.
- Agregar gestion de credenciales por region/fuente con secretos fuera de la base.
- Agregar auditoria de permisos, vencimiento de tokens y trazabilidad de metodo de acceso.
- Reemplazar reglas NLP por modelos versionados y evaluables, manteniendo las interfaces actuales.
- Agregar panel de revision manual y feedback loop para mejorar clasificaciones.
- Aplicar umbrales k-anonymity por widget antes de mostrar segmentos pequenos en produccion.

## Bright Data Scrapers API

La integracion productiva usa Bright Data Scrapers API, sin Selenium, sin login automation, sin proxies propios y sin scraping custom.

Datasets configurados:

- Facebook page posts by profile URL: `gd_lkaxegm826bjpoo9m5`
- Facebook comments by URL: `gd_lkay758p1eanlolqw8`
- Instagram posts discover by URL, preparado para futuro: `gd_l1vikfch901nx3by4`
- Instagram comments by URL, preparado para futuro: `gd_ltppn085pokosxh13`

Configurar `.env`:

```bash
BRIGHTDATA_API_KEY=...
HASH_SALT=un-secreto-largo
DATABASE_URL=sqlite:///./social_listening.db
BRIGHTDATA_POLL_INTERVAL_SECONDS=10
BRIGHTDATA_TIMEOUT_SECONDS=1800
DEFAULT_REGION=Merlo
DEFAULT_NUM_POSTS=10
DEFAULT_TOP_POSTS_FOR_COMMENTS=20
```

No commitear ni pegar API keys en codigo. Si una key queda expuesta, rotarla desde Bright Data y actualizar el entorno local.

### Comandos

Desde `backend/`:

```bash
python -m app.cli seed-sources
python -m app.cli collect-facebook-posts --region Merlo --num-posts 10
python -m app.cli collect-facebook-comments --region Merlo --top-posts 20
python -m app.cli classify-comments --region Merlo
python -m app.cli aggregate-daily --region Merlo
python -m app.cli run-facebook-pipeline --region Merlo --num-posts 10 --top-posts 20
```

Modo mock, sin consumir Bright Data:

```bash
python -m app.cli run-facebook-pipeline --region Merlo --num-posts 10 --top-posts 20 --mock
```

### Endpoints internos

- `POST /api/ingestion/facebook/posts`
- `POST /api/ingestion/facebook/comments`
- `POST /api/ingestion/facebook/run`
- `GET /api/regions/{region}/posts/top?date=`
- `GET /api/regions/{region}/comments?post_id=`

Ejemplo:

```bash
curl -X POST http://localhost:8000/api/ingestion/facebook/run \
  -H "Content-Type: application/json" \
  -d '{"region":"Merlo","num_posts":10,"top_posts":20,"mock":true}'
```

### Async de Bright Data

El cliente ejecuta:

1. `POST /datasets/v3/trigger?dataset_id=...&include_errors=true&format=json`
2. `GET /datasets/v3/progress/{snapshot_id}`
3. `GET /datasets/v3/snapshot/{snapshot_id}?format=json`

Por defecto envia el payload en el formato de UI:

```json
{"input":[{"url":"https://www.facebook.com/NoticiasMerloBsAs/","num_of_posts":10}]}
```

Si Bright Data devuelve error de schema/body/input, el cliente tiene fallback automatico al formato array directo:

```json
[{"url":"https://www.facebook.com/NoticiasMerloBsAs/","num_of_posts":10}]
```

### Privacidad

Los normalizadores descartan campos de perfil antes de guardar en tablas normalizadas:

- `user_name`
- `user_id`
- `user_url`
- `user_profile_pic`
- `profile_url`
- `avatar`
- `profile_image`
- `author_name`
- `author_url`
- `author_id`

Los IDs de comentarios y parents se guardan hasheados con SHA-256 + `HASH_SALT`. Los textos se anonimizan reemplazando emails, telefonos, DNI, direcciones y URLs por placeholders.

`BRIGHTDATA_SAVE_RAW=false` por defecto. Si se activa `data/raw`, recordar que el raw puede incluir datos personales del proveedor; en produccion debe estar deshabilitado, cifrado o con retencion corta y acceso restringido.

### Limitaciones

- La primera version clasifica con reglas deterministicas.
- Instagram queda preparado pero no implementado hasta validar Facebook.
- Los nombres de campos de Bright Data pueden variar; los normalizadores aceptan alias comunes y deben ajustarse con snapshots reales si el proveedor entrega otro schema.
