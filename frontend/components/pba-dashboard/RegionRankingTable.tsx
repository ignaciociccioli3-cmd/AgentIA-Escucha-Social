"use client";

import { useMemo, useState } from "react";
import { ArrowDownUp } from "lucide-react";
import { formatNumber, formatPct } from "@/lib/pba/formatters";
import type { AggregatedRegionMetrics, RankingSortKey } from "@/lib/pba/types";

type Props = {
  rows: AggregatedRegionMetrics[];
  selectedRegionId: string | null;
  onSelectRegion: (regionId: string, regionName: string) => void;
  eyebrow?: string;
  title?: string;
};

const sortLabels: Record<RankingSortKey, string> = {
  positivePct: "Imagen positiva",
  negativePct: "Imagen negativa",
  totalItems: "Cantidad",
  netImage: "Imagen neta",
};

export function RegionRankingTable({
  rows,
  selectedRegionId,
  onSelectRegion,
  eyebrow = "Ranking territorial",
  title = "Territorios ordenables",
}: Props) {
  const [sortKey, setSortKey] = useState<RankingSortKey>("totalItems");
  const sorted = useMemo(
    () =>
      [...rows].sort((a, b) => {
        if (sortKey === "totalItems") return b.totalItems - a.totalItems;
        return b[sortKey] - a[sortKey];
      }),
    [rows, sortKey],
  );

  return (
    <section className="pbaPanel">
      <div className="pbaSectionHeader">
        <div>
          <span>{eyebrow}</span>
          <h2>{title}</h2>
        </div>
        <label className="pbaSortControl">
          <ArrowDownUp size={15} />
          <select value={sortKey} onChange={(event) => setSortKey(event.target.value as RankingSortKey)}>
            {(Object.keys(sortLabels) as RankingSortKey[]).map((key) => (
              <option key={key} value={key}>
                {sortLabels[key]}
              </option>
            ))}
          </select>
        </label>
      </div>

      <div className="pbaTableWrap">
        <table className="pbaTable">
          <thead>
            <tr>
              <th>Territorio</th>
              <th>Positiva</th>
              <th>Media</th>
              <th>Negativa</th>
              <th>Opiniones</th>
            </tr>
          </thead>
          <tbody>
            {sorted.map((row) => (
              <tr
                key={row.regionId}
                className={row.regionId === selectedRegionId ? "selected" : ""}
                onClick={() => onSelectRegion(row.regionId, row.regionName)}
              >
                <td>{row.regionName}</td>
                <td className="positiveText">{formatPct(row.positivePct)}</td>
                <td>{formatPct(row.mediumPct)}</td>
                <td className="negativeText">{formatPct(row.negativePct)}</td>
                <td>{formatNumber(row.totalItems)}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </section>
  );
}
