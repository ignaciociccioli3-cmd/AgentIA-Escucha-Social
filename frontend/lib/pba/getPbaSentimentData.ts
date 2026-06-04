import { pbaSentimentMock } from "@/data/pbaSentimentMock";
import type { NewsOpinionItem } from "@/lib/pba/types";

export async function getPbaSentimentData(): Promise<NewsOpinionItem[]> {
  return pbaSentimentMock;
}
