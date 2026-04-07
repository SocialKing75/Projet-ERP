import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import api from "./client";
import type { ProjectsStatusResponse, ProjectLaunchResponse } from "../types";

export function useProjectsStatus() {
  return useQuery({
    queryKey: ["projects-status"],
    queryFn: () => api.get<ProjectsStatusResponse>("/api/settings/projects/status"),
    refetchInterval: 30000,
  });
}

export function useLaunchProject() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (projectKey: string) =>
      api.post<ProjectLaunchResponse>(`/api/settings/projects/${projectKey}/launch`),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["projects-status"] });
    },
  });
}
