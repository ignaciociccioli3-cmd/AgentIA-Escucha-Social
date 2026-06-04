import { CategoryBreakdown } from "@/components/pba-dashboard/CategoryBreakdown";
import { formatNumber, formatPct } from "@/lib/pba/formatters";
import type { AggregatedRegionMetrics } from "@/lib/pba/types";

type Props = {
  province: AggregatedRegionMetrics;
  best?: AggregatedRegionMetrics;
  worst?: AggregatedRegionMetrics;
};

export function KpiCards({ province, best, worst }: Props) {
  const items = [
    {
      label: "Imagen positiva provincial",
      value: formatPct(province.positivePct),
      note: `${formatNumber(province.positiveCount)} registros positivos`,
      tone: "positive",
    },
    {
      label: "Imagen media provincial",
      value: formatPct(province.mediumPct),
      note: `${formatNumber(province.mediumCount)} registros medios`,
      tone: "mixed",
    },
    {
      label: "Imagen negativa provincial",
      value: formatPct(province.negativePct),
      note: `${formatNumber(province.negativeCount)} registros negativos`,
      tone: "negative",
    },
    {
      label: "Noticias/opiniones analizadas",
      value: formatNumber(province.totalItems),
      note: "Dataset territorial filtrado",
      tone: "neutral",
    },
    {
      label: "Zona con mejor imagen",
      value: best?.regionName ?? "Sin datos",
      note: best ? `${formatPct(best.positivePct)} positiva` : "No disponible",
      tone: "positive",
    },
    {
      label: "Zona con peor imagen",
      value: worst?.regionName ?? "Sin datos",
      note: worst ? `${formatPct(worst.negativePct)} negativa` : "No disponible",
      tone: "negative",
    },
  ];

  return (
    <section className="pbaKpiGrid" aria-label="Indicadores provinciales">
      {items.map((item) => (
        <article className={`pbaKpiCard ${item.tone}`} key={item.label}>
          <div>
            <span>{item.label}</span>
            <strong>{item.value}</strong>
            <p>{item.note}</p>
          </div>
        </article>
      ))}
      <article className="pbaKpiBreakdownCard">
        <div className="pbaSectionHeader">
          <div>
            <span>Breakdown provincial</span>
            <h2>Rubros por sentimiento</h2>
          </div>
          <strong>{formatNumber(province.totalItems)}</strong>
        </div>
        <CategoryBreakdown metrics={province} />
      </article>
    </section>
  );
}
