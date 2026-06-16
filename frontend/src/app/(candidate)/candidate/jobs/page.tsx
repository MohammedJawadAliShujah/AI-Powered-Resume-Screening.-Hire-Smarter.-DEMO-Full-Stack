"use client";

import React, { useState, useEffect } from "react";
import { useQuery } from "@tanstack/react-query";
import { useJobs } from "@/hooks/useJobs";
import { useResumes } from "@/hooks/useResumes";
import { useApply } from "@/hooks/useApplications";
import { formatSalary } from "@/lib/utils";
import { 
  Search, 
  MapPin, 
  Clock, 
  DollarSign, 
  Briefcase, 
  SlidersHorizontal,
  X,
  Loader2,
  FileCheck,
  ChevronLeft,
  ChevronRight,
  Sparkles
} from "lucide-react";
import { toast } from "sonner";

export default function CandidateJobs() {
  // Query state
  const [search, setSearch] = useState("");
  const [debouncedSearch, setDebouncedSearch] = useState("");
  const [statusFilter, setStatusFilter] = useState("active");
  const [page, setPage] = useState(1);
  const [size] = useState(10);

  // Apply Modal state
  const [applyModalOpen, setApplyModalOpen] = useState(false);
  const [selectedJobId, setSelectedJobId] = useState<string | null>(null);
  const [selectedResumeId, setSelectedResumeId] = useState<string>("");
  const [coverLetter, setCoverLetter] = useState("");

  // Debounce search input
  useEffect(() => {
    const handler = setTimeout(() => {
      setDebouncedSearch(search);
      setPage(1); // Reset page to 1 on search
    }, 400);

    return () => clearTimeout(handler);
  }, [search]);

  // Load jobs
  const { data: jobList, isLoading } = useJobs({
    status: statusFilter,
    search: debouncedSearch || undefined,
    page,
    size,
  });

  // Load candidate resumes
  const { data: resumes } = useResumes();
  const applyMutation = useApply();

  useEffect(() => {
    if (resumes) {
      const primary = resumes.find((r) => r.is_primary);
      Promise.resolve().then(() => {
        if (primary) setSelectedResumeId(primary.id);
        else if (resumes.length > 0) setSelectedResumeId(resumes[0].id);
      });
    }
  }, [resumes, applyModalOpen]);

  const handleOpenApplyModal = (jobId: string) => {
    if (!resumes || resumes.length === 0) {
      toast.error("You must upload a resume before applying. Go to 'My Resumes'.");
      return;
    }
    setSelectedJobId(jobId);
    setApplyModalOpen(true);
  };

  const handleCloseApplyModal = () => {
    setApplyModalOpen(false);
    setSelectedJobId(null);
    setCoverLetter("");
  };

  const handleApplySubmit = (e: React.FormEvent) => {
    e.preventDefault();
    if (!selectedJobId || !selectedResumeId) return;

    applyMutation.mutate(
      {
        job_id: selectedJobId,
        resume_id: selectedResumeId,
        cover_letter: coverLetter || undefined,
      },
      {
        onSuccess: () => {
          handleCloseApplyModal();
        },
      }
    );
  };

  if (isLoading) {
    return (
      <div className="flex justify-center items-center h-96">
        <Loader2 className="w-8 h-8 text-indigo-500 animate-spin" />
      </div>
    );
  }

  const items = jobList?.items || [];
  const total = jobList?.total || 0;
  const totalPages = jobList?.pages || 0;

  return (
    <div className="space-y-8 animate-fade-in">
      <div>
        <h1 className="text-3xl font-extrabold text-white">Browse Jobs</h1>
        <p className="text-slate-400 text-sm mt-1">
          Explore job opportunities and apply using your uploaded CVs.
        </p>
      </div>

      {/* Search & Filters Row */}
      <div className="flex flex-col sm:flex-row gap-4">
        <div className="relative flex-1">
          <Search className="absolute left-3 top-1/2 -translate-y-1/2 w-5 h-5 text-slate-500" />
          <input
            type="text"
            placeholder="Search jobs by title, company, or keywords..."
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            className="w-full pl-10 pr-4 py-3 bg-white/5 border border-white/10 rounded-xl text-white placeholder-slate-500 focus:outline-none focus:border-indigo-500 focus:ring-1 focus:ring-indigo-500/30 transition text-sm"
          />
        </div>
      </div>

      {/* Job list */}
      <div className="space-y-4">
        {items.length === 0 ? (
          <div className="glass-card p-12 text-center text-slate-500 rounded-2xl">
            No active jobs match your search queries.
          </div>
        ) : (
          items.map((job) => (
            <div key={job.id} className="glass-card p-6 rounded-2xl border border-white/5 flex flex-col md:flex-row justify-between gap-6">
              
              {/* Job Info */}
              <div className="space-y-4 flex-1">
                <div>
                  <h3 className="font-extrabold text-white text-lg">{job.title}</h3>
                  <div className="text-sm font-semibold text-indigo-400 mt-1">{job.company}</div>
                </div>

                <div className="flex flex-wrap gap-4 text-xs text-slate-400 font-semibold">
                  {job.location && (
                    <div className="flex items-center gap-1">
                      <MapPin className="w-3.5 h-3.5 text-slate-500" />
                      {job.location} {job.is_remote && "(Remote)"}
                    </div>
                  )}
                  {job.employment_type && (
                    <div className="flex items-center gap-1 capitalize">
                      <Clock className="w-3.5 h-3.5 text-slate-500" />
                      {job.employment_type.replace("_", " ")}
                    </div>
                  )}
                  {(job.salary_min !== undefined || job.salary_max !== undefined) && (
                    <div className="flex items-center gap-1">
                      <DollarSign className="w-3.5 h-3.5 text-slate-500" />
                      {formatSalary(job.salary_min, job.salary_max, job.salary_currency)}
                    </div>
                  )}
                  {job.experience_level && (
                    <div className="flex items-center gap-1 capitalize">
                      <Briefcase className="w-3.5 h-3.5 text-slate-500" />
                      {job.experience_level.replace("_", " ")}
                    </div>
                  )}
                </div>

                {/* Skills tags */}
                {job.required_skills && job.required_skills.length > 0 && (
                  <div className="flex flex-wrap gap-1.5 pt-1">
                    {job.required_skills.map((skill, i) => (
                      <span key={i} className="px-2 py-0.5 rounded-md bg-white/5 text-slate-300 text-[10px] font-semibold border border-white/5">
                        {skill}
                      </span>
                    ))}
                  </div>
                )}
              </div>

              {/* Action */}
              <div className="flex flex-col justify-between items-end gap-4 shrink-0">
                <button
                  onClick={() => handleOpenApplyModal(job.id)}
                  className="px-6 py-2.5 bg-indigo-600 hover:bg-indigo-500 transition font-bold text-sm text-white rounded-xl shadow-[0_0_15px_rgba(99,102,241,0.3)] cursor-pointer w-full md:w-auto text-center"
                >
                  Apply Now
                </button>
              </div>

            </div>
          ))
        )}
      </div>

      {/* Pagination Controls */}
      {totalPages > 1 && (
        <div className="flex justify-center items-center gap-4 pt-4 select-none">
          <button
            onClick={() => setPage((p) => Math.max(1, p - 1))}
            disabled={page === 1}
            className="p-2 rounded-lg bg-white/5 hover:bg-white/10 disabled:opacity-50 disabled:hover:bg-white/5 transition text-white border border-white/5 cursor-pointer"
          >
            <ChevronLeft className="w-5 h-5" />
          </button>
          <span className="text-sm font-semibold text-slate-400">
            Page {page} of {totalPages}
          </span>
          <button
            onClick={() => setPage((p) => Math.min(totalPages, p + 1))}
            disabled={page === totalPages}
            className="p-2 rounded-lg bg-white/5 hover:bg-white/10 disabled:opacity-50 disabled:hover:bg-white/5 transition text-white border border-white/5 cursor-pointer"
          >
            <ChevronRight className="w-5 h-5" />
          </button>
        </div>
      )}

      {/* Apply Modal */}
      {applyModalOpen && selectedJobId && (
        <div className="fixed inset-0 z-50 bg-[#0a0a0f]/80 backdrop-blur-sm flex items-center justify-center p-4">
          <div className="w-full max-w-lg bg-[#0d0d14] border border-white/10 rounded-2xl shadow-2xl flex flex-col p-6 overflow-hidden animate-slide-up">
            
            {/* Header */}
            <div className="flex justify-between items-center mb-6 border-b border-white/5 pb-4">
              <div className="flex items-center gap-2">
                <Sparkles className="w-5 h-5 text-indigo-400" />
                <h2 className="font-extrabold text-lg text-white">Apply to Position</h2>
              </div>
              <button
                onClick={handleCloseApplyModal}
                className="p-1 rounded-lg bg-white/5 hover:bg-white/10 transition text-slate-400 hover:text-white cursor-pointer"
              >
                <X className="w-5 h-5" />
              </button>
            </div>

            <form onSubmit={handleApplySubmit} className="space-y-6">
              
              {/* Select Resume */}
              <div>
                <label className="block text-sm font-semibold text-slate-300 mb-2">
                  Select Resume
                </label>
                <select
                  value={selectedResumeId}
                  onChange={(e) => setSelectedResumeId(e.target.value)}
                  className="w-full px-4 py-3 bg-white/5 border border-white/10 rounded-xl text-white focus:outline-none focus:border-indigo-500 transition text-sm"
                  required
                >
                  {resumes?.map((r) => (
                    <option key={r.id} value={r.id} className="bg-[#0d0d14]">
                      {r.file_name} {r.is_primary ? "(Primary)" : ""}
                    </option>
                  ))}
                </select>
              </div>

              {/* Cover Letter */}
              <div>
                <label className="block text-sm font-semibold text-slate-300 mb-2">
                  Cover Letter (Optional)
                </label>
                <textarea
                  placeholder="Introduce yourself and explain why you're a great fit for this job..."
                  value={coverLetter}
                  onChange={(e) => setCoverLetter(e.target.value)}
                  className="w-full px-4 py-3 bg-white/5 border border-white/10 rounded-xl text-white placeholder-slate-500 focus:outline-none focus:border-indigo-500 focus:ring-1 focus:ring-indigo-500/30 transition text-sm min-h-[150px]"
                />
              </div>

              <div className="flex justify-end gap-3 pt-2">
                <button
                  type="button"
                  onClick={handleCloseApplyModal}
                  className="px-5 py-2.5 bg-white/5 hover:bg-white/10 border border-white/10 rounded-xl font-bold text-sm text-white transition cursor-pointer"
                >
                  Cancel
                </button>
                <button
                  type="submit"
                  disabled={applyMutation.isPending}
                  className="px-5 py-2.5 bg-indigo-600 hover:bg-indigo-500 disabled:bg-indigo-600/50 rounded-xl font-bold text-sm text-white transition flex items-center gap-2 cursor-pointer shadow-[0_0_15px_rgba(99,102,241,0.2)]"
                >
                  {applyMutation.isPending ? (
                    <>
                      <Loader2 className="w-4 h-4 animate-spin" />
                      Submitting...
                    </>
                  ) : (
                    "Submit Application"
                  )}
                </button>
              </div>

            </form>
          </div>
        </div>
      )}
    </div>
  );
}
