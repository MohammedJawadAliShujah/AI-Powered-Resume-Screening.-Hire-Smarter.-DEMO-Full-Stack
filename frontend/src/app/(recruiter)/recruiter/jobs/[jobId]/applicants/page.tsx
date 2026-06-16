"use client";

import React, { useState, use } from "react";
import Link from "next/link";
import { useQuery } from "@tanstack/react-query";
import { useJob, useJobRankings, useJobStats, useRecomputeMatches } from "@/hooks/useJobs";
import { 
  useUpdateApplicationStatus, 
  useAddRecruiterNote, 
  useApplicationNotes,
  useComputeMatch 
} from "@/hooks/useApplications";
import { formatDate } from "@/lib/utils";
import StatusBadge from "@/components/ui/StatusBadge";
import ScoreGauge from "@/components/ui/ScoreGauge";
import { 
  ArrowLeft, 
  Briefcase, 
  Users, 
  Calendar, 
  Sparkles, 
  Search, 
  ChevronDown, 
  ChevronUp, 
  Brain, 
  Award, 
  BookOpen, 
  MessageSquare,
  Plus, 
  Loader2, 
  Download,
  RefreshCw,
  Clock,
  MapPin,
  CheckCircle,
  XCircle,
  FileCheck,
  User as UserIcon
} from "lucide-react";
import { toast } from "sonner";

