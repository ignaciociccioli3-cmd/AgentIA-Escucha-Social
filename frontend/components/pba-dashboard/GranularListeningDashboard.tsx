"use client";

import { ArrowLeft, BarChart3, Layers, MapPin, Search, TrendingDown, TrendingUp } from "lucide-react";
import { useEffect, useMemo, useState } from "react";
import { CategoryBreakdown } from "@/components/pba-dashboard/CategoryBreakdown";
import { NewsList } from "@/components/pba-dashboard/NewsList";
import { RegionRankingTable } from "@/components/pba-dashboard/RegionRankingTable";
import {
  aggregateSentiment,
  emptyMetrics,
  filterSentimentItems,
} from "@/lib/pba/aggregateSentiment";
import {
  CATEGORY_LABELS,
  CATEGORY_ORDER,
  SENTIMENT_LABELS,
  formatNumber,
  formatPct,
} from "@/lib/pba/formatters";
import { getPbaSentimentData } from "@/lib/pba/getPbaSentimentData";
import type {
  AggregatedRegionMetrics,
  Category,
  GroupBy,
  NewsOpinionItem,
  Sentiment,
  TerritorialMode,
} from "@/lib/pba/types";

export type GranularSelection = {
  mode: TerritorialMode;
  regionId: string;
  regionName: string;
};

type Props = {
  initialSelection?: GranularSelection | null;
  onBackToMap?: () => void;
};

