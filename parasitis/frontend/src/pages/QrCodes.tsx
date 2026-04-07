import { useMemo, useState } from "react";
import { Link } from "react-router-dom";
import { useQueries } from "@tanstack/react-query";
import api from "../api/client";
import { useWorkflows } from "../api/workflows";
import type { Workflow, WorkflowListItem } from "../types";
import { cn, formatTime } from "../lib/utils";

const FILTER_OPTIONS = [
  { value: "all", label: "Tous" },
  { value: "ok", label: "OK" },
  { value: "pending", label: "En cours" },
  { value: "error", label: "Erreur" },
];

type DerivedStatus = "ok" | "pending" | "error" | "unknown";

function getStepStatusLabel(status: string | undefined) {
  switch (status) {
    case "done":
      return "OK";
    case "failed":
      return "Erreur";
    case "running":
      return "En cours";
    case "waiting":
      return "En attente";
    case "pending":
      return "En attente";
    default:
      return "Inconnu";
  }
}

function getDerivedStatusQr(detail?: Workflow): DerivedStatus {
  const stepA = detail?.steps?.generate_qrcodes;
  const stepB = detail?.steps?.update_qrcodes;
  if (!stepA || !stepB) return "unknown";
  if (stepA.status === "failed" || stepB.status === "failed") return "error";
  if (stepA.status === "done" && stepB.status === "done") return "ok";
  return "pending";
}

function getDerivedStatusLabel(status: DerivedStatus) {
  switch (status) {
    case "ok":
      return "OK";
    case "error":
      return "Erreur";
    case "unknown":
      return "Inconnu";
    default:
      return "En cours";
  }
}

function getDerivedStatusClass(status: DerivedStatus) {
  switch (status) {
    case "ok":
      return "bg-green-500/10 text-green-600";
    case "error":
      return "bg-red-500/10 text-red-600";
    case "unknown":
      return "bg-muted text-muted-foreground";
    default:
      return "bg-yellow-500/10 text-yellow-700";
  }
}

function matchesFilter(status: DerivedStatus, filter: string) {
  if (filter === "all") return true;
  if (filter === "pending") return status === "pending" || status === "unknown";
  return status === filter;
}

function QrRow({ workflow, detail }: { workflow: WorkflowListItem; detail?: Workflow }) {
  const derived = getDerivedStatusQr(detail);
  const stepA = detail?.steps?.generate_qrcodes?.status;
  const stepB = detail?.steps?.update_qrcodes?.status;

  return (
    <div className="flex items-center gap-4 p-4 border-b last:border-b-0 hover:bg-muted/50 transition-colors">
      <div className="flex-1 min-w-0">
        <Link
          to={`/workflows/${workflow.item_id}`}
          className="font-medium hover:text-primary transition-colors"
        >
          {workflow.item_name || `Item ${workflow.item_id}`}
        </Link>
        <p className="text-sm text-muted-foreground truncate">
          #{workflow.item_id} - {formatTime(workflow.started_at)}
        </p>
        <p className="text-xs text-muted-foreground mt-1">
          generate_qrcodes: {getStepStatusLabel(stepA)}
        </p>
        <p className="text-xs text-muted-foreground">
          update_qrcodes: {getStepStatusLabel(stepB)}
        </p>
      </div>

      <span
        className={cn(
          "text-xs font-medium px-2.5 py-1 rounded-full whitespace-nowrap",
          getDerivedStatusClass(derived)
        )}
      >
        {getDerivedStatusLabel(derived)}
      </span>
    </div>
  );
}

export function QrCodes() {
  const [filter, setFilter] = useState("all");
  const [page, setPage] = useState(1);

  const { data, isLoading, error } = useWorkflows({ page, page_size: 20 });

  const detailQueries = useQueries({
    queries: (data?.items ?? []).map((wf) => ({
      queryKey: ["workflow", wf.item_id],
      queryFn: () => api.get<Workflow>(`/api/workflows/${wf.item_id}`),
      enabled: !!wf.item_id,
      refetchInterval: 5000,
    })),
  });

  const detailsById = useMemo(() => {
    const map = new Map<string, Workflow>();
    (data?.items ?? []).forEach((wf, i) => {
      const q = detailQueries[i];
      if (q?.data) map.set(wf.item_id, q.data);
    });
    return map;
  }, [data?.items, detailQueries]);

  const filteredItems = useMemo(() => {
    if (!data?.items) return [] as WorkflowListItem[];
    return data.items.filter((wf) => {
      const detail = detailsById.get(wf.item_id);
      const derived = getDerivedStatusQr(detail);
      return matchesFilter(derived, filter);
    });
  }, [data?.items, detailsById, filter]);

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold">QR Codes</h1>
        <p className="text-muted-foreground">
          Suivi de generation et mise a jour des QR codes
        </p>
      </div>

      <div className="flex flex-col sm:flex-row gap-4">
        <select
          value={filter}
          onChange={(e) => setFilter(e.target.value)}
          className="px-4 py-2 rounded-md border bg-background focus:outline-none focus:ring-2 focus:ring-ring"
        >
          {FILTER_OPTIONS.map((opt) => (
            <option key={opt.value} value={opt.value}>
              {opt.label}
            </option>
          ))}
        </select>
      </div>

      <div className="rounded-lg border bg-card">
        {isLoading ? (
          <div className="p-8 text-center text-muted-foreground">Chargement...</div>
        ) : error ? (
          <div className="p-8 text-center text-destructive">
            Erreur: {(error as Error).message}
          </div>
        ) : filteredItems.length === 0 ? (
          <div className="p-8 text-center text-muted-foreground">
            Aucun workflow
          </div>
        ) : (
          <div>
            {filteredItems.map((wf) => (
              <QrRow key={wf.item_id} workflow={wf} detail={detailsById.get(wf.item_id)} />
            ))}
          </div>
        )}

        {data && data.total > 0 && (
          <div className="flex items-center justify-between p-4 border-t">
            <span className="text-sm text-muted-foreground">
              {data.total} workflow{data.total > 1 ? "s" : ""}
            </span>
            <div className="flex items-center gap-2">
              <button
                onClick={() => setPage((p) => Math.max(1, p - 1))}
                disabled={page === 1}
                className="p-2 rounded-md border hover:bg-secondary disabled:opacity-50 disabled:cursor-not-allowed"
              >
                Precedent
              </button>
              <span className="text-sm">
                Page {page} / {Math.ceil(data.total / data.page_size)}
              </span>
              <button
                onClick={() => setPage((p) => p + 1)}
                disabled={!data.has_more}
                className="p-2 rounded-md border hover:bg-secondary disabled:opacity-50 disabled:cursor-not-allowed"
              >
                Suivant
              </button>
            </div>
          </div>
        )}
      </div>
    </div>
  );
}
