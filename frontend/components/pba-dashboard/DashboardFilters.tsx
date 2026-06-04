"use client";

import { RotateCcw, Search } from "lucide-react";
import {
  CATEGORY_LABELS,
  CATEGORY_ORDER,
  SENTIMENT_LABELS,
  TERRITORIAL_MODE_LABELS,
} from "@/lib/pba/formatters";
import type { Category, Sentiment, TerritorialMode } from "@/lib/pba/types";

type Props = {
  mode: TerritorialMode;
  category: Category | "all";
  sentiment: Sentiment | "all";
  fromDate: string;
  toDate: string;
  search: string;
  onModeChange: (value: TerritorialMode) => void;
  onCategoryChange: (value: Category | "all") => void;
  onSentimentChange: (value: Sentiment | "all") => void;
  onFromDateChange: (value: string) => void;
  onToDateChange: (value: string) => void;
  onSearchChange: (value: string) => void;
  onClear: () => void;
};

export function DashboardFilters({
  mode,
  category,
  sentiment,
  fromDate,
  toDate,
  search,
  onModeChange,
  onCategoryChange,
  onSentimentChange,
  onFromDateChange,
  onToDateChange,
  onSearchChange,
  onClear,
}: Props) {
  return (
    <section className="pbaFilters" aria-label="Filtros del dashboard territorial">
      <div className="pbaModeToggle" role="group" aria-label="Modo territorial">
        {(["municipality", "electoralSection"] as TerritorialMode[]).map((option) => (
          <button
            key={option}
            type="button"
            className={option === mode ? "isActive" : ""}
            onClick={() => onModeChange(option)}
          >
            {TERRITORIAL_MODE_LABELS[option]}
          </button>
        ))}
      </div>

      <div className="pbaField">
        <label htmlFor="pba-category">Rubro</label>
        <select
          id="pba-category"
          value={category}
          onChange={(event) => onCategoryChange(event.target.value as Category | "all")}
        >
          <option value="all">Todos los rubros</option>
          {CATEGORY_ORDER.map((item) => (
            <option key={item} value={item}>
              {CATEGORY_LABELS[item]}
            </option>
          ))}
        </select>
      </div>

      <div className="pbaField">
        <label htmlFor="pba-sentiment">Sentimiento</label>
        <select
          id="pba-sentiment"
          value={sentiment}
          onChange={(event) => onSentimentChange(event.target.value as Sentiment | "all")}
        >
          <option value="all">Todos</option>
          {(["positiva", "media", "negativa"] as Sentiment[]).map((item) => (
            <option key={item} value={item}>
              {SENTIMENT_LABELS[item]}
            </option>
          ))}
        </select>
      </div>

      <div className="pbaField">
        <label htmlFor="pba-from">Desde</label>
        <input id="pba-from" type="date" value={fromDate} onChange={(event) => onFromDateChange(event.target.value)} />
      </div>

      <div className="pbaField">
        <label htmlFor="pba-to">Hasta</label>
        <input id="pba-to" type="date" value={toDate} onChange={(event) => onToDateChange(event.target.value)} />
      </div>

      <div className="pbaSearchField">
        <label htmlFor="pba-search">Buscar zona</label>
        <div>
          <Search size={16} />
          <input
            id="pba-search"
            type="search"
            placeholder="La Plata, Merlo, Primera..."
            value={search}
            onChange={(event) => onSearchChange(event.target.value)}
          />
        </div>
      </div>

      <button type="button" className="pbaGhostButton" onClick={onClear}>
        <RotateCcw size={16} />
        Limpiar filtros
      </button>
    </section>
  );
}
