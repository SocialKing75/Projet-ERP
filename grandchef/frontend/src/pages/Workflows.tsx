import { useState } from "react";
import { Link } from "react-router-dom";
import { Search, RefreshCw, Trash2, XCircle, ChevronLeft, ChevronRight } from "lucide-react";
import { useWorkflows, useDeleteWorkflow, useCancelWorkflow, useRetryWorkflow } from "../api/workflows";
import { cn, formatTime, getStatusBgColor, getStatusLabel } from "../lib/utils";
import { STEP_KEYS, STEP_LABELS } from "../types";
import type { WorkflowListItem, StepStatus } from "../types";

const STATUS_OPTIONS = [
  { value: "", label: "Tous" },
  { value: "running", label: "En cours" },
  { value: "waiting_kizeo", label: "En attente" },
  { value: "done", label: "Termines" },
  { value: "failed", label: "Echecs" },
];

function StepIndicator({ status }: { status: StepStatus }) {
  const colors: Record<StepStatus, string> = {
    pending: "bg-muted",
    running: "bg-blue-500 animate-pulse",
    done: "bg-green-500",
    failed: "bg-red-500",
    waiting: "bg-yellow-500",
  };
  return <div className={cn("h-2 w-2 rounded-full", colors[status])} />;
}

function WorkflowRow({ workflow }: { workflow: WorkflowListItem }) {
  const deleteWorkflow = useDeleteWorkflow();
  const cancelWorkflow = useCancelWorkflow();
  const retryWorkflow = useRetryWorkflow();

  const canRetry = workflow.status === "failed";
  const canCancel = workflow.status === "running" || workflow.status === "waiting_kizeo";
  const canDelete = workflow.status !== "running";

  return (
    <div className="flex items-center gap-4 p-4 border-b last:border-b-0 hover:bg-muted/50 transition-colors">
      {/* Info */}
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
      </div>

      {/* Progress */}
      <div className="hidden md:flex items-center gap-1">
        {STEP_KEYS.map((step, i) => {
          const currentIndex = STEP_KEYS.findIndex((s) => s === workflow.current_step);
          return (
          <div key={step} className="group relative">
            <StepIndicator
              status={
                workflow.current_step === step
                  ? "running"
                  : i < currentIndex
                  ? "done"
                  : workflow.status === "failed" && workflow.current_step === step
                  ? "failed"
                  : "pending"
              }
            />
            <div className="absolute bottom-full left-1/2 -translate-x-1/2 mb-2 px-2 py-1 bg-popover text-popover-foreground text-xs rounded shadow-lg opacity-0 group-hover:opacity-100 transition-opacity pointer-events-none whitespace-nowrap z-10">
              {STEP_LABELS[step]}
            </div>
          </div>
        );
        })}
      </div>

      {/* Status */}
      <span
        className={cn(
          "text-xs font-medium px-2.5 py-1 rounded-full whitespace-nowrap",
          getStatusBgColor(workflow.status)
        )}
      >
        {getStatusLabel(workflow.status)}
      </span>

      {/* Actions */}
      <div className="flex items-center gap-1">
        {canRetry && (
          <button
            onClick={() => retryWorkflow.mutate({ itemId: workflow.item_id })}
            disabled={retryWorkflow.isPending}
            className="p-2 rounded-md hover:bg-secondary transition-colors"
            title="Relancer"
          >
            <RefreshCw className={cn("h-4 w-4", retryWorkflow.isPending && "animate-spin")} />
          </button>
        )}
        {canCancel && (
          <button
            onClick={() => cancelWorkflow.mutate(workflow.item_id)}
            disabled={cancelWorkflow.isPending}
            className="p-2 rounded-md hover:bg-destructive/10 hover:text-destructive transition-colors"
            title="Annuler"
          >
            <XCircle className="h-4 w-4" />
          </button>
        )}
        {canDelete && (
          <button
            onClick={() => {
              if (confirm("Supprimer ce workflow ?")) {
                deleteWorkflow.mutate(workflow.item_id);
              }
            }}
            disabled={deleteWorkflow.isPending}
            className="p-2 rounded-md hover:bg-destructive/10 hover:text-destructive transition-colors"
            title="Supprimer"
          >
            <Trash2 className="h-4 w-4" />
          </button>
        )}
      </div>
    </div>
  );
}

export function Workflows() {
  const [status, setStatus] = useState("");
  const [search, setSearch] = useState("");
  const [page, setPage] = useState(1);

  const { data, isLoading, error } = useWorkflows({
    status: status || undefined,
    search: search || undefined,
    page,
    page_size: 20,
  });

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold">Workflows</h1>
        <p className="text-muted-foreground">
          Gestion et suivi des workflows
        </p>
      </div>

      {/* Filtres */}
      <div className="flex flex-col sm:flex-row gap-4">
        <div className="relative flex-1">
          <Search className="absolute left-3 top-1/2 -translate-y-1/2 h-4 w-4 text-muted-foreground" />
          <input
            type="text"
            placeholder="Rechercher par ID ou nom..."
            value={search}
            onChange={(e) => {
              setSearch(e.target.value);
              setPage(1);
            }}
            className="w-full pl-10 pr-4 py-2 rounded-md border bg-background focus:outline-none focus:ring-2 focus:ring-ring"
          />
        </div>
        <select
          value={status}
          onChange={(e) => {
            setStatus(e.target.value);
            setPage(1);
          }}
          className="px-4 py-2 rounded-md border bg-background focus:outline-none focus:ring-2 focus:ring-ring"
        >
          {STATUS_OPTIONS.map((opt) => (
            <option key={opt.value} value={opt.value}>
              {opt.label}
            </option>
          ))}
        </select>
      </div>

      {/* Liste */}
      <div className="rounded-lg border bg-card">
        {isLoading ? (
          <div className="p-8 text-center text-muted-foreground">
            Chargement...
          </div>
        ) : error ? (
          <div className="p-8 text-center text-destructive">
            Erreur: {(error as Error).message}
          </div>
        ) : data?.items?.length === 0 ? (
          <div className="p-8 text-center text-muted-foreground">
            Aucun workflow trouve
          </div>
        ) : (
          <div>
            {data?.items?.map((wf) => (
              <WorkflowRow key={wf.item_id} workflow={wf} />
            ))}
          </div>
        )}

        {/* Pagination */}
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
                <ChevronLeft className="h-4 w-4" />
              </button>
              <span className="text-sm">
                Page {page} / {Math.ceil(data.total / data.page_size)}
              </span>
              <button
                onClick={() => setPage((p) => p + 1)}
                disabled={!data.has_more}
                className="p-2 rounded-md border hover:bg-secondary disabled:opacity-50 disabled:cursor-not-allowed"
              >
                <ChevronRight className="h-4 w-4" />
              </button>
            </div>
          </div>
        )}
      </div>
    </div>
  );
}
