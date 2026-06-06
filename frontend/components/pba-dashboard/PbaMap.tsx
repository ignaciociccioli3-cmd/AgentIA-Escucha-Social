"use client";

import { Minus, Plus, RotateCcw, Search, X } from "lucide-react";
import { useMemo, useRef, useState, useEffect } from "react";
import { formatNumber, formatPct } from "@/lib/pba/formatters";
import { getRegionColor, REGION_COLORS } from "@/lib/pba/getRegionColor";
import type { AggregatedRegionMetrics, MapRegionFeature, TerritorialMode } from "@/lib/pba/types";
import { MapLegend } from "@/components/pba-dashboard/MapLegend";

// ─── Types ────────────────────────────────────────────────────────────────────

type TooltipState = {
  x: number;
  y: number;
  name: string;
  metrics?: AggregatedRegionMetrics;
};

type Props = {
  municipioFeatures: MapRegionFeature[];
  sectionFeatures:   MapRegionFeature[];
  mode:              TerritorialMode;           // single source of truth from parent
  onModeChange:      (mode: TerritorialMode) => void;
  metricsByRegion:   Map<string, AggregatedRegionMetrics>;
  selectedRegionId:  string | null;
  onSelectRegion:    (regionId: string, regionName: string) => void;
};

type PanState = { x: number; y: number };
type DragState = { clientX: number; clientY: number; pan: PanState };

type BBox = {
  minLon: number; maxLon: number;
  minLat: number; maxLat: number;
};

type FitParams = { scale: number; offsetX: number; offsetY: number };

type SearchOption = {
  id:   string;
  name: string;
  mode: TerritorialMode;
};

// ─── Constants ────────────────────────────────────────────────────────────────

const VIEWBOX_W     = 880;
const VIEWBOX_H     = 700;
const MAP_PADDING   = 24;
const MIN_ZOOM      = 1;
const MAX_ZOOM      = 5;
const ZOOM_STEP     = 0.18;
const ZOOM_TO_SCALE = 3.2;   // zoom level when centering on a region

// ─── GeoJSON helpers ──────────────────────────────────────────────────────────

function getPolygons(feature: MapRegionFeature): number[][][][] {
  if (feature.geometry.type === "Polygon")
    return [feature.geometry.coordinates as number[][][]];
  return feature.geometry.coordinates as number[][][][];
}

function computeBBox(features: MapRegionFeature[]): BBox | null {
  const b: BBox = { minLon: Infinity, maxLon: -Infinity, minLat: Infinity, maxLat: -Infinity };
  let found = false;
  for (const f of features)
    for (const polygon of getPolygons(f))
      for (const ring of polygon)
        for (const [lon, lat] of ring) {
          if (!isFinite(lon) || !isFinite(lat)) continue;
          b.minLon = Math.min(b.minLon, lon);
          b.maxLon = Math.max(b.maxLon, lon);
          b.minLat = Math.min(b.minLat, lat);
          b.maxLat = Math.max(b.maxLat, lat);
          found = true;
        }
  return found ? b : null;
}

/**
 * Compute scale + offsets so the entire PBA fits inside the viewbox with
 * MAP_PADDING on every side. Uses min() so neither axis overflows.
 */
function computeFit(bbox: BBox): FitParams {
  const availW  = VIEWBOX_W - MAP_PADDING * 2;
  const availH  = VIEWBOX_H - MAP_PADDING * 2;
  const lonSpan = (bbox.maxLon - bbox.minLon) || 1;
  const latSpan = (bbox.maxLat - bbox.minLat) || 1;
  const scale   = Math.min(availW / lonSpan, availH / latSpan);
  const mapW    = lonSpan * scale;
  const mapH    = latSpan * scale;
  return {
    scale,
    offsetX: MAP_PADDING + (availW - mapW) / 2,
    offsetY: MAP_PADDING + (availH - mapH) / 2,
  };
}

