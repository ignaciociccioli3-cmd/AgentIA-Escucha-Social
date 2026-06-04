"use client";

import { Minus, Plus, RotateCcw } from "lucide-react";
import { useMemo, useRef, useState } from "react";
import { formatNumber, formatPct } from "@/lib/pba/formatters";
import { getRegionColor, REGION_COLORS } from "@/lib/pba/getRegionColor";
import type { AggregatedRegionMetrics, MapRegionFeature, TerritorialMode } from "@/lib/pba/types";
import { MapLegend } from "@/components/pba-dashboard/MapLegend";

type TooltipState = {
  x: number;
  y: number;
  name: string;
  metrics?: AggregatedRegionMetrics;
};

type Props = {
  features: MapRegionFeature[];
  mode: TerritorialMode;
  metricsByRegion: Map<string, AggregatedRegionMetrics>;
  selectedRegionId: string | null;
  search: string;
  onSelectRegion: (regionId: string, regionName: string) => void;
};

type PanState = {
  x: number;
  y: number;
};

type DragState = {
  clientX: number;
  clientY: number;
  pan: PanState;
};

const VIEWBOX_WIDTH = 880;
const VIEWBOX_HEIGHT = 700;
const MAP_PADDING = 8;
const DEFAULT_MAP_ZOOM = 1.06;
const MIN_MAP_ZOOM = 1;
const MAX_MAP_ZOOM = 2.6;
const MAP_ZOOM_STEP = 0.18;
const DEFAULT_MAP_PAN: PanState = { x: 0, y: 0 };