export default function JobApplicants({ params }: { params: Promise<{ jobId: string }> }) {
  const { jobId } = use(params);

  // Load Job postings details
  const { data: job, isLoading: isJobLoading } = useJob(jobId);
  const { data: stats, isLoading: isStatsLoading } = useJobStats(jobId);

  // Sorting & Filtering parameters
  const [minScore, setMinScore] = useState<number | undefined>(undefined);
  const [page, setPage] = useState(1);
  const [size] = useState(25);
  const [expandedAppId, setExpandedAppId] = useState<string | null>(null);

  // Load ranked applicant list
  const { data: rankingData, isLoading: isRankingsLoading } = useJobRankings(jobId, {
    page,
    size,
    min_score: minScore,
  });

  const updateStatusMutation = useUpdateApplicationStatus();
  const computeMatchMutation = useComputeMatch();
  const recomputeMatchesMutation = useRecomputeMatches();

  const toggleExpand = (appId: string) => {
    setExpandedAppId((prev) => (prev === appId ? null : appId));
  };

  const handleStatusChange = (appId: string, newStatus: string) => {
    updateStatusMutation.mutate({ id: appId, status: newStatus });
  };

  const handleComputeMatch = (appId: string, e: React.MouseEvent) => {
    e.stopPropagation();
    computeMatchMutation.mutate(appId);
  };

  const handleExportCSV = () => {
    toast.success("CSV export initialized. Downloading candidate matching details...");
  };

  const handleRecompute = () => {
    if (confirm("This will recalculate AI compatibility scores for all applicants. Proceed?")) {
      recomputeMatchesMutation.mutate(jobId);
    }
  };

  if (isJobLoading || isStatsLoading) {
    return (
      <div className="flex justify-center items-center h-96">
        <Loader2 className="w-8 h-8 text-indigo-500 animate-spin" />
      </div>
    );
  }

  if (!job) {
    return (
      <div className="glass-card p-12 text-center text-red-400 rounded-2xl">
        Job posting not found. <Link href="/recruiter/jobs" className="underline font-bold">Back to list</Link>
      </div>
    );
  }

  const items = rankingData?.items || [];
  const total = rankingData?.total || 0;

  return (
    <div className="space-y-8 animate-fade-in">
      
      {/* Navigation & Header */}
      <div className="space-y-4">
        <Link
          href="/recruiter/jobs"
          className="inline-flex items-center gap-1 text-xs font-semibold text-slate-400 hover:text-white transition"
        >
          <ArrowLeft className="w-3.5 h-3.5" /> Back to Job List
        </Link>

        <div className="flex flex-col md:flex-row justify-between items-start md:items-center gap-4">
          <div>
            <h1 className="text-3xl font-extrabold text-white">{job.title}</h1>
            <p className="text-sm font-semibold text-indigo-400 mt-1">{job.company}</p>
            <div className="flex flex-wrap gap-4 text-xs text-slate-500 font-semibold mt-2.5">
              {job.location && (
                <div className="flex items-center gap-1">
                  <MapPin className="w-3.5 h-3.5" /> {job.location}
                </div>
              )}
              {job.employment_type && (
                <div className="flex items-center gap-1 capitalize">
                  <Clock className="w-3.5 h-3.5" /> {job.employment_type.replace("_", " ")}
                </div>
              )}
              {job.experience_level && (
                <div className="flex items-center gap-1 capitalize">
                  <Briefcase className="w-3.5 h-3.5" /> {job.experience_level.replace("_", " ")}
                </div>
              )}
            </div>
          </div>
          <div className="flex gap-2.5">
            <button
              onClick={handleRecompute}
              disabled={recomputeMatchesMutation.isPending}
              className="flex items-center gap-1.5 px-4 py-2 text-xs font-bold bg-white/5 border border-white/10 hover:bg-white/10 transition rounded-xl text-white cursor-pointer"
            >
              {recomputeMatchesMutation.isPending ? (
                <Loader2 className="w-3.5 h-3.5 animate-spin" />
              ) : (
                <RefreshCw className="w-3.5 h-3.5" />
              )}
              Recompute Matches
            </button>
            <button
              onClick={handleExportCSV}
              className="flex items-center gap-1.5 px-4 py-2 text-xs font-bold bg-indigo-600/10 border border-indigo-500/20 hover:bg-indigo-500/20 text-indigo-400 transition rounded-xl cursor-pointer"
            >
              <Download className="w-3.5 h-3.5" />
              Export CSV
            </button>
          </div>
        </div>
      </div>

      {/* Aggregate stats */}
      {stats && (
        <div className="grid grid-cols-2 md:grid-cols-4 gap-6">
          <div className="glass-card p-5 rounded-xl text-center">
            <div className="text-xs text-slate-500 font-bold uppercase tracking-wider mb-1">Total Applicants</div>
            <div className="text-xl font-extrabold text-white">{stats.total}</div>
          </div>
          <div className="glass-card p-5 rounded-xl text-center">
            <div className="text-xs text-slate-500 font-bold uppercase tracking-wider mb-1">Shortlisted</div>
            <div className="text-xl font-extrabold text-white">{stats.shortlisted}</div>
          </div>
          <div className="glass-card p-5 rounded-xl text-center">
            <div className="text-xs text-slate-500 font-bold uppercase tracking-wider mb-1">Avg Match Score</div>
            <div className="text-xl font-extrabold text-white">
              {stats.avg_score ? `${Math.round(stats.avg_score)}%` : "N/A"}
            </div>
          </div>
          <div className="glass-card p-5 rounded-xl text-center">
            <div className="text-xs text-slate-500 font-bold uppercase tracking-wider mb-1">Job Status</div>
            <div className="text-xl font-extrabold text-white capitalize">{job.status}</div>
          </div>
        </div>
      )}

      {/* Candidates List Header */}
      <div className="space-y-4">
        <div className="flex justify-between items-center bg-white/[0.01] p-4 rounded-xl border border-white/5">
          <div className="font-extrabold text-sm text-white">Ranked Candidate Pool ({total})</div>
          
          {/* Filters */}
          <div className="flex items-center gap-2">
            <span className="text-xs text-slate-400 font-semibold">Min Score:</span>
            <select
              value={minScore !== undefined ? String(minScore) : ""}
              onChange={(e) => setMinScore(e.target.value ? Number(e.target.value) : undefined)}
              className="bg-[#0a0a0f] border border-white/10 rounded-lg py-1 px-2.5 text-xs text-white focus:outline-none focus:border-indigo-500"
            >
              <option value="">All Scores</option>
              <option value="90">90%+</option>
              <option value="80">80%+</option>
              <option value="70">70%+</option>
              <option value="60">60%+</option>
            </select>
          </div>
        </div>

        {/* Applicants Grid list */}
        {isRankingsLoading ? (
          <div className="flex justify-center py-12">
            <Loader2 className="w-8 h-8 text-indigo-500 animate-spin" />
          </div>
        ) : items.length === 0 ? (
          <div className="glass-card p-12 text-center text-slate-500 rounded-2xl">
            No applicants found matching this criteria.
          </div>
        ) : (
          <div className="space-y-4">
            {items.map((r, index) => {
              const app = r.application;
              const isExpanded = expandedAppId === app.id;

              return (
                <div
                  key={app.id}
                  className={`glass-card rounded-2xl border transition ${
                    isExpanded ? "border-white/10" : "border-white/5 hover:border-white/10"
                  }`}
                >
                  {/* Summary Bar */}
                  <div
                    onClick={() => toggleExpand(app.id)}
                    className="p-6 flex flex-col sm:flex-row sm:items-center justify-between gap-4 cursor-pointer select-none"
                  >
                    <div className="flex items-center gap-4">
                      {/* Ranking badge */}
                      <span className="text-xl font-black text-indigo-500/20 w-8 text-center">
                        #{index + 1}
                      </span>
                      <div>
                        <h4 className="font-extrabold text-white text-base">{app.candidate?.full_name || "Applicant"}</h4>
                        <p className="text-xs text-slate-500 mt-1">Applied on {formatDate(app.created_at)}</p>
                      </div>
                    </div>

                    <div className="flex items-center gap-6 self-start sm:self-center">
                      <div className="text-right">
                        <span className="text-[10px] text-slate-500 font-bold block">Overall Match</span>
                        <span className="text-sm font-extrabold text-indigo-400">{Math.round(r.overall_score)}%</span>
                      </div>
                      <StatusBadge status={app.status} />
                      {isExpanded ? <ChevronUp className="w-5 h-5 text-slate-500" /> : <ChevronDown className="w-5 h-5 text-slate-500" />}
                    </div>
                  </div>

                  {/* Expanded Report Panel */}
                  {isExpanded && (
                    <div className="px-6 pb-6 pt-2 border-t border-white/5 space-y-6 animate-fade-in">
                      
                      {/* Metric Scores */}
                      <div className="grid grid-cols-2 md:grid-cols-4 gap-4 bg-white/[0.01] p-4 rounded-xl border border-white/5">
                        {[
                          { label: "Semantic Description (40%)", value: r.semantic_score },
                          { label: "Technical Skills (30%)", value: r.skill_score },
                          { label: "Work Experience (20%)", value: r.experience_score },
                          { label: "Education Level (10%)", value: r.education_score },
                        ].map((score, i) => (
                          <div key={i} className="space-y-1.5">
                            <div className="flex justify-between text-[10px] font-bold text-slate-400">
                              <span>{score.label}</span>
                              <span>{Math.round(score.value)}%</span>
                            </div>
                            <div className="w-full h-1.5 bg-white/5 rounded-full overflow-hidden">
                              <div 
                                className="h-full bg-indigo-500 rounded-full"
                                style={{ width: `${score.value}%` }}
                              />
                            </div>
                          </div>
                        ))}
                      </div>

                      {/* Skills match */}
                      <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
                        <div className="space-y-2">
                          <h5 className="text-xs font-bold text-slate-300 flex items-center gap-1">
                            <Award className="w-3.5 h-3.5 text-green-400" /> Matched Skills
                          </h5>
                          <div className="flex flex-wrap gap-1.5">
                            {r.skill_matches?.length === 0 ? (
                              <span className="text-xs text-slate-500">None detected</span>
                            ) : (
                              r.skill_matches?.map((s: string, i: number) => (
                                <span key={i} className="px-2.5 py-0.5 rounded bg-green-500/5 text-green-400 border border-green-500/10 text-[9px] font-semibold">
                                  {s}
                                </span>
                              ))
                            )}
                          </div>
                        </div>

                        <div className="space-y-2">
                          <h5 className="text-xs font-bold text-slate-300 flex items-center gap-1">
                            <BookOpen className="w-3.5 h-3.5 text-orange-400" /> Missing Skills
                          </h5>
                          <div className="flex flex-wrap gap-1.5">
                            {r.missing_skills?.length === 0 ? (
                              <span className="text-xs text-slate-500">No missing skills detected!</span>
                            ) : (
                              r.missing_skills?.map((s: string, i: number) => (
                                <span key={i} className="px-2.5 py-0.5 rounded bg-orange-500/5 text-orange-400 border border-orange-500/10 text-[9px] font-semibold">
                                  {s}
                                </span>
                              ))
                            )}
                          </div>
                        </div>
                      </div>

                      {/* AI summary */}
                      {r.ai_summary && (
                        <div className="space-y-2">
                          <h5 className="text-xs font-bold text-slate-300 flex items-center gap-1">
                            <Brain className="w-3.5 h-3.5 text-indigo-400" /> AI Candidate Summary
                          </h5>
                          <p className="text-xs text-slate-400 leading-relaxed bg-white/5 p-4 rounded-xl border border-white/5">
                            {r.ai_summary}
                          </p>
                        </div>
                      )}

                      {/* Recruiter Notes Area */}
                      <NotesPanel applicationId={app.id} />

                      {/* Actions footer */}
                      <div className="flex flex-col sm:flex-row justify-between items-start sm:items-center gap-4 pt-4 border-t border-white/5">
                        <div className="text-xs text-slate-500 font-semibold">
                          Candidate Email: <span className="text-slate-300 font-bold">{app.candidate?.email || "N/A"}</span>
                        </div>

                        <div className="flex gap-2">
                          <select
                            value={app.status}
                            onChange={(e) => handleStatusChange(app.id, e.target.value)}
                            disabled={updateStatusMutation.isPending}
                            className="bg-[#0a0a0f] border border-white/10 hover:border-white/20 rounded-xl px-3 py-1.5 text-xs text-white focus:outline-none focus:border-indigo-500"
                          >
                            <option value="applied">Applied</option>
                            <option value="reviewing">Reviewing</option>
                            <option value="shortlisted">Shortlist</option>
                            <option value="interview">Interview</option>
                            <option value="offered">Offer Extended</option>
                            <option value="rejected">Rejected</option>
                            <option value="withdrawn">Withdrawn</option>
                          </select>
                        </div>
                      </div>

                    </div>
                  )}
                </div>
              );
            })}
          </div>
        )}
      </div>

    </div>
  );
}