function project(lon: number, lat: number, bbox: BBox, fit: FitParams): [number, number] {
  return [
    fit.offsetX + (lon - bbox.minLon) * fit.scale,
    fit.offsetY + (bbox.maxLat - lat) * fit.scale,
  ];
}

function featureToPath(f: MapRegionFeature, bbox: BBox, fit: FitParams): string {
  return getPolygons(f)
    .map((polygon) =>
      polygon.map((ring) => {
        const pts = ring.map(([lon, lat]) => project(lon, lat, bbox, fit));
        if (!pts.length) return "";
        const [fx, fy] = pts[0];
        return `M${fx.toFixed(1)} ${fy.toFixed(1)} ${pts
          .slice(1).map(([x, y]) => `L${x.toFixed(1)} ${y.toFixed(1)}`).join(" ")} Z`;
      }).join(" ")
    ).join(" ");
}

function featureCentroid(f: MapRegionFeature, bbox: BBox, fit: FitParams): [number, number] {
  const fb = computeBBox([f]);
  if (!fb) return [VIEWBOX_W / 2, VIEWBOX_H / 2];
  return project((fb.minLon + fb.maxLon) / 2, (fb.minLat + fb.maxLat) / 2, bbox, fit);
}

// ─── ID / name from GeoJSON properties ───────────────────────────────────────
// Confirmed from actual GeoJSON inspection:
// partidos (143 features): {id, name, municipality_name, electoral_section_id, electoral_section_name}
//   NOTE: 135 partidos have electoral_section_id="sin-seccion" (no cross-reference)
// secciones (8 features):  {id, electoral_section_id, electoral_section_name, municipality_id}

function getRegionId(f: MapRegionFeature, mode: TerritorialMode): string {
  if (mode === "electoralSection") {
    return f.properties.electoral_section_id ?? f.properties.id;
  }
  return f.properties.id;
}

function getRegionName(f: MapRegionFeature, mode: TerritorialMode): string {
  if (mode === "electoralSection") {
    return f.properties.electoral_section_name ?? f.properties.name;
  }
  return f.properties.municipality_name ?? f.properties.name;
}

// ─── Utilities ────────────────────────────────────────────────────────────────

function normalize(v: string) {
  return v.normalize("NFD").replace(/[̀-ͯ]/g, "").toLowerCase().trim();
}

function clampZoom(v: number) {
  return Math.max(MIN_ZOOM, Math.min(MAX_ZOOM, parseFloat(v.toFixed(2))));
}

/** Dynamic pan limit based on current zoom so the map never disappears. */
function clampPan(v: number, zoom: number) {
  const limit = (VIEWBOX_W / 2) * (zoom - 1) + 100;
  return Math.max(-limit, Math.min(limit, parseFloat(v.toFixed(2))));
}

// ─── Component ────────────────────────────────────────────────────────────────

