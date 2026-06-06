"use client";

import { AlertTriangle, Database, Play } from "lucide-react";
import { useEffect, useMemo, useState } from "react";
import { DashboardFilters } from "@/components/pba-dashboard/DashboardFilters";
import { KpiCards } from "@/components/pba-dashboard/KpiCards";
import { NewsList } from "@/components/pba-dashboard/NewsList";
import { PbaMap } from "@/components/pba-dashboard/PbaMap";
import { RegionDetailPanel } from "@/components/pba-dashboard/RegionDetailPanel";
import { RegionRankingTable } from "@/components/pba-dashboard/RegionRankingTable";
import {
  aggregateSentiment,
  buildProvinceMetrics,
  emptyMetrics,
  filterSentimentItems,
} from "@/lib/pba/aggregateSentiment";
import { fetchJson } from "@/lib/api";
import { getPbaSentimentData } from "@/lib/pba/getPbaSentimentData";
import type {
  AggregatedRegionMetrics,
  Category,
  GroupBy,
  MapFeatureCollection,
  MapRegionFeature,
  NewsOpinionItem,
  Sentiment,
  TerritorialMode,
} from "@/lib/pba/types";

type Props = {
  onOpenGranularDetail?: (selection: {
    mode: TerritorialMode;
    regionId: string;
    regionName: string;
  }) => void;
};

