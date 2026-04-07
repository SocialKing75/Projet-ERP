import { Activity, CheckCircle, Clock, XCircle, TrendingUp } from "lucide-react";
import { useWorkflowStats, useWorkflows } from "../api/workflows";
import { useServicesStatus } from "../api/services";
import { useLaunchProject, useProjectsStatus } from "../api/projects";
import { formatDuration, getStatusBgColor, getStatusLabel, formatTime } from "../lib/utils";
import { cn } from "../lib/utils";
import { Link } from "react-router-dom";

function StatCard({
  title,
  value,
  icon: Icon,
  color,
  subtitle,
}: {
  title: string;
  value: number | string;
  icon: React.ComponentType<{ className?: string }>;
  color: string;
  subtitle?: string;
}) {
  return (
    <div className="rounded-lg border bg-card p-6">
      <div className="flex items-center justify-between">
        <div>
          <p className="text-sm font-medium text-muted-foreground">{title}</p>
          <p className="text-3xl font-bold mt-1">{value}</p>
          {subtitle && (
            <p className="text-xs text-muted-foreground mt-1">{subtitle}</p>
          )}
        </div>
        <div className={cn("rounded-full p-3", color)}>
          <Icon className="h-6 w-6" />
        </div>
      </div>
    </div>
  );
}

function ServiceBadge({ name, connected }: { name: string; connected: boolean }) {
  return (
    <div className="flex items-center gap-2 rounded-md border px-3 py-2">
      <div
        className={cn(
          "h-2 w-2 rounded-full",
          connected ? "bg-green-500" : "bg-red-500"
        )}
      />
      <span className="text-sm">{name}</span>
    </div>
  );
}

function ProjectBadge({
  label,
  active,
  reason,
  canLaunch,
  onLaunch,
  isLaunching,
}: {
  label: string;
  active: boolean;
  reason?: string;
  canLaunch: boolean;
  onLaunch: () => void;
  isLaunching: boolean;
}) {
  const canLaunchNow = canLaunch && (!reason || reason === "Not launched");
  return (
    <div className="flex items-start justify-between gap-3 rounded-md border px-3 py-2">
      <div className="min-w-0">
        <p className="text-sm font-medium truncate">{label}</p>
        {reason && !active && (
          <p className="text-xs text-muted-foreground mt-1">{reason}</p>
        )}
      </div>
      <div className="flex items-center gap-2">
        <span
          className={cn(
            "text-xs font-medium px-2 py-1 rounded-full whitespace-nowrap",
            active ? "bg-green-500/10 text-green-600" : "bg-red-500/10 text-red-600"
          )}
        >
          {active ? "Actif" : "Inactif"}
        </span>
        {canLaunch && (
          <button
            type="button"
            onClick={onLaunch}
            disabled={isLaunching || !canLaunchNow}
            className="text-xs px-2 py-1 rounded-md border hover:bg-secondary disabled:opacity-50"
          >
            {active ? "Relancer" : "Lancer"}
          </button>
        )}
      </div>
    </div>
  );
}

