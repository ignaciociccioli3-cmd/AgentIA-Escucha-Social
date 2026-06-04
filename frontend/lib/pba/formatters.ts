import type { Category, Sentiment, TerritorialMode } from "@/lib/pba/types";

export const CATEGORY_LABELS: Record<Category, string> = {
  seguridad: "Seguridad",
  transporte: "Transporte",
  politica_municipal: "Política municipal",
  transito: "Tránsito",
  educacion: "Educación",
  vivienda: "Vivienda",
  inflacion: "Inflación",
  salud: "Salud",
};

export const CATEGORY_ORDER: Category[] = [
  "seguridad",
  "transporte",
  "politica_municipal",
  "transito",
  "educacion",
  "vivienda",
  "inflacion",
  "salud",
];

export const SENTIMENT_LABELS: Record<Sentiment, string> = {
  positiva: "Positiva",
  media: "Media",
  negativa: "Negativa",
};

export const TERRITORIAL_MODE_LABELS: Record<TerritorialMode, string> = {
  municipality: "Localidad / partido",
  electoralSection: "Sección electoral",
};

export function formatPct(value: number) {
  if (!Number.isFinite(value)) return "0%";
  return `${Math.round(value)}%`;
}

export function formatNumber(value: number) {
  return new Intl.NumberFormat("es-AR").format(value);
}

export function formatDate(value: string) {
  return new Intl.DateTimeFormat("es-AR", {
    day: "2-digit",
    month: "short",
    year: "numeric",
  }).format(new Date(value));
}

export function categoryLabel(category: Category) {
  return CATEGORY_LABELS[category];
}