export function PbaMap({
  features,
  mode,
  metricsByRegion,
  selectedRegionId,
  search,
  onSelectRegion,
}: Props) {
  const containerRef = useRef<HTMLDivElement | null>(null);
  const svgRef = useRef<SVGSVGElement | null>(null);
  const dragStateRef = useRef<DragState | null>(null);
  const dragDistanceRef = useRef(0);
  const lastDragWasSignificantRef = useRef(false);
  const [hoveredRegionId, setHoveredRegionId] = useState<string | null>(null);
  const [tooltip, setTooltip] = useState<TooltipState | null>(null);
  const [zoom, setZoom] = useState(DEFAULT_MAP_ZOOM);
  const [pan, setPan] = useState<PanState>(DEFAULT_MAP_PAN);
  const [dragging, setDragging] = useState(false);

  const bbox = useMemo(() => getFeatureCollectionBBox(features), [features]);
  const paths = useMemo(
    () =>
      features.map((feature) => {
        const region = getFeatureRegion(feature, mode);
        return {
          feature,
          region,
          path: featureToPath(feature, bbox),
          labelPoint: getFeatureLabelPoint(feature, bbox),
        };
      }),
    [bbox, features, mode],
  );

  const normalizedSearch = normalize(search);
  const labels = paths.filter(({ region, labelPoint }) => {
    if (!labelPoint) return false;
    if (mode === "electoralSection") return true;
    return region.id === selectedRegionId || region.id === hoveredRegionId;
  });
  const zoomTransform = `translate(${pan.x} ${pan.y}) translate(${VIEWBOX_WIDTH / 2} ${
    VIEWBOX_HEIGHT / 2
  }) scale(${zoom}) translate(${-VIEWBOX_WIDTH / 2} ${-VIEWBOX_HEIGHT / 2})`;

  function handleMove(event: React.MouseEvent<SVGPathElement>, regionId: string, regionName: string) {
    if (dragging) return;
    const rect = containerRef.current?.getBoundingClientRect();
    const metrics = metricsByRegion.get(regionId);
    setHoveredRegionId(regionId);
    setTooltip({
      x: rect ? event.clientX - rect.left : event.clientX,
      y: rect ? event.clientY - rect.top : event.clientY,
      name: regionName,
      metrics,
    });
  }

  function resetMapView() {
    setZoom(DEFAULT_MAP_ZOOM);
    setPan(DEFAULT_MAP_PAN);
  }

  function handlePointerDown(event: React.PointerEvent<SVGSVGElement>) {
    if (event.button !== 0) return;
    dragStateRef.current = {
      clientX: event.clientX,
      clientY: event.clientY,
      pan,
    };
    dragDistanceRef.current = 0;
    setDragging(true);
    setTooltip(null);
    event.currentTarget.setPointerCapture(event.pointerId);
  }

  function handlePointerMove(event: React.PointerEvent<SVGSVGElement>) {
    const dragState = dragStateRef.current;
    if (!dragState) return;
    const delta = getViewBoxDelta(event.clientX - dragState.clientX, event.clientY - dragState.clientY);
    dragDistanceRef.current = Math.max(
      dragDistanceRef.current,
      Math.hypot(event.clientX - dragState.clientX, event.clientY - dragState.clientY),
    );
    setPan({
      x: clampPan(dragState.pan.x + delta.x),
      y: clampPan(dragState.pan.y + delta.y),
    });
  }

  function handlePointerUp(event: React.PointerEvent<SVGSVGElement>) {
    if (dragStateRef.current && dragDistanceRef.current > 6) {
      lastDragWasSignificantRef.current = true;
      window.setTimeout(() => {
        lastDragWasSignificantRef.current = false;
      }, 0);
    }
    dragStateRef.current = null;
    dragDistanceRef.current = 0;
    setDragging(false);
    if (event.currentTarget.hasPointerCapture(event.pointerId)) {
      event.currentTarget.releasePointerCapture(event.pointerId);
    }
  }

  function getViewBoxDelta(deltaX: number, deltaY: number) {
    const rect = svgRef.current?.getBoundingClientRect();
    if (!rect) return { x: deltaX, y: deltaY };
    return {
      x: (deltaX / rect.width) * VIEWBOX_WIDTH,
      y: (deltaY / rect.height) * VIEWBOX_HEIGHT,
    };
  }

  return (
    <div className="pbaMapShell" ref={containerRef}>
      <div className="pbaMapToolbar">
        <div>
          <span>Mapa vectorial PBA</span>
          <strong>{mode === "municipality" ? "Partidos / municipios" : "Secciones electorales"}</strong>
        </div>
        <div className="pbaMapToolbarActions">
          <MapLegend />
          <div className="pbaMapZoomControls" aria-label="Controles de zoom del mapa">
            <button
              type="button"
              aria-label="Alejar mapa"
              onClick={() => setZoom((value) => clampZoom(value - MAP_ZOOM_STEP))}
            >
              <Minus size={15} />
            </button>
            <strong>{Math.round(zoom * 100)}%</strong>
            <button
              type="button"
              aria-label="Acercar mapa"
              onClick={() => setZoom((value) => clampZoom(value + MAP_ZOOM_STEP))}
            >
              <Plus size={15} />
            </button>
            <button type="button" aria-label="Restablecer vista del mapa" onClick={resetMapView}>
              <RotateCcw size={14} />
            </button>
          </div>
        </div>
      </div>

      <svg
        ref={svgRef}
        className={dragging ? "pbaMapSvg isDragging" : "pbaMapSvg"}
        viewBox={`0 0 ${VIEWBOX_WIDTH} ${VIEWBOX_HEIGHT}`}
        role="img"
        aria-label="Mapa interactivo de la Provincia de Buenos Aires"
        onPointerDown={handlePointerDown}
        onPointerMove={handlePointerMove}
        onPointerUp={handlePointerUp}
        onPointerCancel={handlePointerUp}
      >
        <clipPath id="pba-map-clip">
          <rect width={VIEWBOX_WIDTH} height={VIEWBOX_HEIGHT} rx="20" />
        </clipPath>
        <rect width={VIEWBOX_WIDTH} height={VIEWBOX_HEIGHT} rx="20" fill="#eef1f3" />
        <g className="pbaMapZoomLayer" transform={zoomTransform} clipPath="url(#pba-map-clip)">
          {paths.map(({ feature, path, region }) => {
            const metrics = metricsByRegion.get(region.id);
            const selected = selectedRegionId === region.id;
            const hovered = hoveredRegionId === region.id;
            const searchMatch = !normalizedSearch || normalize(region.name).includes(normalizedSearch);
            const fill = selected ? REGION_COLORS.selectedFill : getRegionColor(metrics);
            return (
              <path
                key={feature.properties.id}
                d={path}
                fill={fill}
                stroke={REGION_COLORS.stroke}
                strokeWidth={selected ? 3.1 : hovered ? 2.2 : 1.15}
                opacity={searchMatch ? 1 : 0.25}
                className={selected ? "pbaMapRegion isSelected" : "pbaMapRegion"}
                tabIndex={0}
                role="button"
                aria-label={`${region.name}. ${metrics ? `${Math.round(metrics.positivePct)} por ciento positiva` : "Sin datos"}`}
                onMouseMove={(event) => handleMove(event, region.id, region.name)}
                onMouseLeave={() => {
                  setHoveredRegionId(null);
                  setTooltip(null);
                }}
                onFocus={() => setHoveredRegionId(region.id)}
                onBlur={() => setHoveredRegionId(null)}
                onClick={(event) => {
                  if (lastDragWasSignificantRef.current) {
                    event.preventDefault();
                    return;
                  }
                  onSelectRegion(region.id, region.name);
                }}
                onKeyDown={(event) => {
                  if (event.key === "Enter" || event.key === " ") {
                    event.preventDefault();
                    onSelectRegion(region.id, region.name);
                  }
                }}
              />
            );
          })}

          <g className="pbaMapLabels">
            {labels.map(({ region, labelPoint }) => (
              <text
                key={`label-${region.id}`}
                x={labelPoint?.[0]}
                y={labelPoint?.[1]}
                className={region.id === selectedRegionId ? "isSelected" : ""}
              >
                {region.name.replace("Sección Electoral ", "")}
              </text>
            ))}
          </g>
        </g>
      </svg>

      {tooltip ? (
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
      ) : null}
    </div>
  );
}

