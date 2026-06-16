"use client";

import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import { apiClient } from "@/lib/api-client";
import { toast } from "sonner";
import type { JobCreate, JobUpdate } from "@/types";

export function useJobs(params?: {
  status?: string;
  search?: string;
  page?: number;
  size?: number;
}) {
  return useQuery({
    queryKey: ["jobs", params],
    queryFn: () => apiClient.jobs.list(params),
  });
}

export function useJob(id: string) {
  return useQuery({
    queryKey: ["job", id],
    queryFn: () => apiClient.jobs.get(id),
    enabled: !!id,
  });
}

export function useCreateJob() {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: (data: JobCreate) => apiClient.jobs.create(data),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["jobs"] });
      toast.success("Job posting created successfully");
    },
    onError: (error: Error) => {
      toast.error(error.message || "Failed to create job posting");
    },
  });
}

export function useUpdateJob() {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: ({ id, data }: { id: string; data: JobUpdate }) =>
      apiClient.jobs.update(id, data),
    onSuccess: (_, variables) => {
      queryClient.invalidateQueries({ queryKey: ["jobs"] });
      queryClient.invalidateQueries({ queryKey: ["job", variables.id] });
      toast.success("Job posting updated successfully");
    },
    onError: (error: Error) => {
      toast.error(error.message || "Failed to update job posting");
    },
  });
}

export function useDeleteJob() {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: (id: string) => apiClient.jobs.delete(id),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["jobs"] });
      toast.success("Job posting deleted successfully");
    },
    onError: (error: Error) => {
      toast.error(error.message || "Failed to delete job posting");
    },
  });
}

export function usePublishJob() {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: (id: string) => apiClient.jobs.publish(id),
    onSuccess: (_, id) => {
      queryClient.invalidateQueries({ queryKey: ["jobs"] });
      queryClient.invalidateQueries({ queryKey: ["job", id] });
      toast.success("Job posting published");
    },
    onError: (error: Error) => {
      toast.error(error.message || "Failed to publish job posting");
    },
  });
}

export function useCloseJob() {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: (id: string) => apiClient.jobs.close(id),
    onSuccess: (_, id) => {
      queryClient.invalidateQueries({ queryKey: ["jobs"] });
      queryClient.invalidateQueries({ queryKey: ["job", id] });
      toast.success("Job posting closed");
    },
    onError: (error: Error) => {
      toast.error(error.message || "Failed to close job posting");
    },
  });
}

export function useJobRankings(
  jobId: string,
  params?: { page?: number; size?: number; min_score?: number }
) {
  return useQuery({
    queryKey: ["job-rankings", jobId, params],
    queryFn: () => apiClient.analytics.jobRankings(jobId, params),
    enabled: !!jobId,
  });
}

export function useJobStats(jobId: string) {
  return useQuery({
    queryKey: ["job-stats", jobId],
    queryFn: () => apiClient.analytics.jobStats(jobId),
    enabled: !!jobId,
  });
}

export function useRecomputeMatches() {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: (id: string) => apiClient.jobs.recomputeMatches(id),
    onSuccess: (_, id) => {
      queryClient.invalidateQueries({ queryKey: ["job-rankings", id] });
      queryClient.invalidateQueries({ queryKey: ["job-stats", id] });
      toast.success("Match scoring recomputation triggered successfully");
    },
    onError: (error: Error) => {
      toast.error(error.message || "Failed to recompute matches");
    },
  });
}
