export type Sentiment = "positiva" | "media" | "negativa";

export type Category =
  | "seguridad"
  | "transporte"
  | "politica_municipal"
  | "transito"
  | "educacion"
  | "vivienda"
  | "inflacion"
  | "salud";

export type TerritorialMode = "municipality" | "electoralSection";

export type GroupBy = "municipalityId" | "electoralSectionId";

export type NewsOpinionItem = {
  id: string;
  title: string;
  summary?: string;
  source?: string;
  url?: string;
  publishedAt: string;
  municipalityId: string;
  municipalityName: string;
  electoralSectionId: string;
  electoralSectionName: string;
  category: Category;
  sentiment: Sentiment;
  sentimentScore?: number;
};

export type CategoryMetrics = {
  category: Category;
  label: string;
  totalItems: number;
  positiveCount: number;
  mediumCount: number;
  negativeCount: number;
  positivePct: number;
  mediumPct: number;
  negativePct: number;
};

export type AggregatedRegionMetrics = {
  regionId: string;
  regionName: string;
  groupBy: GroupBy;
  totalItems: number;
  positiveCount: number;
  mediumCount: number;
  negativeCount: number;
  positivePct: number;
  mediumPct: number;
  negativePct: number;
  netImage: number;
  categoryBreakdown: Record<Category, CategoryMetrics>;
  items: NewsOpinionItem[];
};

export type SentimentFilters = {
  category?: Category | "all";
  sentiment?: Sentiment | "all";
  fromDate?: string;
  toDate?: string;
};

export type MapRegionProperties = {
  id: string;
  name: string;
  municipality_name?: string;
  municipality_id?: string;
  electoral_section_id?: string;
  electoral_section_name?: string;
};

export type PolygonCoordinates = number[][][];
export type MultiPolygonCoordinates = number[][][][];

export type MapRegionFeature = {
  type: "Feature";
  properties: MapRegionProperties;
  geometry: {
    type: "Polygon" | "MultiPolygon";
    coordinates: PolygonCoordinates | MultiPolygonCoordinates;
  };
};

export type MapFeatureCollection = {
  type: "FeatureCollection";
  features: MapRegionFeature[];
  metadata?: Record<string, unknown>;
};

export type RankingSortKey = "positivePct" | "negativePct" | "totalItems" | "netImage";
