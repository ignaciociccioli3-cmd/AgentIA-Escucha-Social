import type { AggregatedRegionMetrics } from "@/lib/pba/types";

export const POSITIVE_START_GREEN = 25;
export const POSITIVE_STRONG_GREEN = 50;
export const NEGATIVE_STRONG_RED = 50;

export const REGION_COLORS = {
  noData: "#e5e7eb",
  positiveModerate: "#8fd8b1",
  positiveStrong: "#16a765",
  negativeModerate: "#f1a7a1",
  negativeStrong: "#d84a3f",
  mixed: "#ece6c8",
  stroke: "#1f2933",
  selectedFill: "#2563eb",
  selectedStroke: "#0f172a",
};

export function getRegionColor(metrics?: AggregatedRegionMetrics | null) {
  if (!metrics || metrics.totalItems === 0) return REGION_COLORS.noData;
  if (metrics.positivePct >= POSITIVE_STRONG_GREEN && metrics.positivePct >= metrics.negativePct) {
    return REGION_COLORS.positiveStrong;
  }
  if (metrics.positivePct >= POSITIVE_START_GREEN && metrics.positivePct >= metrics.negativePct) {
    return REGION_COLORS.positiveModerate;
  }
  if (metrics.negativePct > metrics.positivePct && metrics.negativePct >= NEGATIVE_STRONG_RED) {
    return REGION_COLORS.negativeStrong;
  }
  if (metrics.negativePct > metrics.positivePct) {
    return REGION_COLORS.negativeModerate;
  }
  return REGION_COLORS.mixed;
}

export function getRegionTone(metrics?: AggregatedRegionMetrics | null) {
  if (!metrics || metrics.totalItems === 0) return "Sin datos";
  if (metrics.positivePct >= POSITIVE_STRONG_GREEN && metrics.positivePct >= metrics.negativePct) {
    return "Positiva alta";
  }
  if (metrics.positivePct >= POSITIVE_START_GREEN && metrics.positivePct >= metrics.negativePct) {
    return "Positiva moderada";
  }
  if (metrics.negativePct > metrics.positivePct) return "Negativa";
  return "Media / mixta";
}
