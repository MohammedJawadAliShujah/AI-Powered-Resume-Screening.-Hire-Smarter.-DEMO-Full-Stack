"use client";

import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import { apiClient } from "@/lib/api-client";
import { toast } from "sonner";

export function useResumes() {
  return useQuery({
    queryKey: ["resumes"],
    queryFn: () => apiClient.resumes.list(),
  });
}

export function useResumeDetail(id: string) {
  return useQuery({
    queryKey: ["resume", id],
    queryFn: () => apiClient.resumes.get(id),
    enabled: !!id,
  });
}

export function useUploadResume() {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: ({ file, setPrimary }: { file: File; setPrimary?: boolean }) =>
      apiClient.resumes.upload(file, setPrimary),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["resumes"] });
      toast.success("Resume uploaded successfully! Processing started...");
    },
    onError: (error: Error) => {
      toast.error(error.message || "Failed to upload resume");
    },
  });
}

export function useDeleteResume() {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: (id: string) => apiClient.resumes.delete(id),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["resumes"] });
      toast.success("Resume deleted successfully");
    },
    onError: (error: Error) => {
      toast.error(error.message || "Failed to delete resume");
    },
  });
}

export function useSetPrimaryResume() {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: (id: string) => apiClient.resumes.setPrimary(id),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["resumes"] });
      toast.success("Primary resume updated");
    },
    onError: (error: Error) => {
      toast.error(error.message || "Failed to update primary resume");
    },
  });
}

export function useATSScore(id: string) {
  return useQuery({
    queryKey: ["resume-ats-score", id],
    queryFn: () => apiClient.resumes.getAtsScore(id),
    enabled: !!id,
    refetchInterval: (query) => {
      // Poll every 3 seconds if the score is not yet ready (or is pending)
      const data = query.state.data;
      if (!data) return 3000;
      return false; // Stop polling once we have the score data
    },
  });
}
