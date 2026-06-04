import { REGION_COLORS } from "@/lib/pba/getRegionColor";

const items = [
  ["Sin datos", REGION_COLORS.noData],
  ["Negativa", REGION_COLORS.negativeModerate],
  ["Media / mixta", REGION_COLORS.mixed],
  ["Positiva moderada", REGION_COLORS.positiveModerate],
  ["Positiva alta", REGION_COLORS.positiveStrong],
] as const;

export function MapLegend() {
  return (
    <div className="pbaMapLegend" aria-label="Leyenda del mapa">
      {items.map(([label, color]) => (
        <span key={label}>
          <i style={{ background: color }} />
          {label}
        </span>
      ))}
    </div>
  );
}
