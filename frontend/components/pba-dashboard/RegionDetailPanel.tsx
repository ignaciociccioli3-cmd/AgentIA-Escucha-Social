import { ArrowRight, MapPin, MessageSquareText } from "lucide-react";
import { CategoryBreakdown } from "@/components/pba-dashboard/CategoryBreakdown";
import { formatNumber, formatPct } from "@/lib/pba/formatters";
import { getRegionTone } from "@/lib/pba/getRegionColor";
import type { AggregatedRegionMetrics } from "@/lib/pba/types";

type Props = {
  metrics: AggregatedRegionMetrics;
  onOpenDetail?: () => void;
};

export function RegionDetailPanel({ metrics, onOpenDetail }: Props) {
  return (
    <aside className="pbaDetailPanel" aria-label="Detalle de zona seleccionada">
      <div className="pbaPanelTitle">
        <div>
          <span>Zona seleccionada</span>
          <h2>{metrics.regionName}</h2>
        </div>
        {onOpenDetail ? (
          <button type="button" className="pbaDetailButton pbaDetailButtonTop" onClick={onOpenDetail}>
            Ver detalle granular
            <ArrowRight size={16} />
          </button>
        ) : (
          <MapPin size={20} />
        )}
      </div>

      <div className="pbaDetailTone">
        <strong>{getRegionTone(metrics)}</strong>
        <span>
          <MessageSquareText size={15} />
          {formatNumber(metrics.totalItems)} noticias/opiniones
        </span>
      </div>

      <div className="pbaSentimentGrid">
        <div>
          <span>Positiva</span>
          <strong className="positiveText">{formatPct(metrics.positivePct)}</strong>
          <small>{formatNumber(metrics.positiveCount)}</small>
        </div>
        <div>
          <span>Media</span>
          <strong>{formatPct(metrics.mediumPct)}</strong>
          <small>{formatNumber(metrics.mediumCount)}</small>
        </div>
        <div>
          <span>Negativa</span>
          <strong className="negativeText">{formatPct(metrics.negativePct)}</strong>
          <small>{formatNumber(metrics.negativeCount)}</small>
        </div>
      </div>

      <CategoryBreakdown metrics={metrics} compact />

    </aside>
  );
}
