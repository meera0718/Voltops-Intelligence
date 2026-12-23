import React, { useEffect, useRef, useState } from "react";
import maplibregl from "maplibre-gl";
import { MapPin, Navigation, Radio } from "lucide-react";
import type { DeliveryOrder, Depot, Vehicle } from "@/types";
import { StatusBadge } from "@/components/common/StatusBadge";
import { cn } from "@/utils/cn";

interface FleetOperationsMapProps {
  depots: Depot[];
  vehicles: Vehicle[];
  orders?: DeliveryOrder[];
  selectedVehicleId: string | null;
  onSelectVehicle: (vehicleId: string) => void;
  heightClass?: string;
}

const OFFLINE_STYLE: maplibregl.StyleSpecification = {
  version: 8,
  sources: {},
  layers: [
    {
      id: "background",
      type: "background",
      paint: { "background-color": "#EFE6D1" },
    },
  ],
};

/**
 * Interactive Fleet Operations Map powered by MapLibre GL JS.
 * Uses VITE_MAP_STYLE_URL when configured, or falls back gracefully to a built-in
 * Forest Luxury vector canvas with GeoJSON routes and interactive simulated markers.
 */
export const FleetOperationsMap: React.FC<FleetOperationsMapProps> = ({
  depots,
  vehicles,
  orders = [],
  selectedVehicleId,
  onSelectVehicle,
  heightClass = "h-[380px]",
}) => {
  const mapContainerRef = useRef<HTMLDivElement | null>(null);
  const mapRef = useRef<maplibregl.Map | null>(null);
  const markersRef = useRef<maplibregl.Marker[]>([]);
  const [mapFailed, setMapFailed] = useState(false);

  const customStyleUrl = import.meta.env.VITE_MAP_STYLE_URL as string | undefined;
  const centerDepot = depots[0];

  useEffect(() => {
    const container = mapContainerRef.current;
    if (!container) return;

    try {
      const map = new maplibregl.Map({
        container,
        style: customStyleUrl || OFFLINE_STYLE,
        center: [centerDepot?.lng ?? -87.6625, centerDepot?.lat ?? 41.8868],
        zoom: 11.2,
        attributionControl: false,
      });

      map.addControl(new maplibregl.NavigationControl({ showCompass: false }), "top-right");

      map.on("load", () => {
        const routeFeatures = orders
          .filter((o) => o.status === "in_progress" || o.status === "assigned")
          .map((o) => ({
            type: "Feature" as const,
            properties: { orderNumber: o.orderNumber },
            geometry: {
              type: "LineString" as const,
              coordinates: [
                [o.pickup.lng, o.pickup.lat],
                [o.destination.lng, o.destination.lat],
              ],
            },
          }));

        if (!map.getSource("routes")) {
          map.addSource("routes", {
            type: "geojson",
            data: { type: "FeatureCollection", features: routeFeatures },
          });
          map.addLayer({
            id: "route-lines",
            type: "line",
            source: "routes",
            paint: {
              "line-color": "#78864A",
              "line-width": 2.5,
              "line-dasharray": [2, 1.5],
            },
          });
        }
      });

      map.on("error", () => {
        // Ignore external tile errors in offline environments
      });

      mapRef.current = map;

      return () => {
        markersRef.current.forEach((m) => m.remove());
        markersRef.current = [];
        map.remove();
        mapRef.current = null;
      };
    } catch {
      setMapFailed(true);
      return undefined;
    }
  }, [centerDepot?.lat, centerDepot?.lng, customStyleUrl, orders]);

  useEffect(() => {
    const map = mapRef.current;
    if (!map) return;

    markersRef.current.forEach((m) => m.remove());
    markersRef.current = [];

    depots.forEach((depot) => {
      const el = document.createElement("div");
      el.className =
        "flex h-7 w-7 items-center justify-center rounded-md border-2 border-[#F5EEDC] bg-[#174D36] text-[10px] font-bold text-[#F5EEDC] shadow";
      el.title = `${depot.name} (Simulated Coordinate)`;
      el.textContent = "D";
      const marker = new maplibregl.Marker({ element: el })
        .setLngLat([depot.lng, depot.lat])
        .addTo(map);
      markersRef.current.push(marker);
    });

    vehicles.forEach((v) => {
      const isSelected = v.id === selectedVehicleId;
      const btn = document.createElement("button");
      btn.type = "button";
      btn.className = cn(
        "flex items-center gap-1 rounded-full border px-2 py-0.5 text-[10px] font-bold shadow transition-transform",
        isSelected
          ? "scale-110 border-[#F5EEDC] bg-[#174D36] text-[#F5EEDC]"
          : v.status === "charging"
            ? "border-[#174D36] bg-[#EBF0DC] text-[#174D36]"
            : v.status === "maintenance"
              ? "border-[#7E2424] bg-[#F5E1E1] text-[#7E2424]"
              : "border-[#78864A] bg-[#FCF9F3] text-[#174D36]",
      );
      btn.textContent = `${v.code.replace("EV-", "")} · ${v.currentSocPct}%`;
      btn.onclick = () => onSelectVehicle(v.id);
      const marker = new maplibregl.Marker({ element: btn })
        .setLngLat([v.telemetry.lng, v.telemetry.lat])
        .addTo(map);
      markersRef.current.push(marker);
    });
  }, [depots, onSelectVehicle, selectedVehicleId, vehicles]);

  return (
    <div className="relative overflow-hidden rounded-lg border border-oat bg-oat-50">
      <div className="flex flex-wrap items-center justify-between gap-2 border-b border-oat bg-cream-50 px-3.5 py-2 text-xs">
        <div className="flex items-center gap-2 font-semibold text-forest">
          <Navigation className="h-3.5 w-3.5 text-olive" />
          <span>MapLibre Fleet Operations Canvas</span>
          <span className="rounded bg-olive-100 px-1.5 py-0.5 text-[10px] font-bold text-olive-800">
            SIMULATED POSITIONS
          </span>
        </div>
        <span className="text-[11px] text-forest-400">
          {customStyleUrl ? "External Tile Style" : "Built-in Vector Fallback (Set VITE_MAP_STYLE_URL for tiles)"}
        </span>
      </div>

      {!mapFailed ? (
        <div ref={mapContainerRef} className={cn("w-full", heightClass)} />
      ) : (
        <div className={cn("flex flex-col items-center justify-center p-6 text-center", heightClass)}>
          <MapPin className="h-7 w-7 text-olive" />
          <p className="mt-2 text-xs font-semibold text-forest">
            WebGL Map Canvas unavailable in this environment — interactive simulated telemetry list below.
          </p>
        </div>
      )}

      {/* Interactive Accessible Vehicle Marker Strip (supports keyboard/test/fallback selection) */}
      <div className="flex flex-wrap items-center gap-2 border-t border-oat bg-cream-50 px-3.5 py-2.5">
        <span className="flex items-center gap-1 text-[11px] font-semibold uppercase tracking-wider text-forest-400">
          <Radio className="h-3 w-3 text-olive" />
          Simulated Vehicles:
        </span>
        {vehicles.map((v) => {
          const active = v.id === selectedVehicleId;
          return (
            <button
              key={v.id}
              type="button"
              onClick={() => onSelectVehicle(v.id)}
              className={cn(
                "inline-flex items-center gap-1.5 rounded-md border px-2 py-1 text-xs font-semibold transition-colors",
                active
                  ? "border-forest bg-forest text-cream"
                  : "border-oat-300 bg-cream hover:border-olive",
              )}
            >
              <span>{v.code}</span>
              <span className="tabular-nums opacity-80">{v.currentSocPct}%</span>
              {!active && <StatusBadge label={v.status} className="py-0 text-[10px]" />}
            </button>
          );
        })}
      </div>
    </div>
  );
};
