"use client";

import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import { apiClient } from "@/lib/api-client";
import { toast } from "sonner";
import type { ApplicationCreate } from "@/types";

export function useMyApplications(params?: {
  status?: string;
  page?: number;
  size?: number;
}) {
  return useQuery({
    queryKey: ["my-applications", params],
    queryFn: () => apiClient.applications.myApplications(params),
  });
}

export function useJobApplications(
  jobId: string,
  params?: { status?: string; page?: number; size?: number }
) {
  return useQuery({
    queryKey: ["job-applications", jobId, params],
    queryFn: () => apiClient.applications.getJobApplicants(jobId, params),
    enabled: !!jobId,
  });
}

export function useApplicationDetail(id: string) {
  return useQuery({
    queryKey: ["application", id],
    queryFn: () => apiClient.applications.get(id),
    enabled: !!id,
  });
}

export function useApply() {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: (data: ApplicationCreate) => apiClient.applications.apply(data),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["my-applications"] });
      toast.success("Application submitted successfully!");
    },
    onError: (error: Error) => {
      toast.error(error.message || "Failed to submit application");
    },
  });
}

export function useUpdateApplicationStatus() {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: ({ id, status }: { id: string; status: string }) =>
      apiClient.applications.updateStatus(id, status),
    onSuccess: (data) => {
      queryClient.invalidateQueries({ queryKey: ["job-applications", data.job_id] });
      queryClient.invalidateQueries({ queryKey: ["application", data.id] });
      queryClient.invalidateQueries({ queryKey: ["job-rankings", data.job_id] });
      toast.success("Application status updated successfully");
    },
    onError: (error: Error) => {
      toast.error(error.message || "Failed to update application status");
    },
  });
}

export function useWithdrawApplication() {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: (id: string) => apiClient.applications.withdraw(id),
    onSuccess: (data) => {
      queryClient.invalidateQueries({ queryKey: ["my-applications"] });
      queryClient.invalidateQueries({ queryKey: ["application", data.id] });
      toast.success("Application withdrawn successfully");
    },
    onError: (error: Error) => {
      toast.error(error.message || "Failed to withdraw application");
    },
  });
}

export function useAddRecruiterNote() {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: ({
      applicationId,
      content,
      isPrivate,
    }: {
      applicationId: string;
      content: string;
      isPrivate?: boolean;
    }) =>
      apiClient.applications.addNote(applicationId, {
        content,
        is_private: isPrivate,
      }),
    onSuccess: (_, variables) => {
      queryClient.invalidateQueries({
        queryKey: ["application-notes", variables.applicationId],
      });
      toast.success("Note added successfully");
    },
    onError: (error: Error) => {
      toast.error(error.message || "Failed to add recruiter note");
    },
  });
}

export function useApplicationNotes(applicationId: string) {
  return useQuery({
    queryKey: ["application-notes", applicationId],
    queryFn: () => apiClient.applications.getNotes(applicationId),
    enabled: !!applicationId,
  });
}

export function useComputeMatch() {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: (applicationId: string) =>
      apiClient.applications.computeMatch(applicationId),
    onSuccess: (data) => {
      queryClient.invalidateQueries({ queryKey: ["application", data.application_id] });
      queryClient.invalidateQueries({ queryKey: ["job-rankings"] });
      toast.success("AI Match score computed successfully!");
    },
    onError: (error: Error) => {
      toast.error(error.message || "Failed to compute match score");
    },
  });
}