export function PbaSentimentDashboard({ onOpenGranularDetail }: Props) {
  const [mode, setMode] = useState<TerritorialMode>("electoralSection");
  const [category, setCategory] = useState<Category | "all">("all");
  const [sentiment, setSentiment] = useState<Sentiment | "all">("all");
  const [fromDate, setFromDate] = useState("2026-05-01");
  const [toDate, setToDate] = useState("2026-05-31");
  const [search, setSearch] = useState("");
  const [selectedRegionId, setSelectedRegionId] = useState<string | null>(null);
  const [selectedRegionName, setSelectedRegionName] = useState<string | null>(null);
  const [items, setItems] = useState<NewsOpinionItem[]>([]);
  const [partidoFeatures, setPartidoFeatures] = useState<MapRegionFeature[]>([]);
  const [sectionFeatures, setSectionFeatures] = useState<MapRegionFeature[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [runningBrightData, setRunningBrightData] = useState(false);
  const [brightDataError, setBrightDataError] = useState<string | null>(null);

  useEffect(() => {
    void loadDashboardData();
  }, []);

  const groupBy: GroupBy = mode === "municipality" ? "municipalityId" : "electoralSectionId";
  const activeFeatures = mode === "municipality" ? partidoFeatures : sectionFeatures;
  const filteredItems = useMemo(
    () => filterSentimentItems(items, { category, sentiment, fromDate, toDate }),
    [category, fromDate, items, sentiment, toDate],
  );
  const metrics = useMemo(
    () => aggregateSentiment(items, { groupBy, category, sentiment, fromDate, toDate }),
    [category, fromDate, groupBy, items, sentiment, toDate],
  );
  const provinceMetrics = useMemo(
    () => buildProvinceMetrics(items, { category, sentiment, fromDate, toDate }),
    [category, fromDate, items, sentiment, toDate],
  );
  const metricsByRegion = useMemo(
    () => new Map(metrics.map((item) => [item.regionId, item])),
    [metrics],
  );
  const regionOptions = useMemo(() => getRegionOptions(activeFeatures, mode), [activeFeatures, mode]);
  const searchedRegionIds = useMemo(() => {
    const query = normalize(search);
    if (!query) return null;
    return new Set(
      regionOptions
        .filter((region) => normalize(region.name).includes(query))
        .map((region) => region.id),
    );
  }, [regionOptions, search]);
  const visibleMetrics = useMemo(() => {
    if (!searchedRegionIds) return metrics;
    return metrics.filter((row) => searchedRegionIds.has(row.regionId));
  }, [metrics, searchedRegionIds]);

  useEffect(() => {
    if (regionOptions.length === 0) return;
    const currentStillExists = selectedRegionId && regionOptions.some((region) => region.id === selectedRegionId);
    if (currentStillExists) return;
    const nextWithData = metrics[0];
    if (nextWithData) {
      setSelectedRegionId(nextWithData.regionId);
      setSelectedRegionName(nextWithData.regionName);
      return;
    }
    const nextRegion = regionOptions[0];
    setSelectedRegionId(nextRegion.id);
    setSelectedRegionName(nextRegion.name);
  }, [metrics, regionOptions, selectedRegionId]);

  const selectedMetrics = useMemo(() => {
    if (!selectedRegionId) {
      return emptyMetrics("sin-seleccion", "Seleccioná una zona", groupBy);
    }
    const fromMetrics = metricsByRegion.get(selectedRegionId);
    if (fromMetrics) return fromMetrics;
    const fallbackName =
      selectedRegionName ?? regionOptions.find((region) => region.id === selectedRegionId)?.name ?? selectedRegionId;
    return emptyMetrics(selectedRegionId, fallbackName, groupBy);
  }, [groupBy, metricsByRegion, regionOptions, selectedRegionId, selectedRegionName]);

  const recentNews = useMemo(
    () => [...filteredItems].sort((a, b) => new Date(b.publishedAt).getTime() - new Date(a.publishedAt).getTime()),
    [filteredItems],
  );

  const bestRegion = useMemo(() => bestBy(metrics, "positivePct"), [metrics]);
  const worstRegion = useMemo(() => bestBy(metrics, "negativePct"), [metrics]);

  async function loadDashboardData() {
    setLoading(true);
    setError(null);
    try {
      const [partidos, secciones, sentimentItems] = await Promise.all([
        fetchGeoJson("/data/geo/pba_partidos.geojson"),
        fetchGeoJson("/data/geo/pba_secciones_electorales.geojson"),
        getPbaSentimentData(),
      ]);
      setPartidoFeatures(partidos.features.filter((f) => !f.properties.id.startsWith("islas-")));
      setSectionFeatures(secciones.features);
      setItems(sentimentItems);
    } catch (err) {
      setError(err instanceof Error ? err.message : "No se pudo cargar el dashboard territorial");
    } finally {
      setLoading(false);
    }
  }

  function clearFilters() {
    setCategory("all");
    setSentiment("all");
    setFromDate("2026-05-01");
    setToDate("2026-05-31");
    setSearch("");
  }

  function selectRegion(regionId: string, regionName: string) {
    setSelectedRegionId(regionId);
    setSelectedRegionName(regionName);
  }

  async function runBrightDataUpdate() {
    setRunningBrightData(true);
    setBrightDataError(null);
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
      await loadDashboardData();
    } catch (err) {
      setBrightDataError(err instanceof Error ? err.message : "No se pudo actualizar Bright Data");
    } finally {
      setRunningBrightData(false);
    }
  }

  if (loading) {
    return (
      <main className="pbaPage">
        <div className="pbaLoading">
          <Database size={22} />
          Cargando mapa y datos territoriales...
        </div>
      </main>
    );
  }

  if (error) {
    return (
      <main className="pbaPage">
        <div className="pbaError">
          <AlertTriangle size={24} />
          <div>
            <strong>Error al cargar el dashboard</strong>
            <p>{error}</p>
          </div>
        </div>
      </main>
    );
  }

  return (
    <main className="pbaPage">
      <header className="pbaHero">
        <div className="pbaHeroTop">
          <div className="pbaHeroText">
            <h1>Dashboard de Imagen Pública - PBA</h1>
            <p>Análisis territorial de noticias y opinión por rubro, sentimiento y sección electoral.</p>
          </div>
          <div className="pbaHeaderActions">
            {brightDataError ? <span className="pbaInlineError">{brightDataError}</span> : null}
            <button type="button" className="pbaBrightDataButton" onClick={runBrightDataUpdate} disabled={runningBrightData}>
              <Play size={16} />
              {runningBrightData ? "Procesando" : "Actualizar Bright Data"}
            </button>
          </div>
        </div>
        <DashboardFilters
          mode={mode}
          category={category}
          sentiment={sentiment}
          fromDate={fromDate}
          toDate={toDate}
          search={search}
          onModeChange={(value) => {
            setMode(value);
            setSelectedRegionId(null);
            setSelectedRegionName(null);
          }}
          onCategoryChange={setCategory}
          onSentimentChange={setSentiment}
          onFromDateChange={setFromDate}
          onToDateChange={setToDate}
          onSearchChange={setSearch}
          onClear={clearFilters}
        />
      </header>

      <KpiCards province={provinceMetrics} best={bestRegion} worst={worstRegion} />

      <section className="pbaMainGrid">
        <div className="pbaMapCard">
          <PbaMap
            municipioFeatures={partidoFeatures}
            sectionFeatures={sectionFeatures}
            mode={mode}
            onModeChange={(value) => {
              setMode(value);
              setSelectedRegionId(null);
              setSelectedRegionName(null);
            }}
            metricsByRegion={metricsByRegion}
            selectedRegionId={selectedRegionId}
            onSelectRegion={selectRegion}
          />
        </div>
        <RegionDetailPanel
          metrics={selectedMetrics}
          onOpenDetail={() =>
            onOpenGranularDetail?.({
              mode,
              regionId: selectedMetrics.regionId,
              regionName: selectedMetrics.regionName,
            })
          }
        />
      </section>

      <section className="pbaBelowGrid">
        <RegionRankingTable rows={visibleMetrics} selectedRegionId={selectedRegionId} onSelectRegion={selectRegion} />
        <NewsList items={recentNews} title="Noticias/opiniones recientes filtradas" limit={10} />
      </section>
    </main>
  );
}

async function fetchGeoJson(path: string): Promise<MapFeatureCollection> {
  const response = await fetch(path);
  if (!response.ok) throw new Error(`No se pudo cargar ${path}`);
  return (await response.json()) as MapFeatureCollection;
}

function getRegionOptions(features: MapRegionFeature[], mode: TerritorialMode) {
  const regions = new Map<string, string>();
  for (const feature of features) {
    const id =
      mode === "municipality"
        ? feature.properties.id
        : feature.properties.electoral_section_id ?? feature.properties.id;
    const name =
      mode === "municipality"
        ? feature.properties.municipality_name ?? feature.properties.name
        : feature.properties.electoral_section_name ?? feature.properties.name;
    regions.set(id, name);
  }
  return Array.from(regions.entries()).map(([id, name]) => ({ id, name }));
}

function bestBy(metrics: AggregatedRegionMetrics[], key: "positivePct" | "negativePct") {
  return metrics.filter((item) => item.totalItems > 0).sort((a, b) => b[key] - a[key])[0];
}

function normalize(value: string) {
  return value
    .normalize("NFD")
    .replace(/[\u0300-\u036f]/g, "")
    .toLowerCase()
    .trim();
}