function clampZoom(value: number) {
  return Math.max(MIN_MAP_ZOOM, Math.min(MAX_MAP_ZOOM, Number(value.toFixed(2))));
}

function clampPan(value: number) {
  return Math.max(-260, Math.min(260, Number(value.toFixed(2))));
}

function getFeatureRegion(feature: MapRegionFeature, mode: TerritorialMode) {
  if (mode === "electoralSection") {
    const id = feature.properties.electoral_section_id ?? feature.properties.id;
    return {
      id,
      name: feature.properties.electoral_section_name ?? feature.properties.name,
    };
  }
  return {
    id: feature.properties.id,
    name: feature.properties.municipality_name ?? feature.properties.name,
  };
}

function featureToPath(feature: MapRegionFeature, bbox: BBox) {
  return getPolygons(feature)
    .map((polygon) =>
      polygon
        .map((ring) => {
          const points = ring.map(([longitude, latitude]) => projectPoint(longitude, latitude, bbox));
          if (points.length === 0) return "";
          const [firstX, firstY] = points[0];
          return `M ${firstX.toFixed(2)} ${firstY.toFixed(2)} ${points
            .slice(1)
            .map(([x, y]) => `L ${x.toFixed(2)} ${y.toFixed(2)}`)
            .join(" ")} Z`;
        })
        .join(" "),
    )
    .join(" ");
}

function getFeatureLabelPoint(feature: MapRegionFeature, bbox: BBox): [number, number] | null {
  const featureBbox = getFeatureCollectionBBox([feature]);
  if (!Number.isFinite(featureBbox.minLon)) return null;
  return projectPoint(
    (featureBbox.minLon + featureBbox.maxLon) / 2,
    (featureBbox.minLat + featureBbox.maxLat) / 2,
    bbox,
  );
}

type BBox = {
  minLon: number;
  maxLon: number;
  minLat: number;
  maxLat: number;
};

function getFeatureCollectionBBox(features: MapRegionFeature[]): BBox {
  const bbox: BBox = {
    minLon: Number.POSITIVE_INFINITY,
    maxLon: Number.NEGATIVE_INFINITY,
    minLat: Number.POSITIVE_INFINITY,
    maxLat: Number.NEGATIVE_INFINITY,
  };

  for (const feature of features) {
    for (const polygon of getPolygons(feature)) {
      for (const ring of polygon) {
        for (const [longitude, latitude] of ring) {
          bbox.minLon = Math.min(bbox.minLon, longitude);
          bbox.maxLon = Math.max(bbox.maxLon, longitude);
          bbox.minLat = Math.min(bbox.minLat, latitude);
          bbox.maxLat = Math.max(bbox.maxLat, latitude);
        }
      }
    }
  }

  return bbox;
}

function getPolygons(feature: MapRegionFeature) {
  if (feature.geometry.type === "Polygon") return [feature.geometry.coordinates as number[][][]];
  return feature.geometry.coordinates as number[][][][];
}

function projectPoint(longitude: number, latitude: number, bbox: BBox): [number, number] {
  const availableWidth = VIEWBOX_WIDTH - MAP_PADDING * 2;
  const availableHeight = VIEWBOX_HEIGHT - MAP_PADDING * 2;
  const lonSpan = bbox.maxLon - bbox.minLon || 1;
  const latSpan = bbox.maxLat - bbox.minLat || 1;
  const scale = Math.max(availableWidth / lonSpan, availableHeight / latSpan);
  const mapWidth = lonSpan * scale;
  const mapHeight = latSpan * scale;
  const offsetX = (VIEWBOX_WIDTH - mapWidth) / 2;
  const offsetY = (VIEWBOX_HEIGHT - mapHeight) / 2;
  const x = offsetX + (longitude - bbox.minLon) * scale;
  const y = offsetY + (bbox.maxLat - latitude) * scale;
  return [x, y];
}

function normalize(value: string) {
  return value
    .normalize("NFD")
    .replace(/[\u0300-\u036f]/g, "")
    .toLowerCase()
    .trim();
}
