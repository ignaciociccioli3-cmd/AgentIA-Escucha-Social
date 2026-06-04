"use client";

import { FilterX, MessageSquareText } from "lucide-react";
import { useEffect, useMemo, useState } from "react";
import { CategoryBreakdown } from "@/components/pba-dashboard/CategoryBreakdown";
import { NewsList } from "@/components/pba-dashboard/NewsList";
import {
  buildMetrics,
  emptyMetrics,
  filterSentimentItems,
} from "@/lib/pba/aggregateSentiment";
import {
  CATEGORY_LABELS,
  CATEGORY_ORDER,
  SENTIMENT_LABELS,
  TERRITORIAL_MODE_LABELS,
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

export type GranularDetailSelection = {
  mode: TerritorialMode;
  regionId: string;
  regionName: string;
};

type Props = {
  initialSelection: GranularDetailSelection | null;
};

type TerritoryOption = {
  id: string;
  name: string;
  electoralSectionId?: string;
  electoralSectionName?: string;
};

const DEFAULT_FROM_DATE = "2026-05-01";
const DEFAULT_TO_DATE = "2026-05-31";
const DEFAULT_MUNICIPALITY_ID = "merlo";
const DEFAULT_SECTION_ID = "primera";

export function PbaGranularListeningDashboard({ initialSelection }: Props) {
  const [items, setItems] = useState<NewsOpinionItem[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [mode, setMode] = useState<TerritorialMode>(initialSelection?.mode ?? "municipality");
  const [selectedRegionId, setSelectedRegionId] = useState(initialSelection?.regionId ?? "");
  const [category, setCategory] = useState<Category | "all">("all");
  const [sentiment, setSentiment] = useState<Sentiment | "all">("all");
  const [fromDate, setFromDate] = useState(DEFAULT_FROM_DATE);
  const [toDate, setToDate] = useState(DEFAULT_TO_DATE);

  useEffect(() => {
    void loadData();
  }, []);

  useEffect(() => {
    if (!initialSelection) return;
    setMode(initialSelection.mode);
    setSelectedRegionId(initialSelection.regionId);
  }, [initialSelection]);

  const groupBy: GroupBy = mode === "municipality" ? "municipalityId" : "electoralSectionId";
  const territoryOptions = useMemo(() => getTerritoryOptions(items, mode), [items, mode]);
  const selectedOption = useMemo(
    () => territoryOptions.find((territory) => territory.id === selectedRegionId),
    [selectedRegionId, territoryOptions],
  );

  useEffect(() => {
    if (territoryOptions.length === 0) return;
    if (selectedRegionId && territoryOptions.some((territory) => territory.id === selectedRegionId)) return;

    const defaultId = mode === "municipality" ? DEFAULT_MUNICIPALITY_ID : DEFAULT_SECTION_ID;
    const defaultTerritory = territoryOptions.find((territory) => territory.id === defaultId) ?? territoryOptions[0];
    setSelectedRegionId(defaultTerritory.id);
  }, [mode, selectedRegionId, territoryOptions]);

  const filteredItems = useMemo(
    () => filterSentimentItems(items, { category, sentiment, fromDate, toDate }),
    [category, fromDate, items, sentiment, toDate],
  );

  const selectedTerritoryItems = useMemo(
    () => filteredItems.filter((item) => getItemRegionId(item, groupBy) === selectedRegionId),
    [filteredItems, groupBy, selectedRegionId],
  );

  const selectedMetrics = useMemo(() => {
    const regionName = selectedOption?.name ?? initialSelection?.regionName ?? "Seleccioná un territorio";
    if (!selectedRegionId) return emptyMetrics("sin-seleccion", regionName, groupBy);
    if (selectedTerritoryItems.length === 0) return emptyMetrics(selectedRegionId, regionName, groupBy);
    return buildMetrics(selectedRegionId, selectedTerritoryItems, groupBy);
  }, [groupBy, initialSelection?.regionName, selectedOption?.name, selectedRegionId, selectedTerritoryItems]);

  const recentNews = useMemo(
    () =>
      [...selectedTerritoryItems].sort(
        (a, b) => new Date(b.publishedAt).getTime() - new Date(a.publishedAt).getTime(),
      ),
    [selectedTerritoryItems],
  );

  const topCategory = useMemo(() => getTopCategory(selectedMetrics, "totalItems"), [selectedMetrics]);
  const negativeCategory = useMemo(() => getTopCategory(selectedMetrics, "negativePct"), [selectedMetrics]);

  async function loadData() {
    setLoading(true);
    setError(null);
    try {
      setItems(await getPbaSentimentData());
    } catch (err) {
      setError(err instanceof Error ? err.message : "No se pudo cargar la escucha granular");
    } finally {
      setLoading(false);
    }
  }

  function clearFilters() {
    setCategory("all");
    setSentiment("all");
    setFromDate(DEFAULT_FROM_DATE);
    setToDate(DEFAULT_TO_DATE);
  }

  function handleModeChange(value: TerritorialMode) {
    setMode(value);
    const defaultId = value === "municipality" ? DEFAULT_MUNICIPALITY_ID : DEFAULT_SECTION_ID;
    setSelectedRegionId(defaultId);
  }

  function selectTerritory(regionId: string) {
    setSelectedRegionId(regionId);
  }

  if (loading) {
    return (
      <main className="pbaPage">
        <div className="pbaLoading">
          <MessageSquareText size={22} />
          Cargando escucha territorial...
        </div>
      </main>
    );
  }

  if (error) {
    return (
      <main className="pbaPage">
        <div className="pbaError">
          <FilterX size={22} />
          <div>
            <strong>Error al cargar escucha granular</strong>
            <p>{error}</p>
          </div>
        </div>
      </main>
    );
  }

  return (
    <main className="pbaPage granularPage">
      <header className="pbaHero granularHero">
        <div className="pbaHeroText">
          <h1>Escucha granular de {selectedMetrics.regionName}</h1>
          <p>
            Lectura fina por localidad, partido o sección electoral. El filtro se aplica desde el mapa y puede cambiarse
            desde este módulo.
          </p>
        </div>

        <section className="pbaFilters granularFilters" aria-label="Filtros de escucha granular">
          <div className="pbaModeToggle" role="group" aria-label="Modo territorial">
            {(["municipality", "electoralSection"] as TerritorialMode[]).map((option) => (
              <button
                key={option}
                type="button"
                className={option === mode ? "isActive" : ""}
                onClick={() => handleModeChange(option)}
              >
                {TERRITORIAL_MODE_LABELS[option]}
              </button>
            ))}
          </div>

          <div className="pbaField granularTerritoryField">
            <label htmlFor="granular-territory">Territorio</label>
            <select
              id="granular-territory"
              value={selectedRegionId}
              onChange={(event) => selectTerritory(event.target.value)}
            >
              {territoryOptions.map((territory) => (
                <option key={territory.id} value={territory.id}>
                  {territory.name}
                </option>
              ))}
            </select>
          </div>

          <div className="pbaField">
            <label htmlFor="granular-category">Rubro</label>
            <select
              id="granular-category"
              value={category}
              onChange={(event) => setCategory(event.target.value as Category | "all")}
            >
              <option value="all">Todos los rubros</option>
              {CATEGORY_ORDER.map((item) => (
                <option key={item} value={item}>
                  {CATEGORY_LABELS[item]}
                </option>
              ))}
            </select>
          </div>

          <div className="pbaField">
            <label htmlFor="granular-sentiment">Sentimiento</label>
            <select
              id="granular-sentiment"
              value={sentiment}
              onChange={(event) => setSentiment(event.target.value as Sentiment | "all")}
            >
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
            <input
              id="granular-from"
              type="date"
              value={fromDate}
              onChange={(event) => setFromDate(event.target.value)}
            />
          </div>

          <div className="pbaField">
            <label htmlFor="granular-to">Hasta</label>
            <input id="granular-to" type="date" value={toDate} onChange={(event) => setToDate(event.target.value)} />
          </div>

          <button type="button" className="pbaGhostButton" onClick={clearFilters}>
            <FilterX size={16} />
            Limpiar filtros
          </button>
        </section>
      </header>

      <section className="pbaKpiGrid" aria-label="Indicadores de escucha granular">
        <GranularKpiCard
          label="Imagen positiva"
          value={formatPct(selectedMetrics.positivePct)}
          note={`${formatNumber(selectedMetrics.positiveCount)} registros positivos`}
          tone="positive"
        />
        <GranularKpiCard
          label="Imagen media"
          value={formatPct(selectedMetrics.mediumPct)}
          note={`${formatNumber(selectedMetrics.mediumCount)} registros medios`}
          tone="mixed"
        />
        <GranularKpiCard
          label="Imagen negativa"
          value={formatPct(selectedMetrics.negativePct)}
          note={`${formatNumber(selectedMetrics.negativeCount)} registros negativos`}
          tone="negative"
        />
        <GranularKpiCard
          label="Noticias/opiniones"
          value={formatNumber(selectedMetrics.totalItems)}
          note="Filtro territorial aplicado"
          tone="neutral"
        />
        <GranularKpiCard
          label="Rubro principal"
          value={topCategory?.label ?? "Sin datos"}
          note={topCategory ? `${formatNumber(topCategory.totalItems)} registros` : "No disponible"}
          tone="positive"
        />
        <GranularKpiCard
          label="Rubro más negativo"
          value={negativeCategory?.label ?? "Sin datos"}
          note={negativeCategory ? `${formatPct(negativeCategory.negativePct)} negativa` : "No disponible"}
          tone="negative"
        />
        <article className="pbaKpiBreakdownCard">
          <div className="pbaSectionHeader">
            <div>
              <span>Breakdown territorial</span>
              <h2>Rubros por sentimiento</h2>
            </div>
            <strong>{formatNumber(selectedMetrics.totalItems)}</strong>
          </div>
          <CategoryBreakdown metrics={selectedMetrics} />
        </article>
      </section>

      <section className="granularNewsGrid">
        <NewsList items={recentNews} title={`Noticias/opiniones de ${selectedMetrics.regionName}`} limit={20} />
      </section>
    </main>
  );
}

function GranularKpiCard({
  label,
  value,
  note,
  tone,
}: {
  label: string;
  value: string;
  note: string;
  tone: "positive" | "mixed" | "negative" | "neutral";
}) {
  return (
    <article className={`pbaKpiCard ${tone}`}>
      <div>
        <span>{label}</span>
        <strong>{value}</strong>
        <p>{note}</p>
      </div>
    </article>
  );
}

function getTerritoryOptions(items: NewsOpinionItem[], mode: TerritorialMode): TerritoryOption[] {
  const territories = new Map<string, TerritoryOption>();

  for (const item of items) {
    if (mode === "municipality") {
      territories.set(item.municipalityId, {
        id: item.municipalityId,
        name: item.municipalityName,
        electoralSectionId: item.electoralSectionId,
        electoralSectionName: item.electoralSectionName,
      });
    } else {
      territories.set(item.electoralSectionId, {
        id: item.electoralSectionId,
        name: item.electoralSectionName,
      });
    }
  }

  return Array.from(territories.values()).sort((a, b) => a.name.localeCompare(b.name, "es"));
}

function getItemRegionId(item: NewsOpinionItem, groupBy: GroupBy) {
  return groupBy === "municipalityId" ? item.municipalityId : item.electoralSectionId;
}

function getTopCategory(metrics: AggregatedRegionMetrics, sortKey: "totalItems" | "negativePct") {
  return Object.values(metrics.categoryBreakdown)
    .filter((item) => item.totalItems > 0)
    .sort((a, b) => {
      if (sortKey === "totalItems") return b.totalItems - a.totalItems;
      if (b.negativePct !== a.negativePct) return b.negativePct - a.negativePct;
      return b.totalItems - a.totalItems;
    })[0];
}
