import { CATEGORY_ORDER } from "@/lib/pba/formatters";
import { formatNumber, formatPct } from "@/lib/pba/formatters";
import type { AggregatedRegionMetrics } from "@/lib/pba/types";

type Props = {
  metrics: AggregatedRegionMetrics;
  compact?: boolean;
};

export function CategoryBreakdown({ metrics, compact = false }: Props) {
  return (
    <div className={compact ? "pbaCategoryList compact" : "pbaCategoryList"}>
      {CATEGORY_ORDER.map((category) => {
        const item = metrics.categoryBreakdown[category];
        return (
          <article key={category} className="pbaCategoryCard">
            <div className="pbaCategoryHeader">
              <strong>{item.label}</strong>
              <span>{formatNumber(item.totalItems)}</span>
            </div>
            <div className="pbaStackedBar" aria-label={`${item.label}: ${formatPct(item.positivePct)} positiva, ${formatPct(item.mediumPct)} media, ${formatPct(item.negativePct)} negativa`}>
              <i className="positive" style={{ width: `${item.positivePct}%` }} />
              <i className="medium" style={{ width: `${item.mediumPct}%` }} />
              <i className="negative" style={{ width: `${item.negativePct}%` }} />
            </div>
            <div className="pbaCategoryPercents">
              <span className="positiveText">{formatPct(item.positivePct)}</span>
              <span>{formatPct(item.mediumPct)}</span>
              <span className="negativeText">{formatPct(item.negativePct)}</span>
            </div>
          </article>
        );
      })}
    </div>
  );
}