export function GranularListeningDashboard({ initialSelection, onBackToMap }: Props) {
  const [items, setItems] = useState<NewsOpinionItem[]>([]);
  const [mode, setMode] = useState<TerritorialMode>(initialSelection?.mode ?? "municipality");
  const [regionId, setRegionId] = useState(initialSelection?.regionId ?? "la-plata");
  const [category, setCategory] = useState<Category | "all">("all");
  const [sentiment, setSentiment] = useState<Sentiment | "all">("all");
  const [fromDate, setFromDate] = useState("2026-05-01");
  const [toDate, setToDate] = useState("2026-05-31");
  const [search, setSearch] = useState("");

  useEffect(() => {
    void getPbaSentimentData().then(setItems);
  }, []);

  useEffect(() => {
    if (!initialSelection) return;
    setMode(initialSelection.mode);
    setRegionId(initialSelection.regionId);
  }, [initialSelection]);

  const groupBy: GroupBy = mode === "municipality" ? "municipalityId" : "electoralSectionId";
  const territoryOptions = useMemo(() => getTerritoryOptions(items, mode), [items, mode]);
  const territoryName = territoryOptions.find((item) => item.id === regionId)?.name ?? initialSelection?.regionName ?? regionId;
  const baseFilters = { category, sentiment, fromDate, toDate };
  const regionItems = useMemo(
    () =>
      filterSentimentItems(items, baseFilters).filter((item) =>
        mode === "municipality" ? item.municipalityId === regionId : item.electoralSectionId === regionId,
      ),
    [category, fromDate, items, mode, regionId, sentiment, toDate],
  );
  const metrics = useMemo(
    () =>
      regionItems.length
        ? aggregateSentiment(regionItems, { groupBy, category: "all", sentiment: "all" })[0]
        : emptyMetrics(regionId, territoryName, groupBy),
    [groupBy, regionId, regionItems, territoryName],
  );
  const siblingGroupBy: GroupBy = mode === "municipality" ? "municipalityId" : "municipalityId";
  const siblingRows = useMemo(() => {
    if (mode === "municipality") {
      return aggregateSentiment(filterSentimentItems(items, baseFilters), {
        groupBy: "municipalityId",
        category: "all",
        sentiment: "all",
      });
    }
    return aggregateSentiment(
      filterSentimentItems(items, baseFilters).filter((item) => item.electoralSectionId === regionId),
      { groupBy: siblingGroupBy, category: "all", sentiment: "all" },
    );
  }, [category, fromDate, items, mode, regionId, sentiment, siblingGroupBy, toDate]);
  const searchedNews = useMemo(() => {
    const query = normalize(search);
    const sorted = [...regionItems].sort((a, b) => new Date(b.publishedAt).getTime() - new Date(a.publishedAt).getTime());
    if (!query) return sorted;
    return sorted.filter((item) =>
      normalize(`${item.title} ${item.summary ?? ""} ${item.source ?? ""} ${CATEGORY_LABELS[item.category]}`).includes(query),
    );
  }, [regionItems, search]);
  const topCategory = useMemo(
    () => CATEGORY_ORDER.map((item) => metrics.categoryBreakdown[item]).sort((a, b) => b.totalItems - a.totalItems)[0],
    [metrics],
  );
  const mostNegativeCategory = useMemo(
    () => CATEGORY_ORDER.map((item) => metrics.categoryBreakdown[item]).sort((a, b) => b.negativePct - a.negativePct)[0],
    [metrics],
  );

  function clearFilters() {
    setCategory("all");
    setSentiment("all");
    setFromDate("2026-05-01");
    setToDate("2026-05-31");
    setSearch("");
  }

  return (
    <main className="granularPage">
      <header className="granularHero">
        <div className="granularHeroTop">
          <button type="button" className="granularBackButton" onClick={onBackToMap}>
            <ArrowLeft size={16} />
            Volver al mapa
          </button>
          <span>Escucha granular territorial</span>
        </div>
        <div>
          <h1>{territoryName}</h1>
          <p>
            Módulo de detalle para analizar noticias/opiniones por rubro, sentimiento y territorio. El filtro se aplica automáticamente desde el mapa y se puede cambiar acá.
          </p>
        </div>

        <section className="granularFilters" aria-label="Filtros de escucha granular">
          <div className="pbaModeToggle" role="group" aria-label="Modo territorial granular">
            {(["municipality", "electoralSection"] as TerritorialMode[]).map((option) => (
              <button
                key={option}
                type="button"
                className={option === mode ? "isActive" : ""}
                onClick={() => {
                  const nextOptions = getTerritoryOptions(items, option);
                  setMode(option);
                  setRegionId(nextOptions[0]?.id ?? "");
                }}
              >
                {option === "municipality" ? "Partido / municipio" : "Sección electoral"}
              </button>
            ))}
          </div>

          <div className="pbaField">
            <label htmlFor="granular-region">Territorio</label>
            <select id="granular-region" value={regionId} onChange={(event) => setRegionId(event.target.value)}>
              {territoryOptions.map((option) => (
                <option key={option.id} value={option.id}>
                  {option.name}
                </option>
              ))}
            </select>
          </div>

          <div className="pbaField">
            <label htmlFor="granular-category">Rubro</label>
            <select id="granular-category" value={category} onChange={(event) => setCategory(event.target.value as Category | "all")}>
              <option value="all">Todos</option>
              {CATEGORY_ORDER.map((item) => (
                <option key={item} value={item}>
                  {CATEGORY_LABELS[item]}
                </option>
              ))}
            </select>
          </div>

          <div className="pbaField">
            <label htmlFor="granular-sentiment">Sentimiento</label>
            <select id="granular-sentiment" value={sentiment} onChange={(event) => setSentiment(event.target.value as Sentiment | "all")}>
              <option value="all">Todos</option>
              {(["positiva", "media", "negativa"] as Sentiment[]).map((item) => (
                <option key={item} value={item}>
                  {SENTIMENT_LABELS[item]}
                </option>
              ))}
            </select>
          </div>

          <div className="pbaField">
            <label htmlFor="granular-from">Desde</label>
            <input id="granular-from" type="date" value={fromDate} onChange={(event) => setFromDate(event.target.value)} />
          </div>

          <div className="pbaField">
            <label htmlFor="granular-to">Hasta</label>
            <input id="granular-to" type="date" value={toDate} onChange={(event) => setToDate(event.target.value)} />
          </div>

          <button type="button" className="pbaGhostButton" onClick={clearFilters}>
            Limpiar filtros
          </button>
        </section>
      </header>

      <section className="granularKpiGrid">
        <MetricCard label="Imagen positiva" value={formatPct(metrics.positivePct)} note={`${formatNumber(metrics.positiveCount)} registros`} icon={<TrendingUp size={18} />} tone="positive" />
        <MetricCard label="Imagen media" value={formatPct(metrics.mediumPct)} note={`${formatNumber(metrics.mediumCount)} registros`} icon={<Layers size={18} />} tone="mixed" />
        <MetricCard label="Imagen negativa" value={formatPct(metrics.negativePct)} note={`${formatNumber(metrics.negativeCount)} registros`} icon={<TrendingDown size={18} />} tone="negative" />
        <MetricCard label="Opiniones analizadas" value={formatNumber(metrics.totalItems)} note="Territorio filtrado" icon={<BarChart3 size={18} />} tone="neutral" />
        <MetricCard label="Rubro principal" value={topCategory?.label ?? "Sin datos"} note={topCategory ? `${formatNumber(topCategory.totalItems)} registros` : "No disponible"} icon={<MapPin size={18} />} tone="neutral" />
        <MetricCard label="Rubro más negativo" value={mostNegativeCategory?.label ?? "Sin datos"} note={mostNegativeCategory ? `${formatPct(mostNegativeCategory.negativePct)} negativa` : "No disponible"} icon={<TrendingDown size={18} />} tone="negative" />
      </section>

      <section className="granularMainGrid">
        <section className="pbaPanel">
          <div className="pbaSectionHeader">
            <div>
              <span>Detalle por rubro</span>
              <h2>Rubros por sentimiento</h2>
            </div>
            <strong>{formatNumber(metrics.totalItems)}</strong>
          </div>
          <CategoryBreakdown metrics={metrics} />
        </section>

        <section className="pbaPanel">
          <div className="pbaSectionHeader">
            <div>
              <span>Búsqueda interna</span>
              <h2>Contenido del territorio</h2>
            </div>
            <strong>{formatNumber(searchedNews.length)}</strong>
          </div>
          <label className="granularSearch">
            <Search size={16} />
            <input value={search} onChange={(event) => setSearch(event.target.value)} placeholder="Buscar por título, fuente o rubro..." />
          </label>
          <NewsList items={searchedNews} title={`Noticias/opiniones de ${territoryName}`} limit={12} />
        </section>
      </section>

      <section className="granularMainGrid">
        <RegionRankingTable rows={siblingRows} selectedRegionId={regionId} onSelectRegion={(id) => setRegionId(id)} />
        <NewsList items={searchedNews} title="Opiniones recientes del filtro granular" limit={10} />
      </section>
    </main>
  );
}

function MetricCard({
  label,
  value,
  note,
  icon,
  tone,
}: {
  label: string;
  value: string;
  note: string;
  icon: React.ReactNode;
  tone: "positive" | "mixed" | "negative" | "neutral";
}) {
  return (
    <article className={`pbaKpiCard ${tone}`}>
      <div className="pbaKpiIcon">{icon}</div>
      <div>
        <span>{label}</span>
        <strong>{value}</strong>
        <p>{note}</p>
      </div>
    </article>
  );
}

function getTerritoryOptions(items: NewsOpinionItem[], mode: TerritorialMode) {
  const map = new Map<string, string>();
  for (const item of items) {
    if (mode === "municipality") map.set(item.municipalityId, item.municipalityName);
    else map.set(item.electoralSectionId, item.electoralSectionName);
  }
  return Array.from(map.entries())
    .map(([id, name]) => ({ id, name }))
    .sort((a, b) => a.name.localeCompare(b.name, "es"));
}

function normalize(value: string) {
  return value
    .normalize("NFD")
    .replace(/[\u0300-\u036f]/g, "")
    .toLowerCase()
    .trim();
}
