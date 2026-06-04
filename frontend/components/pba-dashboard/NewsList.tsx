"use client";

import { ExternalLink } from "lucide-react";
import { useEffect, useMemo, useState } from "react";
import { CATEGORY_LABELS, formatDate, SENTIMENT_LABELS } from "@/lib/pba/formatters";
import type { NewsOpinionItem } from "@/lib/pba/types";

type Props = {
  items: NewsOpinionItem[];
  title?: string;
  limit?: number;
};

export function NewsList({ items, title = "Noticias/opiniones recientes", limit = 12 }: Props) {
  const pageSize = limit;
  const [page, setPage] = useState(1);
  const totalPages = Math.max(1, Math.ceil(items.length / pageSize));
  const visible = useMemo(() => {
    const safePage = Math.min(page, totalPages);
    const start = (safePage - 1) * pageSize;
    return items.slice(start, start + pageSize);
  }, [items, page, pageSize, totalPages]);
  const currentPage = Math.min(page, totalPages);

  useEffect(() => {
    setPage(1);
  }, [items, pageSize]);

  return (
    <section className="pbaPanel">
      <div className="pbaSectionHeader">
        <div>
          <span>Contenido filtrado</span>
          <h2>{title}</h2>
        </div>
        <div className="pbaNewsHeaderCount">
          <strong>{items.length}</strong>
          {items.length > 0 ? (
            <span>
              {Math.min((currentPage - 1) * pageSize + 1, items.length)}-
              {Math.min(currentPage * pageSize, items.length)} de {items.length}
            </span>
          ) : null}
        </div>
      </div>

      {visible.length === 0 ? (
        <p className="pbaEmpty">No hay noticias/opiniones para la selección actual.</p>
      ) : (
        <>
          <div className="pbaNewsList">
            {visible.map((item) => (
              <article key={item.id} className="pbaNewsItem">
                <div>
                  <span className={`pbaSentimentPill ${item.sentiment}`}>{SENTIMENT_LABELS[item.sentiment]}</span>
                  <span className="pbaCategoryPill">{CATEGORY_LABELS[item.category]}</span>
                </div>
                <h3>{item.title}</h3>
                <p>{item.summary}</p>
                <footer>
                  <span>{formatDate(item.publishedAt)}</span>
                  <span>{item.source}</span>
                  <span>{item.municipalityName}</span>
                  {item.url ? (
                    <a href={item.url} target="_blank" rel="noreferrer" aria-label={`Abrir ${item.title}`}>
                      <ExternalLink size={14} />
                    </a>
                  ) : null}
                </footer>
              </article>
            ))}
          </div>

          {totalPages > 1 ? (
            <nav className="pbaPagination" aria-label="Paginación de noticias/opiniones">
              <button type="button" onClick={() => setPage((value) => Math.max(1, value - 1))} disabled={currentPage === 1}>
                Anterior
              </button>
              <span>
                Página {currentPage} de {totalPages}
              </span>
              <button
                type="button"
                onClick={() => setPage((value) => Math.min(totalPages, value + 1))}
                disabled={currentPage === totalPages}
              >
                Siguiente
              </button>
            </nav>
          ) : null}
        </>
      )}
    </section>
  );
}
