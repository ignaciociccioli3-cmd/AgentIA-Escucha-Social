import {
  CATEGORY_LABELS,
  CATEGORY_ORDER,
} from "@/lib/pba/formatters";
import type {
  AggregatedRegionMetrics,
  Category,
  CategoryMetrics,
  GroupBy,
  NewsOpinionItem,
  Sentiment,
  SentimentFilters,
} from "@/lib/pba/types";

type AggregateOptions = SentimentFilters & {
  groupBy: GroupBy;
};

const ZERO_COUNTS = {
  positiveCount: 0,
  mediumCount: 0,
  negativeCount: 0,
};

export function filterSentimentItems(items: NewsOpinionItem[], filters: SentimentFilters) {
  const fromTime = filters.fromDate ? startOfDay(filters.fromDate).getTime() : null;
  const toTime = filters.toDate ? endOfDay(filters.toDate).getTime() : null;

  return items.filter((item) => {
    if (filters.category && filters.category !== "all" && item.category !== filters.category) {
      return false;
    }
    if (filters.sentiment && filters.sentiment !== "all" && item.sentiment !== filters.sentiment) {
      return false;
    }
    const itemTime = new Date(item.publishedAt).getTime();
    if (fromTime !== null && itemTime < fromTime) return false;
    if (toTime !== null && itemTime > toTime) return false;
    return true;
  });
}

export function aggregateSentiment(
  items: NewsOpinionItem[],
  options: AggregateOptions,
): AggregatedRegionMetrics[] {
  const filtered = filterSentimentItems(items, options);
  const grouped = new Map<string, NewsOpinionItem[]>();

  for (const item of filtered) {
    const regionId = item[options.groupBy];
    const current = grouped.get(regionId) ?? [];
    current.push(item);
    grouped.set(regionId, current);
  }

  return Array.from(grouped.entries())
    .map(([regionId, regionItems]) => buildMetrics(regionId, regionItems, options.groupBy))
    .sort((a, b) => b.totalItems - a.totalItems);
}

export function buildMetrics(
  regionId: string,
  items: NewsOpinionItem[],
  groupBy: GroupBy,
): AggregatedRegionMetrics {
  const regionName =
    groupBy === "municipalityId"
      ? items[0]?.municipalityName ?? regionId
      : items[0]?.electoralSectionName ?? regionId;
  const counts = countSentiments(items);
  const totalItems = items.length;
  const categoryBreakdown = CATEGORY_ORDER.reduce(
    (acc, category) => {
      acc[category] = buildCategoryMetrics(category, items.filter((item) => item.category === category));
      return acc;
    },
    {} as Record<Category, CategoryMetrics>,
  );

  const positivePct = percentage(counts.positiveCount, totalItems);
  const mediumPct = percentage(counts.mediumCount, totalItems);
  const negativePct = percentage(counts.negativeCount, totalItems);

  return {
    regionId,
    regionName,
    groupBy,
    totalItems,
    ...counts,
    positivePct,
    mediumPct,
    negativePct,
    netImage: positivePct - negativePct,
    categoryBreakdown,
    items,
  };
}

export function buildProvinceMetrics(items: NewsOpinionItem[], filters: SentimentFilters) {
  return buildMetrics("provincia-buenos-aires", filterSentimentItems(items, filters), "municipalityId");
}

export function emptyMetrics(regionId: string, regionName: string, groupBy: GroupBy): AggregatedRegionMetrics {
  return {
    regionId,
    regionName,
    groupBy,
    totalItems: 0,
    ...ZERO_COUNTS,
    positivePct: 0,
    mediumPct: 0,
    negativePct: 0,
    netImage: 0,
    categoryBreakdown: CATEGORY_ORDER.reduce(
      (acc, category) => {
        acc[category] = buildCategoryMetrics(category, []);
        return acc;
      },
      {} as Record<Category, CategoryMetrics>,
    ),
    items: [],
  };
}

function buildCategoryMetrics(category: Category, items: NewsOpinionItem[]): CategoryMetrics {
  const counts = countSentiments(items);
  const totalItems = items.length;
  return {
    category,
    label: CATEGORY_LABELS[category],
    totalItems,
    ...counts,
    positivePct: percentage(counts.positiveCount, totalItems),
    mediumPct: percentage(counts.mediumCount, totalItems),
    negativePct: percentage(counts.negativeCount, totalItems),
  };
}

function countSentiments(items: NewsOpinionItem[]) {
  return items.reduce(
    (acc, item) => {
      if (item.sentiment === "positiva") acc.positiveCount += 1;
      if (item.sentiment === "media") acc.mediumCount += 1;
      if (item.sentiment === "negativa") acc.negativeCount += 1;
      return acc;
    },
    { ...ZERO_COUNTS },
  );
}

function percentage(count: number, total: number) {
  if (!total) return 0;
  return (count / total) * 100;
}

function startOfDay(value: string) {
  const date = new Date(value);
  date.setHours(0, 0, 0, 0);
  return date;
}

function endOfDay(value: string) {
  const date = new Date(value);
  date.setHours(23, 59, 59, 999);
  return date;
}
