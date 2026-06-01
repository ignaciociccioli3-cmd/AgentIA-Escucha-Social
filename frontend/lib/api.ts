export const API_BASE_URL =
  process.env.NEXT_PUBLIC_API_BASE_URL?.replace(/\/$/, "") ?? "http://localhost:8000";

export type Region = {
  id: number;
  name: string;
  province: string;
  country: string;
  timezone: string;
  active: boolean;
};

export type Summary = {
  region_id: number;
  from_date: string;
  to_date: string;
  posts_analyzed: number;
  comments_analyzed: number;
  active_sources: number;
  top_topic: string | null;
  fastest_growing_topic: string | null;
  overall_sentiment: {
    positive: number;
    neutral: number;
    negative: number;
    dominant: string;
    negative_share: number;
  };
  main_driver: {
    driver_title: string;
    topic: string;
    summary: string;
    comments_count: number;
    localities: string[];
    confidence: number;
  } | null;
  privacy_threshold: number;
};

export type TopicMetric = {
  topic_id: number;
  topic: string;
  comments_count: number;
  share: number;
  variation_vs_previous: number;
  dominant_sentiment: string;
};

export type SubtopicMetric = {
  subtopic_id: number | null;
  subtopic: string;
  comments_count: number;
  sentiment: { positive: number; neutral: number; negative: number };
  top_stances: string[];
  representative_comments: string[];
};

export type Driver = {
  id: number;
  date: string;
  driver_title: string;
  topic: string;
  subtopic: string | null;
  summary: string;
  source_post_id: number | null;
  source_post_url: string | null;
  comments_count: number;
  sentiment_distribution: { positive: number; neutral: number; negative: number };
  localities: string[];
  confidence: number;
};

export type SentimentTopic = {
  topic_id: number;
  topic: string;
  positive: number;
  neutral: number;
  negative: number;
};

export type LocalityMetric = {
  locality_id: number | null;
  locality: string;
  comments_count: number;
  by_topic: Record<string, number>;
  relevance: Record<string, number>;
};

export type SourcePerformance = {
  source_id: number;
  source: string;
  platform: string;
  comments_count: number;
  topics: Record<string, number>;
  drivers_count: number;
};

export type TopPost = {
  post_id: number;
  source: string;
  post_url: string;
  post_text: string;
  published_at: string;
  comments_count: number;
  likes_count: number;
  shares_count: number;
};

export type PostComment = {
  comment_id: number;
  post_id: number;
  comment_text: string;
  published_at: string;
  topic: string | null;
  sentiment: string;
  emotion: string;
  locality_detected: string | null;
  geographic_relevance: string;
  is_spam: boolean;
};

export async function fetchJson<T>(path: string, init?: RequestInit): Promise<T> {
  const response = await fetch(`${API_BASE_URL}${path}`, {
    ...init,
    headers: {
      "Content-Type": "application/json",
      ...(init?.headers ?? {}),
    },
  });
  if (!response.ok) {
    const body = await response.text();
    throw new Error(`${response.status} ${response.statusText}: ${body}`);
  }
  return response.json() as Promise<T>;
}
