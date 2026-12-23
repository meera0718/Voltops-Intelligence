import React, { useEffect, useRef } from "react";
import * as echarts from "echarts";
import type { EChartsOption } from "echarts";
import { BRAND } from "@/constants/brand";

interface EChartWrapperProps {
  option: EChartsOption;
  height?: number;
  className?: string;
}

export const EChartWrapper: React.FC<EChartWrapperProps> = ({
  option,
  height = 280,
  className,
}) => {
  const containerRef = useRef<HTMLDivElement | null>(null);
  const chartRef = useRef<echarts.ECharts | null>(null);

  useEffect(() => {
    const el = containerRef.current;
    if (!el) return;

    // JSDOM lacks HTMLCanvasElement 2D context; skip ECharts canvas init when unavailable
    const probeCanvas = document.createElement("canvas");
    if (!probeCanvas.getContext || !probeCanvas.getContext("2d")) {
      return;
    }

    try {
      const instance = echarts.init(el);
      chartRef.current = instance;

      const observer = new ResizeObserver(() => {
        instance.resize();
      });
      observer.observe(el);

      return () => {
        observer.disconnect();
        try {
          instance.dispose();
        } catch {
          // Ignore disposal errors when canvas context is torn down
        }
        chartRef.current = null;
      };
    } catch {
      return undefined;
    }
  }, []);

  useEffect(() => {
    if (!chartRef.current) return;
    chartRef.current.setOption(
      {
        color: [...BRAND.colors.chartPalette],
        textStyle: {
          color: BRAND.colors.forest,
          fontFamily: '"Plus Jakarta Sans", Inter, system-ui, sans-serif',
        },
        tooltip: {
          backgroundColor: "#FCF9F3",
          borderColor: "#E9DFC8",
          textStyle: { color: "#174D36", fontSize: 12 },
        },
        ...option,
      },
      { notMerge: true },
    );
  }, [option]);

  return <div ref={containerRef} style={{ height }} className={className ?? "w-full"} />;
};