export function PbaMap({
  municipioFeatures,
  sectionFeatures,
  mode,
  onModeChange,
  metricsByRegion,
  selectedRegionId,
  onSelectRegion,
}: Props) {

  // Active features for current mode
  const activeFeatures = mode === "municipality" ? municipioFeatures : sectionFeatures;

  // ─── Geometry ─────────────────────────────────────────────────────────────
  const bbox = useMemo(() => computeBBox(activeFeatures), [activeFeatures]);
  const fit  = useMemo(() => (bbox ? computeFit(bbox) : null), [bbox]);

  const paths = useMemo(() => {
    if (!bbox || !fit) return [];
    return activeFeatures.map((feature) => ({
      feature,
      id:       getRegionId(feature, mode),
      name:     getRegionName(feature, mode),
      path:     featureToPath(feature, bbox, fit),
      centroid: featureCentroid(feature, bbox, fit),
    }));
  }, [activeFeatures, bbox, fit, mode]);

  // ─── Pan / zoom ───────────────────────────────────────────────────────────
  const [zoom, setZoom] = useState(1);
  const [pan,  setPan]  = useState<PanState>({ x: 0, y: 0 });

  // Reset view whenever the mode or loaded feature set changes
  // Reset view when mode/features change, UNLESS there is a pending focus action.
  // The pending focus effect runs immediately after and sets zoom/pan to the target.
  useEffect(() => {
    if (pendingFocusRef.current) return; // pending focus will handle zoom
    setZoom(1);
    setPan({ x: 0, y: 0 });
  }, [mode, activeFeatures.length]);

  const containerRef   = useRef<HTMLDivElement | null>(null);
  const svgRef         = useRef<SVGSVGElement | null>(null);
  const dragStateRef   = useRef<DragState | null>(null);
  const dragDistRef    = useRef(0);
  const lastDragBigRef = useRef(false);
  const [dragging, setDragging] = useState(false);
  const [hoveredId, setHoveredId] = useState<string | null>(null);
  const [tooltip, setTooltip] = useState<TooltipState | null>(null);

  const zoomTransform = `translate(${pan.x} ${pan.y}) translate(${VIEWBOX_W/2} ${VIEWBOX_H/2}) scale(${zoom}) translate(${-VIEWBOX_W/2} ${-VIEWBOX_H/2})`;

  function resetView() {
    setZoom(1);
    setPan({ x: 0, y: 0 });
  }

  // ─── Zoom-to-region ────────────────────────────────────────────────────────
  // Uses the centroid already projected in fit-space, then applies the inverse
  // of the viewbox transform to bring it to the center.
  // Transform: translate(pan) translate(cx, cy) scale(z) translate(-cx, -cy)
  // To center point (cx, cy) at viewbox center:
  //   pan.x = (W/2 - cx) * (1 - z) — but that centers it BEFORE pan.
  // Actually the correct formula is:
  //   new_pan.x = (W/2 - cx) * (z - 1) / z  ... for the specific transform used
  // Let's derive directly: after transform, a point P maps to:
  //   P' = pan + center + z*(P - center)
  //   P' = pan + center*(1-z) + z*P
  // We want P' = center (viewbox center) when P = centroid:
  //   center = pan + center*(1-z) + z*centroid
  //   0 = pan - z*(center - centroid)
  //   pan = z * (center - centroid)
  function zoomToFeature(centroid: [number, number]) {
    const newZoom = clampZoom(ZOOM_TO_SCALE);
    const cx = VIEWBOX_W / 2;
    const cy = VIEWBOX_H / 2;
    const rawPx = newZoom * (cx - centroid[0]);
    const rawPy = newZoom * (cy - centroid[1]);
    setZoom(newZoom);
    setPan({
      x: clampPan(rawPx, newZoom),
      y: clampPan(rawPy, newZoom),
    });
  }

  function zoomToRegionById(regionId: string, featureList: MapRegionFeature[], targetMode: TerritorialMode) {
    if (!bbox || !fit) return;
    const f = featureList.find((feat) => getRegionId(feat, targetMode) === regionId);
    if (!f) return;
    zoomToFeature(featureCentroid(f, bbox, fit));
  }

  // ─── Search ────────────────────────────────────────────────────────────────
  // Search options: partidos only (135 real + 8 hybrid).
  // Secciones are only 8 so we add them too.
  const searchOptions = useMemo<SearchOption[]>(() => {
    const seen = new Set<string>();
    const result: SearchOption[] = [];
    const add = (features: MapRegionFeature[], m: TerritorialMode) => {
      for (const f of features) {
        const id   = getRegionId(f, m);
        const name = getRegionName(f, m);
        const key  = `${m}:${id}`;
        if (seen.has(key)) continue;
        seen.add(key);
        result.push({ id, name, mode: m });
      }
    };
    add(municipioFeatures, "municipality");
    add(sectionFeatures,   "electoralSection");
    return result.sort((a, b) => a.name.localeCompare(b.name, "es"));
  }, [municipioFeatures, sectionFeatures]);

  const [searchInput, setSearchInput] = useState("");
  const [showDropdown, setShowDropdown] = useState(false);
  const searchRef = useRef<HTMLDivElement>(null);

  const filteredOptions = useMemo(() => {
    const q = normalize(searchInput);
    if (!q) return [];
    return searchOptions.filter((o) => normalize(o.name).includes(q)).slice(0, 12);
  }, [searchInput, searchOptions]);

  // pendingFocus: when user picks an option that requires a mode change,
  // we store the target here and execute zoomToRegion in a useEffect
  // after the new activeFeatures have been resolved.
  const pendingFocusRef = useRef<{ id: string; mode: TerritorialMode } | null>(null);

  useEffect(() => {
    const pending = pendingFocusRef.current;
    if (!pending || !bbox || !fit) return;
    if (pending.mode !== mode) return; // still waiting for mode to change
    const featureList = pending.mode === "municipality" ? municipioFeatures : sectionFeatures;
    zoomToRegionById(pending.id, featureList, pending.mode);
    pendingFocusRef.current = null;
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [mode, paths]);

  function handleSearchSelect(option: SearchOption) {
    setSearchInput(option.name);
    setShowDropdown(false);

    // Always update selection in parent
    onSelectRegion(option.id, option.name);

    if (option.mode !== mode) {
      // Mode needs to change first → store pending zoom
      pendingFocusRef.current = { id: option.id, mode: option.mode };
      onModeChange(option.mode);
      // zoomToRegion will run via useEffect once paths update
    } else {
      // Same mode: zoom immediately
      const featureList = option.mode === "municipality" ? municipioFeatures : sectionFeatures;
      if (bbox && fit) zoomToRegionById(option.id, featureList, mode);
    }
  }

  function clearSearch() {
    setSearchInput("");
    setShowDropdown(false);
  }

  useEffect(() => {
    function outsideClick(e: MouseEvent) {
      if (searchRef.current && !searchRef.current.contains(e.target as Node))
        setShowDropdown(false);
    }
    document.addEventListener("mousedown", outsideClick);
    return () => document.removeEventListener("mousedown", outsideClick);
  }, []);

  // ─── Tooltip ──────────────────────────────────────────────────────────────
  function handleMove(e: React.MouseEvent<SVGPathElement>, id: string, name: string) {
    if (dragging) return;
    const rect = containerRef.current?.getBoundingClientRect();
    setHoveredId(id);
    setTooltip({
      x: rect ? e.clientX - rect.left : e.clientX,
      y: rect ? e.clientY - rect.top  : e.clientY,
      name,
      metrics: metricsByRegion.get(id),
    });
  }

  // ─── Pointer drag ─────────────────────────────────────────────────────────
  function getVBDelta(dx: number, dy: number) {
    const rect = svgRef.current?.getBoundingClientRect();
    if (!rect) return { x: dx, y: dy };
    return { x: (dx / rect.width) * VIEWBOX_W, y: (dy / rect.height) * VIEWBOX_H };
  }

  function handlePointerDown(e: React.PointerEvent<SVGSVGElement>) {
    if (e.button !== 0) return;
    dragStateRef.current = { clientX: e.clientX, clientY: e.clientY, pan };
    dragDistRef.current  = 0;
    setDragging(true);
    setTooltip(null);
    e.currentTarget.setPointerCapture(e.pointerId);
  }

  function handlePointerMove(e: React.PointerEvent<SVGSVGElement>) {
    const ds = dragStateRef.current;
    if (!ds) return;
    dragDistRef.current = Math.max(dragDistRef.current, Math.hypot(e.clientX - ds.clientX, e.clientY - ds.clientY));
    const d = getVBDelta(e.clientX - ds.clientX, e.clientY - ds.clientY);
    setPan({ x: clampPan(ds.pan.x + d.x, zoom), y: clampPan(ds.pan.y + d.y, zoom) });
  }

  function handlePointerUp(e: React.PointerEvent<SVGSVGElement>) {
    if (dragStateRef.current && dragDistRef.current > 6) {
      lastDragBigRef.current = true;
      setTimeout(() => { lastDragBigRef.current = false; }, 0);
    }
    dragStateRef.current = null;
    dragDistRef.current  = 0;
    setDragging(false);
    if (e.currentTarget.hasPointerCapture(e.pointerId))
      e.currentTarget.releasePointerCapture(e.pointerId);
  }

  // ─── Labels ───────────────────────────────────────────────────────────────
  const labelEntries = paths.filter(({ id }) =>
    mode === "electoralSection" || id === selectedRegionId || id === hoveredId
  );

  // ─── Guard: no geometry yet ───────────────────────────────────────────────
  if (!bbox || !fit || paths.length === 0) {
    return (
      <div className="pbaMapShell">
        <div style={{ display:"flex", alignItems:"center", justifyContent:"center", height:400, color:"#65736f", fontSize:13 }}>
          Cargando geometría del mapa…
        </div>
      </div>
    );
  }

  // ─── Render ───────────────────────────────────────────────────────────────
  return (
    <div className="pbaMapShell" ref={containerRef}>

      {/* ── Toolbar ──────────────────────────────────────────────────────── */}
      <div className="pbaMapToolbar">

        {/* Row 1: title + mode toggle */}
        <div className="pbaMapToolbarTop">
          <div>
            <span>Mapa vectorial PBA</span>
            <strong>{mode === "municipality" ? "Partidos / municipios" : "Secciones electorales"}</strong>
          </div>
          <div className="pbaMapModeToggle" role="group" aria-label="Modo de vista">
            <button
              type="button"
              className={mode === "electoralSection" ? "isActive" : ""}
              onClick={() => { onModeChange("electoralSection"); setSearchInput(""); }}
            >
              Secciones
            </button>
            <button
              type="button"
              className={mode === "municipality" ? "isActive" : ""}
              onClick={() => { onModeChange("municipality"); setSearchInput(""); }}
            >
              Municipios
            </button>
          </div>
        </div>

        {/* Row 2: search */}
        <div className="pbaMapSearchRow" ref={searchRef}>
          <div className="pbaMapSearchInput">
            <Search size={14} />
            <input
              type="search"
              placeholder="Buscar municipio o sección electoral..."
              value={searchInput}
              onChange={(e) => { setSearchInput(e.target.value); setShowDropdown(true); }}
              onFocus={() => { if (searchInput) setShowDropdown(true); }}
              aria-label="Buscar territorio"
              aria-autocomplete="list"
              aria-expanded={showDropdown && filteredOptions.length > 0}
            />
            {searchInput && (
              <button type="button" onClick={clearSearch} aria-label="Limpiar búsqueda">
                <X size={13} />
              </button>
            )}
          </div>
          {showDropdown && filteredOptions.length > 0 && (
            <ul className="pbaMapSearchDropdown" role="listbox">
              {filteredOptions.map((opt) => (
                <li
                  key={`${opt.mode}:${opt.id}`}
                  role="option"
                  aria-selected={opt.id === selectedRegionId}
                  className={opt.id === selectedRegionId ? "isSelected" : ""}
                  onMouseDown={(e) => { e.preventDefault(); handleSearchSelect(opt); }}
                >
                  <span className="pbaMapSearchItemName">{opt.name}</span>
                  <span className="pbaMapSearchItemType">
                    {opt.mode === "electoralSection" ? "Sección" : "Municipio"}
                  </span>
                </li>
              ))}
            </ul>
          )}
        </div>

        {/* Row 3: legend + zoom */}
        <div className="pbaMapToolbarActions">
          <MapLegend />
          <div className="pbaMapZoomControls" aria-label="Controles de zoom">
            <button type="button" aria-label="Alejar" onClick={() => setZoom((v) => clampZoom(v - ZOOM_STEP))}>
              <Minus size={15} />
            </button>
            <strong>{Math.round(zoom * 100)}%</strong>
            <button type="button" aria-label="Acercar" onClick={() => setZoom((v) => clampZoom(v + ZOOM_STEP))}>
              <Plus size={15} />
            </button>
            <button type="button" aria-label="Restablecer vista" onClick={resetView}>
              <RotateCcw size={14} />
            </button>
          </div>
        </div>
      </div>

      {/* ── SVG ──────────────────────────────────────────────────────────── */}
      <svg
        ref={svgRef}
        className={dragging ? "pbaMapSvg isDragging" : "pbaMapSvg"}
        viewBox={`0 0 ${VIEWBOX_W} ${VIEWBOX_H}`}
        role="img"
        aria-label="Mapa interactivo de la Provincia de Buenos Aires"
        onPointerDown={handlePointerDown}
        onPointerMove={handlePointerMove}
        onPointerUp={handlePointerUp}
        onPointerCancel={handlePointerUp}
      >
        <clipPath id="pba-map-clip">
          <rect width={VIEWBOX_W} height={VIEWBOX_H} rx="12" />
        </clipPath>
        <rect width={VIEWBOX_W} height={VIEWBOX_H} rx="12" fill="#eef1f3" />
        <g className="pbaMapZoomLayer" transform={zoomTransform} clipPath="url(#pba-map-clip)">
          {paths.map(({ id, name, path }) => {
            const metrics  = metricsByRegion.get(id);
            const selected = selectedRegionId === id;
            const hovered  = hoveredId === id;
            const fill     = selected ? REGION_COLORS.selectedFill : getRegionColor(metrics);
            return (
              <path
                key={`${mode}:${id}`}
                d={path}
                fill={fill}
                stroke={REGION_COLORS.stroke}
                strokeWidth={selected ? 3.1 : hovered ? 2.2 : 1.15}
                className={selected ? "pbaMapRegion isSelected" : "pbaMapRegion"}
                tabIndex={0}
                role="button"
                aria-label={`${name}. ${metrics ? `${Math.round(metrics.positivePct)}% positiva` : "Sin datos"}`}
                onMouseMove={(e) => handleMove(e, id, name)}
                onMouseLeave={() => { setHoveredId(null); setTooltip(null); }}
                onFocus={() => setHoveredId(id)}
                onBlur={() => setHoveredId(null)}
                onClick={(e) => {
                  if (lastDragBigRef.current) { e.preventDefault(); return; }
                  onSelectRegion(id, name);
                }}
                onKeyDown={(e) => {
                  if (e.key === "Enter" || e.key === " ") {
                    e.preventDefault();
                    onSelectRegion(id, name);
                  }
                }}
              />
            );
          })}
          <g className="pbaMapLabels">
            {labelEntries.map(({ id, name, centroid }) => (
              <text
                key={`label-${mode}:${id}`}
                x={centroid[0]}
                y={centroid[1]}
                className={id === selectedRegionId ? "isSelected" : ""}
              >
                {name.replace("Sección Electoral ", "")}
              </text>
            ))}
          </g>
        </g>
      </svg>

      {/* ── Tooltip ──────────────────────────────────────────────────────── */}
      {tooltip && (
        <div className="pbaTooltip" style={{ transform: `translate(${tooltip.x + 14}px, ${tooltip.y + 14}px)` }}>
          <strong>{tooltip.name}</strong>
          {tooltip.metrics ? (
            <>
              <span>Positiva: {formatPct(tooltip.metrics.positivePct)}</span>
              <span>Media: {formatPct(tooltip.metrics.mediumPct)}</span>
              <span>Negativa: {formatPct(tooltip.metrics.negativePct)}</span>
              <small>{formatNumber(tooltip.metrics.totalItems)} noticias/opiniones</small>
            </>
          ) : (
            <span>Sin datos suficientes</span>
          )}
        </div>
      )}
    </div>
  );
}