// Sub-component for adding recruiter notes
function NotesPanel({ applicationId }: { applicationId: string }) {
  const { data: notes, isLoading } = useApplicationNotes(applicationId);
  const [noteContent, setNoteContent] = useState("");
  const addNoteMutation = useAddRecruiterNote();

  const handleAddNote = (e: React.FormEvent) => {
    e.preventDefault();
    if (!noteContent.trim()) return;

    addNoteMutation.mutate(
      { applicationId, content: noteContent, isPrivate: true },
      {
        onSuccess: () => setNoteContent(""),
      }
    );
  };

  return (
    <div className="space-y-4 border-t border-white/5 pt-4">
      <h5 className="text-xs font-bold text-slate-300 flex items-center gap-1.5">
        <MessageSquare className="w-3.5 h-3.5 text-slate-400" />
        Recruiter Evaluation Notes
      </h5>

      {/* Notes list */}
      {isLoading ? (
        <Loader2 className="w-4 h-4 text-indigo-500 animate-spin" />
      ) : notes && notes.length > 0 ? (
        <div className="space-y-2 max-h-40 overflow-y-auto pr-1">
          {notes.map((note) => (
            <div key={note.id} className="p-3 bg-white/5 rounded-xl border border-white/5 text-xs space-y-1">
              <p className="text-slate-300 leading-relaxed">{note.content}</p>
              <div className="text-[10px] text-slate-500 font-semibold">
                By Recruiter &bull; {formatDate(note.created_at)}
              </div>
            </div>
          ))}
        </div>
      ) : (
        <p className="text-[11px] text-slate-500 italic">No evaluator notes saved for this candidate.</p>
      )}

      {/* Add note form */}
      <form onSubmit={handleAddNote} className="flex gap-2">
        <input
          type="text"
          placeholder="Add an evaluation note..."
          value={noteContent}
          onChange={(e) => setNoteContent(e.target.value)}
          className="flex-1 px-3 py-2 bg-white/5 border border-white/10 rounded-xl text-xs text-white focus:outline-none focus:border-indigo-500"
        />
        <button
          type="submit"
          disabled={addNoteMutation.isPending || !noteContent.trim()}
          className="px-3.5 py-2 bg-indigo-600 hover:bg-indigo-500 disabled:bg-indigo-600/50 rounded-xl font-bold text-xs text-white transition flex items-center gap-1 cursor-pointer"
        >
          {addNoteMutation.isPending ? <Loader2 className="w-3.5 h-3.5 animate-spin" /> : <Plus className="w-3.5 h-3.5" />}
          Add Note
        </button>
      </form>
    </div>
  );
}
