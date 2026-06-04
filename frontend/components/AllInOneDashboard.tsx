"use client";

import { Activity, MapPinned, MessageCircle } from "lucide-react";
import { useEffect, useState } from "react";
import {
  PbaGranularListeningDashboard,
  type GranularDetailSelection,
} from "@/components/pba-dashboard/PbaGranularListeningDashboard";
import { PbaSentimentDashboard } from "@/components/pba-dashboard/PbaSentimentDashboard";

type DashboardView = "pba" | "listening";

export function AllInOneDashboard() {
  const [view, setView] = useState<DashboardView>("pba");
  const [detailSelection, setDetailSelection] = useState<GranularDetailSelection | null>(null);

  useEffect(() => {
    window.scrollTo({ top: 0, behavior: "auto" });
  }, [view]);

  function openGranularDetail(selection: GranularDetailSelection) {
    setDetailSelection(selection);
    setView("listening");
  }

  return (
    <div className="allInOneShell">
      <header className="allInOneBar">
        <div className="allInOneBrand">
          <div className="allInOneMark">
            <Activity size={18} />
          </div>
          <div>
            <strong>Agentia</strong>
            <span>Escucha social e imagen territorial</span>
          </div>
        </div>

        <div className="allInOneTabs" role="tablist" aria-label="Vistas del dashboard">
          <button
            type="button"
            role="tab"
            aria-selected={view === "pba"}
            className={view === "pba" ? "isActive" : ""}
            onClick={() => setView("pba")}
          >
            <MapPinned size={16} />
            Mapa PBA
          </button>
          <button
            type="button"
            role="tab"
            aria-selected={view === "listening"}
            className={view === "listening" ? "isActive" : ""}
            onClick={() => setView("listening")}
          >
            <MessageCircle size={16} />
            Escucha granular
          </button>
        </div>
      </header>

      <div role="tabpanel" aria-label={view === "pba" ? "Dashboard PBA" : "Escucha granular territorial"}>
        {view === "pba" ? (
          <PbaSentimentDashboard onOpenGranularDetail={openGranularDetail} />
        ) : (
          <PbaGranularListeningDashboard initialSelection={detailSelection} />
        )}
      </div>
    </div>
  );
}
