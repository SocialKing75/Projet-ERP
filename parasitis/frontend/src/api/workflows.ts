import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import api from "./client";
import type { WorkflowListResponse, Workflow, WorkflowStats } from "../types";

interface WorkflowFilters {
  status?: string;
  search?: string;
  page?: number;
  page_size?: number;
}

// Liste des workflows avec pagination
export function useWorkflows(filters?: WorkflowFilters) {
  return useQuery({
    queryKey: ["workflows", filters],
    queryFn: () =>
      api.get<WorkflowListResponse>("/api/workflows", {
        params: filters as Record<string, string | number | undefined>,
      }),
    refetchInterval: 3000, // Polling toutes les 3 secondes
  });
}

// Detail d'un workflow
export function useWorkflow(itemId: string) {
  return useQuery({
    queryKey: ["workflow", itemId],
    queryFn: () => api.get<Workflow>(`/api/workflows/${itemId}`),
    enabled: !!itemId,
    refetchInterval: 2000,
  });
}

// Statistiques
export function useWorkflowStats() {
  return useQuery({
    queryKey: ["workflow-stats"],
    queryFn: () => api.get<WorkflowStats>("/api/workflows/stats"),
    refetchInterval: 5000,
  });
}

// Creer un workflow
export function useCreateWorkflow() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (data: { board_id: string; item_id: string }) =>
      api.post("/api/workflows", data),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["workflows"] });
      queryClient.invalidateQueries({ queryKey: ["workflow-stats"] });
    },
  });
}

// Relancer un workflow
export function useRetryWorkflow() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: ({ itemId, fromStep }: { itemId: string; fromStep?: string }) =>
      api.post(`/api/workflows/${itemId}/retry`, { from_step: fromStep }),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["workflows"] });
      queryClient.invalidateQueries({ queryKey: ["workflow-stats"] });
    },
  });
}

// Supprimer un workflow
export function useDeleteWorkflow() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (itemId: string) => api.delete(`/api/workflows/${itemId}`),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["workflows"] });
      queryClient.invalidateQueries({ queryKey: ["workflow-stats"] });
    },
  });
}

// Annuler un workflow
export function useCancelWorkflow() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (itemId: string) => api.patch(`/api/workflows/${itemId}/cancel`),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["workflows"] });
      queryClient.invalidateQueries({ queryKey: ["workflow-stats"] });
    },
  });
}
