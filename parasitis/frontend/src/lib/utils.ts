import { type ClassValue, clsx } from "clsx";
import { twMerge } from "tailwind-merge";

export function cn(...inputs: ClassValue[]) {
  return twMerge(clsx(inputs));
}

export function formatTime(iso: string | undefined): string {
  if (!iso) return "";
  const d = new Date(iso);
  return d.toLocaleString("fr-FR", {
    day: "2-digit",
    month: "2-digit",
    hour: "2-digit",
    minute: "2-digit",
    second: "2-digit",
  });
}

export function formatDuration(seconds: number | undefined): string {
  if (!seconds) return "-";
  if (seconds < 60) return `${Math.round(seconds)}s`;
  if (seconds < 3600) return `${Math.round(seconds / 60)}min`;
  return `${Math.round(seconds / 3600)}h`;
}

export function getStatusColor(status: string): string {
  switch (status) {
    case "running":
      return "text-blue-500";
    case "waiting_kizeo":
      return "text-yellow-500";
    case "done":
      return "text-green-500";
    case "failed":
      return "text-red-500";
    case "cancelled":
      return "text-gray-500";
    default:
      return "text-gray-400";
  }
}

export function getStatusBgColor(status: string): string {
  switch (status) {
    case "running":
      return "bg-blue-500/10 text-blue-500";
    case "waiting_kizeo":
      return "bg-yellow-500/10 text-yellow-600";
    case "done":
      return "bg-green-500/10 text-green-500";
    case "failed":
      return "bg-red-500/10 text-red-500";
    case "cancelled":
      return "bg-gray-500/10 text-gray-500";
    default:
      return "bg-gray-500/10 text-gray-400";
  }
}

export function getStatusLabel(status: string): string {
  switch (status) {
    case "running":
      return "En cours";
    case "waiting_kizeo":
      return "En attente";
    case "done":
      return "Termine";
    case "failed":
      return "Echec";
    case "cancelled":
      return "Annule";
    default:
      return status;
  }
}