export function Dashboard() {
  const { data: stats } = useWorkflowStats();
  const { data: workflows } = useWorkflows({ page_size: 5 });
  const { data: services } = useServicesStatus();
  const { data: projects } = useProjectsStatus();
  const launchProject = useLaunchProject();

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold">Dashboard</h1>
        <p className="text-muted-foreground">
          Vue d'ensemble des workflows et services
        </p>
      </div>

      {/* Stats */}
      <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-4">
        <StatCard
          title="En cours"
          value={stats?.running ?? 0}
          icon={Activity}
          color="bg-blue-500/10 text-blue-500"
        />
        <StatCard
          title="En attente"
          value={stats?.waiting ?? 0}
          icon={Clock}
          color="bg-yellow-500/10 text-yellow-600"
        />
        <StatCard
          title="Termines"
          value={stats?.done ?? 0}
          icon={CheckCircle}
          color="bg-green-500/10 text-green-500"
        />
        <StatCard
          title="Echecs"
          value={stats?.failed ?? 0}
          icon={XCircle}
          color="bg-red-500/10 text-red-500"
        />
      </div>

      {/* Stats supplementaires */}
      <div className="grid gap-4 md:grid-cols-2">
        <div className="rounded-lg border bg-card p-6">
          <div className="flex items-center gap-2 mb-4">
            <TrendingUp className="h-5 w-5 text-primary" />
            <h2 className="font-semibold">Performance</h2>
          </div>
          <div className="space-y-4">
            <div className="flex justify-between">
              <span className="text-muted-foreground">Taux de reussite</span>
              <span className="font-medium">
                {stats?.success_rate?.toFixed(1) ?? 0}%
              </span>
            </div>
            <div className="flex justify-between">
              <span className="text-muted-foreground">Duree moyenne</span>
              <span className="font-medium">
                {formatDuration(stats?.avg_duration_seconds)}
              </span>
            </div>
            <div className="flex justify-between">
              <span className="text-muted-foreground">Total workflows</span>
              <span className="font-medium">{stats?.total ?? 0}</span>
            </div>
          </div>
        </div>

        {/* Services */}
        <div className="rounded-lg border bg-card p-6">
          <h2 className="font-semibold mb-4">Services connectes</h2>
          <div className="flex flex-wrap gap-2">
            {services && (
              <>
                <ServiceBadge name="Monday" connected={services.monday.connected} />
                <ServiceBadge name="Kizeo" connected={services.kizeo.connected} />
                <ServiceBadge name="YouSign" connected={services.yousign.connected} />
                <ServiceBadge name="Dropbox" connected={services.dropbox.connected} />
                <ServiceBadge name="Fidealis" connected={services.fidealis.connected} />
                <ServiceBadge name="QR Code" connected={services.qrcode.connected} />
              </>
            )}
          </div>
        </div>
      </div>

      {/* Projets */}
      <div className="rounded-lg border bg-card p-6">
        <h2 className="font-semibold mb-4">Projets</h2>
        {projects?.projects?.length ? (
          <div className="grid gap-2 md:grid-cols-2">
            {projects.projects.map((project) => (
              <ProjectBadge
                key={project.key}
                label={project.label}
                active={project.active}
                reason={project.reason}
                canLaunch={project.can_launch}
                isLaunching={launchProject.isPending}
                onLaunch={() => launchProject.mutate(project.key)}
              />
            ))}
          </div>
        ) : (
          <div className="text-sm text-muted-foreground">Aucun projet</div>
        )}
      </div>

      {/* Workflows recents */}
      <div className="rounded-lg border bg-card">
        <div className="flex items-center justify-between p-6 pb-4">
          <h2 className="font-semibold">Workflows recents</h2>
          <Link
            to="/workflows"
            className="text-sm text-primary hover:underline"
          >
            Voir tout
          </Link>
        </div>
        <div className="border-t">
          {workflows?.items?.length === 0 ? (
            <div className="p-8 text-center text-muted-foreground">
              Aucun workflow
            </div>
          ) : (
            <div className="divide-y">
              {workflows?.items?.map((wf) => (
                <Link
                  key={wf.item_id}
                  to={`/workflows/${wf.item_id}`}
                  className="flex items-center justify-between p-4 hover:bg-muted/50 transition-colors"
                >
                  <div>
                    <p className="font-medium">
                      {wf.item_name || `Item ${wf.item_id}`}
                    </p>
                    <p className="text-sm text-muted-foreground">
                      #{wf.item_id} - {formatTime(wf.started_at)}
                    </p>
                  </div>
                  <div className="flex items-center gap-4">
                    <div className="w-24 bg-muted rounded-full h-2">
                      <div
                        className={cn(
                          "h-2 rounded-full transition-all",
                          wf.status === "done"
                            ? "bg-green-500"
                            : wf.status === "failed"
                            ? "bg-red-500"
                            : "bg-blue-500"
                        )}
                        style={{ width: `${wf.progress}%` }}
                      />
                    </div>
                    <span
                      className={cn(
                        "text-xs font-medium px-2 py-1 rounded-full",
                        getStatusBgColor(wf.status)
                      )}
                    >
                      {getStatusLabel(wf.status)}
                    </span>
                  </div>
                </Link>
              ))}
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
