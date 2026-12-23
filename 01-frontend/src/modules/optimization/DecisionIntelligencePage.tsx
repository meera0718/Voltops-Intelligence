import React from "react";
import { Link, useParams } from "react-router-dom";
import { ArrowLeft, Lightbulb } from "lucide-react";
import { PageHeader } from "@/components/common/PageHeader";
import { StatusBadge } from "@/components/common/StatusBadge";
import { Button } from "@/components/ui/Button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/Card";
import { Select } from "@/components/ui/Input";
import { useBackendOptimizationDetailQuery, useBackendOptimizationRunsQuery } from "@/hooks/use-backend-data";
import { useOptimizationRunsQuery } from "@/hooks/use-voltops-queries";
import { useAuthStore } from "@/stores/auth-store";
import { useFilterStore } from "@/stores/filter-store";

export const DecisionIntelligencePage: React.FC = () => {
  const { runId } = useParams<{ runId: string }>();
  const accessToken = useAuthStore((s) => s.accessToken);
  const { data: backendRunsResp } = useBackendOptimizationRunsQuery();
  const backendRuns = backendRunsResp?.items ?? [];
  const selectedBackendId = runId && backendRuns.some((r) => r.id === runId) ? runId : backendRuns[0]?.id;
  const { data: backendDetail } = useBackendOptimizationDetailQuery(
    accessToken ? selectedBackendId : undefined,
  );
  const { data: runsResp } = useOptimizationRunsQuery("all");
  const setSelectedOptimizationRunId = useFilterStore((s) => s.setSelectedOptimizationRunId);
  const runs = runsResp?.data ?? [];
  const activeRun = runs.find((r) => r.id === runId) ?? runs[0];

  return (
    <div className="space-y-5">
      <PageHeader
        title="Optimization Decision Intelligence"
        description="Transparent audit trail explaining vehicle selection, rejections, charging windows, power caps, and tariff trade-offs (Demo Simulated explanations)."
        breadcrumbs={[
          { label: "Optimization", to: "/app/optimization" },
          { label: activeRun?.id ?? "Decision Intelligence" },
        ]}
        badge={activeRun?.validationStatus ?? "DEMO_SIMULATED"}
        actions={
          <>
            <Select
              aria-label="Inspect run"
              value={activeRun?.id ?? ""}
              onChange={(e) => setSelectedOptimizationRunId(e.target.value)}
              className="w-56 text-xs"
            >
              {runs.map((r) => (
                <option key={r.id} value={r.id}>
                  {r.id} — {r.name}
                </option>
              ))}
            </Select>
            <Link to="/app/optimization">
              <Button variant="outline" size="sm">
                <ArrowLeft className="h-3.5 w-3.5" /> Optimization Center
              </Button>
            </Link>
          </>
        }
      />

      <div className="grid gap-4 md:grid-cols-2">
        {(backendDetail
          ? backendDetail.explanations.map((e) => ({
              id: e.id,
              category: e.category,
              title: e.title,
              summary: e.summary,
              entityRef: e.entity_ref,
              metricsDetail: e.metrics_detail,
              severity: e.severity,
              isDemoGenerated: false,
            }))
          : (activeRun?.explanations ?? [])
        ).map((exp) => (
          <Card key={exp.id} className="bg-cream-50">
            <CardHeader>
              <div className="flex items-start justify-between gap-2">
                <CardTitle className="flex items-center gap-2 text-sm">
                  <Lightbulb className="h-4 w-4 text-olive" />
                  {exp.title}
                </CardTitle>
                <StatusBadge
                  label={exp.severity}
                  tone={
                    exp.severity === "violation"
                      ? "danger"
                      : exp.severity === "warning"
                        ? "warning"
                        : exp.severity === "success"
                          ? "success"
                          : "info"
                  }
                />
              </div>
              <CardDescription>
                Category: {exp.category.replace(/_/g, " ")} · Target: {exp.entityRef}
              </CardDescription>
            </CardHeader>
            <CardContent className="space-y-2 text-xs">
              <p className="leading-relaxed text-forest-500">{exp.summary}</p>
              <div className="rounded border border-oat bg-oat-50 px-3 py-1.5 font-mono text-[11px] text-forest">
                {exp.metricsDetail}
              </div>
              {exp.isDemoGenerated && (
                <p className="text-[10px] font-semibold uppercase tracking-wider text-olive-700">
                  Demo-generated placeholder explanation (not an OR-Tools solver proof)
                </p>
              )}
            </CardContent>
          </Card>
        ))}
      </div>
    </div>
  );
};
