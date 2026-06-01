"use client";

import {
  Activity,
  AlertTriangle,
  Database,
  ExternalLink,
  MapPin,
  Play,
  ShieldCheck,
  TrendingUp,
} from "lucide-react";
import { useEffect, useLayoutEffect, useMemo, useRef, useState } from "react";
import type { ReactNode } from "react";
import {
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import {
  Driver,
  LocalityMetric,
  PostComment,
  Region,
  SentimentTopic,
  SourcePerformance,
  SubtopicMetric,
  Summary,
  TopPost,
  TopicMetric,
  fetchJson,
} from "@/lib/api";

type DashboardData = {
  summary: Summary;
  topics: TopicMetric[];
  drivers: Driver[];
  sentiment: SentimentTopic[];
  localities: LocalityMetric[];
  sources: SourcePerformance[];
  topPosts: TopPost[];
};

type SentimentChartRow = {
  topic_id: number;
  topic: string;
  positivo: number;
  neutral: number;
  negativo: number;
  total: number;
};

export function Dashboard() {
  const [regions, setRegions] = useState<Region[]>([]);
  const [selectedRegion, setSelectedRegion] = useState<number | null>(null);
  const [fromDate, setFromDate] = useState("");
  const [toDate, setToDate] = useState("");
  const [data, setData] = useState<DashboardData | null>(null);
  const [selectedTopic, setSelectedTopic] = useState<number | null>(null);
  const [subtopics, setSubtopics] = useState<SubtopicMetric[]>([]);
  const [selectedPost, setSelectedPost] = useState<number | null>(null);
  const [comments, setComments] = useState<PostComment[]>([]);
  const [commentsLoading, setCommentsLoading] = useState(false);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [runningPipeline, setRunningPipeline] = useState(false);

  useEffect(() => {
    void loadRegions();
  }, []);

  useEffect(() => {
    if (selectedRegion) {
      void loadDashboard(selectedRegion);
    }
  }, [selectedRegion, fromDate, toDate]);

  useEffect(() => {
    if (selectedRegion && selectedTopic) {
      void loadSubtopics(selectedRegion, selectedTopic);
    }
  }, [selectedRegion, selectedTopic, fromDate, toDate]);

  useEffect(() => {
    if (selectedRegion && selectedPost) {
      void loadComments(selectedRegion, selectedPost);
    }
  }, [selectedRegion, selectedPost]);

  const selectedRegionLabel = useMemo(() => {
    const region = regions.find((item) => item.id === selectedRegion);
    return region ? `${region.name}, ${region.province}` : "Region";
  }, [regions, selectedRegion]);

  const sentimentChart = useMemo(
    () =>
      (data?.sentiment ?? []).slice(0, 8).map((item) => ({
        topic_id: item.topic_id,
        topic: item.topic,
        positivo: item.positive,
        neutral: item.neutral,
        negativo: item.negative,
        total: item.positive + item.neutral + item.negative,
      })),
    [data?.sentiment],
  );

  const selectedTopicName = useMemo(() => {
    const fromSentiment = data?.sentiment.find((item) => item.topic_id === selectedTopic)?.topic;
    const fromTopics = data?.topics.find((item) => item.topic_id === selectedTopic)?.topic;
    return fromSentiment ?? fromTopics ?? "Selecciona un tema";
  }, [data?.sentiment, data?.topics, selectedTopic]);

  async function loadRegions() {
    setLoading(true);
    setError(null);
    try {
      const result = await fetchJson<Region[]>("/api/regions");
      setRegions(result);
      if (result.length > 0) {
        setSelectedRegion((current) => current ?? result[0].id);
      } else {
        setData(null);
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : "No se pudo cargar regiones");
    } finally {
      setLoading(false);
    }
  }

  async function loadDashboard(regionId: number) {
    setLoading(true);
    setError(null);
    const query = buildPeriodQuery();
    const regionName = regionNameForId(regionId);
    try {
      const [summary, topics, drivers, sentiment, localities, sources, topPosts] = await Promise.all([
        fetchJson<Summary>(`/api/regions/${regionId}/summary${query}`),
        fetchJson<TopicMetric[]>(`/api/regions/${regionId}/topics${query}`),
        fetchJson<Driver[]>(`/api/regions/${regionId}/drivers`),
        fetchJson<SentimentTopic[]>(`/api/regions/${regionId}/sentiment${query}`),
        fetchJson<LocalityMetric[]>(`/api/regions/${regionId}/localities${query}`),
        fetchJson<SourcePerformance[]>(`/api/regions/${regionId}/sources/performance${query}`),
        fetchJson<TopPost[]>(`/api/regions/${encodeURIComponent(regionName)}/posts/top?limit=10`),
      ]);
      setData({ summary, topics, drivers, sentiment, localities, sources, topPosts });
      const availableTopicIds = new Set(sentiment.map((topic) => topic.topic_id));
      if (!selectedTopic || !availableTopicIds.has(selectedTopic)) {
        setSelectedTopic(sentiment[0]?.topic_id ?? topics[0]?.topic_id ?? null);
      }
      if (!selectedPost || !topPosts.some((post) => post.post_id === selectedPost)) {
        setSelectedPost(topPosts[0]?.post_id ?? null);
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : "No se pudo cargar dashboard");
    } finally {
      setLoading(false);
    }
  }

  async function loadComments(regionId: number, postId: number) {
    setCommentsLoading(true);
    setError(null);
    try {
      const regionName = regionNameForId(regionId);
      const result = await fetchJson<PostComment[]>(
        `/api/regions/${encodeURIComponent(regionName)}/comments?post_id=${postId}&limit=100`,
      );
      setComments(result);
    } catch (err) {
      setError(err instanceof Error ? err.message : "No se pudieron cargar comentarios");
    } finally {
      setCommentsLoading(false);
    }
  }

  async function loadSubtopics(regionId: number, topicId: number) {
    const query = buildPeriodQuery();
    try {
      const result = await fetchJson<SubtopicMetric[]>(
        `/api/regions/${regionId}/topics/${topicId}/subtopics${query}`,
      );
      setSubtopics(result);
    } catch (err) {
      setError(err instanceof Error ? err.message : "No se pudo cargar subtemas");
    }
  }

  async function runPipeline() {
    setRunningPipeline(true);
    setError(null);
    try {
      await fetchJson("/api/ingestion/facebook/run", {
        method: "POST",
        body: JSON.stringify({
          region: "Merlo",
          num_posts: 10,
          top_posts: 20,
          since_days: 0,
          mock: false,
        }),
      });
      await loadRegions();
      if (selectedRegion) {
        await loadDashboard(selectedRegion);
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : "No se pudo ejecutar pipeline");
    } finally {
      setRunningPipeline(false);
    }
  }

  function buildPeriodQuery() {
    const params = new URLSearchParams();
    if (fromDate) params.set("from", fromDate);
    if (toDate) params.set("to", toDate);
    const value = params.toString();
    return value ? `?${value}` : "";
  }

  function regionNameForId(regionId: number) {
    return regions.find((region) => region.id === regionId)?.name ?? "Merlo";
  }

  if (loading && !data) {
    return <div className="loading">Cargando dashboard...</div>;
  }

  return (
    <main className="appShell">
      <header className="topbar">
        <div className="brand">
          <div className="brandMark">
            <Activity size={18} />
          </div>
          <div>
            <h1>Agentia Merlo</h1>
            <span>{selectedRegionLabel}</span>
          </div>
        </div>

        <div className="filters">
          <div className="field">
            <label htmlFor="region">Region</label>
            <select
              id="region"
              value={selectedRegion ?? ""}
              onChange={(event) => setSelectedRegion(Number(event.target.value))}
            >
              {regions.map((region) => (
                <option key={region.id} value={region.id}>
                  {region.name}
                </option>
              ))}
            </select>
          </div>
          <div className="field">
            <label htmlFor="from">Desde</label>
            <input id="from" type="date" value={fromDate} onChange={(event) => setFromDate(event.target.value)} />
          </div>
          <div className="field">
            <label htmlFor="to">Hasta</label>
            <input id="to" type="date" value={toDate} onChange={(event) => setToDate(event.target.value)} />
          </div>
          <button className="primaryButton" onClick={runPipeline} disabled={runningPipeline}>
            <Play size={16} />
            {runningPipeline ? "Procesando" : "Actualizar Bright Data"}
          </button>
        </div>
      </header>

      <section className="content">
        {error ? <div className="error">{error}</div> : null}
        {!data ? (
          <EmptyState onSeed={runPipeline} running={runningPipeline} />
        ) : (
          <>
            <KpiGrid summary={data.summary} />

            <section className="grid twoCol">
              <div className="panel">
                <div className="panelHeader">
                  <h2>Sentimiento por tema</h2>
                  <span className="small">
                    {data.summary.from_date} a {data.summary.to_date}
                  </span>
                </div>
                <SentimentTopicChart
                  rows={sentimentChart}
                  onSelectTopic={setSelectedTopic}
                />
              </div>

              <div className="panel">
                <div className="panelHeader">
                  <h2>Subtemas</h2>
                  <span className="small">{selectedTopicName}</span>
                </div>
                <p className="panelHint">
                  Toca una barra del grafico para ver sus subtemas. Umbral privacidad:{" "}
                  {data.summary.privacy_threshold}.
                </p>
                <SubtopicList subtopics={subtopics} />
              </div>
            </section>

            <section className="grid">
              <div className="panel">
                <div className="panelHeader">
                  <h2>Drivers del dia</h2>
                  <AlertTriangle size={18} color="#b45309" />
                </div>
                <DriverList drivers={data.drivers} />
              </div>
            </section>

            <section className="grid twoCol commentsExplorer">
              <TopPostsPanel
                posts={data.topPosts}
                selectedPost={selectedPost}
                onSelectPost={setSelectedPost}
              />
              <CommentsPanel comments={comments} loading={commentsLoading} />
            </section>

            <section className="grid threeCol">
              <LocalitiesPanel localities={data.localities} />
              <SourcesPanel sources={data.sources} />
              <SegmentsPanel />
            </section>
          </>
        )}
      </section>
    </main>
  );
}

function EmptyState({ onSeed, running }: { onSeed: () => void; running: boolean }) {
  return (
    <div className="panel">
      <div className="panelHeader">
        <h2>Sin datos cargados</h2>
        <Database size={18} />
      </div>
      <button className="primaryButton" onClick={onSeed} disabled={running}>
        <Play size={16} />
        {running ? "Procesando" : "Cargar Bright Data Merlo"}
      </button>
    </div>
  );
}

function KpiGrid({ summary }: { summary: Summary }) {
  const sentiment = summary.overall_sentiment.dominant;
  return (
    <section className="grid kpiGrid">
      <MetricCard icon={<Database size={18} />} label="Publicaciones" value={formatNumber(summary.posts_analyzed)} note="posts publicos analizados" />
      <MetricCard icon={<Activity size={18} />} label="Comentarios" value={formatNumber(summary.comments_analyzed)} note="comentarios no spam clasificados" />
      <MetricCard icon={<TrendingUp size={18} />} label="Tema principal" value={summary.top_topic ?? "-"} note={`Crecio: ${summary.fastest_growing_topic ?? "-"}`} />
      <MetricCard icon={<ShieldCheck size={18} />} label="Sentimiento" value={sentiment} note={`${Math.round(summary.overall_sentiment.negative_share * 100)}% negativo`} />
      <div className="metricCard" style={{ gridColumn: "1 / -1" }}>
        <div className="metricHeader">
          <span>Driver principal</span>
          <AlertTriangle size={18} />
        </div>
        <div className="metricValue">{summary.main_driver?.driver_title ?? "-"}</div>
        <div className="metricNote">{summary.main_driver?.summary ?? "No hay drivers suficientes para el periodo."}</div>
      </div>
    </section>
  );
}

function MetricCard({
  icon,
  label,
  value,
  note,
}: {
  icon: ReactNode;
  label: string;
  value: string;
  note: string;
}) {
  return (
    <article className="metricCard">
      <div className="metricHeader">
        <span>{label}</span>
        {icon}
      </div>
      <div className="metricValue">{value}</div>
      <div className="metricNote">{note}</div>
    </article>
  );
}

function SentimentTopicChart({
  rows,
  onSelectTopic,
}: {
  rows: SentimentChartRow[];
  onSelectTopic: (topicId: number) => void;
}) {
  const [chartRef, chartWidth] = useElementWidth<HTMLDivElement>();

  function handleChartClick(state: unknown) {
    const payload = (state as { activePayload?: Array<{ payload?: SentimentChartRow }> }).activePayload?.[0]
      ?.payload;
    if (payload?.topic_id) {
      onSelectTopic(payload.topic_id);
    }
  }

  function handleBarSegmentClick(data: unknown) {
    const payload = (data as { payload?: SentimentChartRow }).payload;
    if (payload?.topic_id) {
      onSelectTopic(payload.topic_id);
    }
  }

  return (
    <>
      <div className="sentimentChartBox" ref={chartRef}>
        {chartWidth > 0 ? (
          <BarChart
            width={chartWidth}
            height={390}
            data={rows}
            margin={{ top: 14, right: 18, bottom: 62, left: -10 }}
            onClick={handleChartClick}
          >
            <CartesianGrid strokeDasharray="4 4" vertical={false} />
            <XAxis
              dataKey="topic"
              interval={0}
              angle={-24}
              textAnchor="end"
              height={70}
              tick={{ fontSize: 12 }}
            />
            <YAxis />
            <Tooltip
              cursor={{ fill: "rgba(15, 118, 110, 0.08)" }}
              formatter={(value, name) => [
                formatNumber(Number(value)),
                { negativo: "negativo", neutral: "neutral", positivo: "positivo" }[String(name)] ?? name,
              ]}
              labelFormatter={(label) => `Tema: ${label}`}
            />
            <Bar dataKey="positivo" stackId="sentiment" fill="#17803d" onClick={handleBarSegmentClick}>
              {rows.map((row) => (
                <Cell key={`positivo-${row.topic_id}`} fill="#17803d" />
              ))}
            </Bar>
            <Bar dataKey="neutral" stackId="sentiment" fill="#2563eb" onClick={handleBarSegmentClick}>
              {rows.map((row) => (
                <Cell key={`neutral-${row.topic_id}`} fill="#2563eb" />
              ))}
            </Bar>
            <Bar dataKey="negativo" stackId="sentiment" fill="#d14c3f" onClick={handleBarSegmentClick}>
              {rows.map((row) => (
                <Cell key={`negativo-${row.topic_id}`} fill="#d14c3f" />
              ))}
            </Bar>
          </BarChart>
        ) : null}
      </div>
      <div className="sentimentLegend" aria-label="Leyenda de sentimiento">
        <span className="legendItem negativeLegend">negativo</span>
        <span className="legendItem neutralLegend">neutral</span>
        <span className="legendItem positiveLegend">positivo</span>
      </div>
    </>
  );
}

function useElementWidth<T extends HTMLElement>() {
  const ref = useRef<T | null>(null);
  const [width, setWidth] = useState(0);

  useLayoutEffect(() => {
    const element = ref.current;
    if (!element) return;

    const updateWidth = () => {
      setWidth(Math.max(320, Math.floor(element.getBoundingClientRect().width)));
    };

    updateWidth();
    const observer = new ResizeObserver(updateWidth);
    observer.observe(element);
    return () => observer.disconnect();
  }, []);

  return [ref, width] as const;
}

function SubtopicList({ subtopics }: { subtopics: SubtopicMetric[] }) {
  if (subtopics.length === 0) {
    return <p className="muted">Sin subtemas para el periodo.</p>;
  }
  return (
    <div className="subtopicList">
      {subtopics.map((item) => (
        <article key={`${item.subtopic_id}-${item.subtopic}`} className="subtopicItem">
          <div className="metricHeader">
            <span>{item.subtopic}</span>
            <span>{formatNumber(item.comments_count)}</span>
          </div>
          <div className="badgeList">
            <span className="sentimentBadge positive">+ {item.sentiment.positive}</span>
            <span className="sentimentBadge neutral">= {item.sentiment.neutral}</span>
            <span className="sentimentBadge negative">- {item.sentiment.negative}</span>
          </div>
          <div className="stanceList">
            {item.top_stances.map((stance) => (
              <span className="badge" key={stance}>
                {stance}
              </span>
            ))}
          </div>
          {item.representative_comments.map((comment) => (
            <p className="anonComment" key={comment}>
              {comment}
            </p>
          ))}
        </article>
      ))}
    </div>
  );
}

function DriverList({ drivers }: { drivers: Driver[] }) {
  if (drivers.length === 0) {
    return <p className="muted">Sin drivers suficientes para la fecha.</p>;
  }
  return (
    <div className="driverList">
      {drivers.map((driver) => (
        <article className="driverItem" key={driver.id}>
          <h3>{driver.driver_title}</h3>
          <p className="muted">{driver.summary}</p>
          <div className="driverMeta">
            <span className="badge">{driver.topic}</span>
            {driver.subtopic ? <span className="badge">{driver.subtopic}</span> : null}
            <span className="badge">{formatNumber(driver.comments_count)} comentarios</span>
            <span className="sentimentBadge negative">
              {Math.round(driver.sentiment_distribution.negative * 100)}% neg.
            </span>
          </div>
          <div className="badgeList">
            {driver.localities.map((locality) => (
              <span className="badge" key={locality}>
                <MapPin size={12} />
                {locality}
              </span>
            ))}
          </div>
          {driver.source_post_url ? (
            <a className="sourceLink" href={driver.source_post_url} target="_blank" rel="noreferrer">
              Publicacion fuente <ExternalLink size={13} />
            </a>
          ) : null}
        </article>
      ))}
    </div>
  );
}

function TopPostsPanel({
  posts,
  selectedPost,
  onSelectPost,
}: {
  posts: TopPost[];
  selectedPost: number | null;
  onSelectPost: (postId: number) => void;
}) {
  return (
    <div className="panel">
      <div className="panelHeader">
        <h2>Publicaciones con mas comentarios</h2>
        <Database size={18} color="#0f766e" />
      </div>
      <div className="postList">
        {posts.map((post) => (
          <button
            className={`postItem ${selectedPost === post.post_id ? "active" : ""}`}
            key={post.post_id}
            onClick={() => onSelectPost(post.post_id)}
            type="button"
          >
            <span className="postSource">{post.source}</span>
            <span className="postText">{post.post_text || "Publicacion sin texto disponible"}</span>
            <span className="postMeta">{formatNumber(post.comments_count)} comentarios</span>
          </button>
        ))}
      </div>
    </div>
  );
}

function CommentsPanel({ comments, loading }: { comments: PostComment[]; loading: boolean }) {
  return (
    <div className="panel">
      <div className="panelHeader">
        <h2>Comentarios anonimizados</h2>
        <span className="small">{loading ? "Cargando..." : `${formatNumber(comments.length)} visibles`}</span>
      </div>
      <p className="panelHint">
        Se muestran textos anonimizados y clasificaciones. Se ocultan vacios/descartables por defecto.
      </p>
      <div className="commentList">
        {comments.map((comment) => (
          <article className="commentItem" key={comment.comment_id}>
            <p>{comment.comment_text}</p>
            <div className="commentMeta">
              <span className="badge">{comment.topic ?? "Sin tema"}</span>
              <span className={`sentimentBadge ${sentimentClass(comment.sentiment)}`}>
                {comment.sentiment}
              </span>
              <span className="badge">{comment.geographic_relevance}</span>
              {comment.locality_detected ? <span className="badge">{comment.locality_detected}</span> : null}
            </div>
          </article>
        ))}
        {!loading && comments.length === 0 ? (
          <p className="muted">Selecciona una publicacion para ver comentarios.</p>
        ) : null}
      </div>
    </div>
  );
}

function LocalitiesPanel({ localities }: { localities: LocalityMetric[] }) {
  return (
    <div className="panel">
      <div className="panelHeader">
        <h2>Localidades mencionadas</h2>
        <MapPin size={18} color="#0f766e" />
      </div>
      <table className="table">
        <thead>
          <tr>
            <th>Localidad</th>
            <th>Vol.</th>
            <th>Tema principal</th>
          </tr>
        </thead>
        <tbody>
          {localities.slice(0, 10).map((item) => (
            <tr key={item.locality_id ?? item.locality}>
              <td>{item.locality}</td>
              <td>{formatNumber(item.comments_count)}</td>
              <td>{Object.entries(item.by_topic)[0]?.[0] ?? "-"}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

function SourcesPanel({ sources }: { sources: SourcePerformance[] }) {
  return (
    <div className="panel">
      <div className="panelHeader">
        <h2>Fuentes</h2>
        <Database size={18} color="#2563eb" />
      </div>
      <table className="table">
        <thead>
          <tr>
            <th>Fuente</th>
            <th>Vol.</th>
            <th>Drivers</th>
          </tr>
        </thead>
        <tbody>
          {sources.map((source) => (
            <tr key={source.source_id}>
              <td>{source.source}</td>
              <td>{formatNumber(source.comments_count)}</td>
              <td>{source.drivers_count}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

function SegmentsPanel() {
  const textSegments = [
    "Tema",
    "Subtema",
    "Sentimiento",
    "Emocion",
    "Postura",
    "Localidad mencionada",
    "Relevancia geografica",
    "Fuente",
    "Fecha",
    "Tipo de publicacion",
  ];
  const demographicSegments = ["Edad: unavailable", "Genero: unknown", "Residencia: opt-in only"];
  return (
    <div className="panel">
      <div className="panelHeader">
        <h2>Segmentos</h2>
        <ShieldCheck size={18} color="#17803d" />
      </div>
      <div className="segmentBox">
        <h3>Derivados de texto</h3>
        <div className="segmentGrid">
          {textSegments.map((segment) => (
            <span className="badge" key={segment}>
              {segment}
            </span>
          ))}
        </div>
      </div>
      <div className="segmentBox" style={{ marginTop: 10 }}>
        <h3>Demograficos consentidos</h3>
        <div className="segmentGrid">
          {demographicSegments.map((segment) => (
            <span className="badge" key={segment}>
              {segment}
            </span>
          ))}
        </div>
      </div>
    </div>
  );
}

function formatNumber(value: number) {
  return new Intl.NumberFormat("es-AR").format(value);
}

function sentimentClass(sentiment: string) {
  if (sentiment === "Positivo") return "positive";
  if (sentiment === "Negativo") return "negative";
  return "neutral";
}
