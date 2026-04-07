import { useQuery, useMutation } from "@tanstack/react-query";
import api from "./client";
import type { ServicesStatus, ServiceTestResponse } from "../types";

// Statut de tous les services
export function useServicesStatus() {
  return useQuery({
    queryKey: ["services-status"],
    queryFn: () => api.get<ServicesStatus>("/api/services/status"),
    refetchInterval: 30000, // Refresh toutes les 30 secondes
  });
}

// Test d'un service specifique
export function useTestService() {
  return useMutation({
    mutationFn: (service: string) =>
      api.post<ServiceTestResponse>(`/api/services/test/${service}`),
  });
}
