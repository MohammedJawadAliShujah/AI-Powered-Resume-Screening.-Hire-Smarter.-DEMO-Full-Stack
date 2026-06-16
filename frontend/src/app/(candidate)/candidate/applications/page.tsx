"use client";

import React, { useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { useMyApplications, useWithdrawApplication } from "@/hooks/useApplications";
import { formatDate } from "@/lib/utils";
import StatusBadge from "@/components/ui/StatusBadge";
import { 
  Loader2, 
  ChevronDown, 
  ChevronUp, 
  Brain, 
  Search, 
  MapPin, 
  Sparkles,
  Award,
  BookOpen,
  FileText,
  XCircle,
  HelpCircle
} from "lucide-react";

export default function CandidateApplications() {
  const [statusFilter, setStatusFilter] = useState("all");
  const [page, setPage] = useState(1);
  const [expandedId, setExpandedId] = useState<string | null>(null);

  const { data: appData, isLoading } = useMyApplications({
    status: statusFilter === "all" ? undefined : statusFilter,
    page,
    size: 20,
  });

  const withdrawMutation = useWithdrawApplication();

  const toggleExpand = (id: string) => {
    setExpandedId((prev) => (prev === id ? null : id));
  };

  if (isLoading) {
    return (
      <div className="flex justify-center items-center h-96">
        <Loader2 className="w-8 h-8 text-indigo-500 animate-spin" />
      </div>
    );
  }

  const items = appData?.items || [];
  
  const statusTabs = [
    { key: "all", label: "All" },
    { key: "applied", label: "Applied" },
    { key: "reviewing", label: "Reviewing" },
    { key: "shortlisted", label: "Shortlisted" },
    { key: "interview", label: "Interview" },
    { key: "offered", label: "Offered" },
    { key: "rejected", label: "Rejected" },
  ];

  return (
    <div className="space-y-8 animate-fade-in">
      <div>
        <h1 className="text-3xl font-extrabold text-white">My Applications</h1>
        <p className="text-slate-400 text-sm mt-1">
          Track the status of your applications and view AI matching compatibility reports.
        </p>
      </div>

      {/* Tabs */}
      <div className="flex flex-wrap gap-2 border-b border-white/5 pb-1 select-none">
        {statusTabs.map((tab) => (
          <button
            key={tab.key}
            onClick={() => {
              setStatusFilter(tab.key);
              setPage(1);
            }}
            className={`px-4 py-2 text-xs font-bold border-b-2 -mb-[2px] transition ${
              statusFilter === tab.key
                ? "border-indigo-500 text-indigo-400"
                : "border-transparent text-slate-400 hover:text-white"
            }`}
          >
            {tab.label}
          </button>
        ))}
      </div>

      {/* Applications list */}
      <div className="space-y-4">
        {items.length === 0 ? (
          <div className="glass-card p-12 text-center text-slate-500 rounded-2xl">
            You don&apos;t have any applications under this status.
          </div>
        ) : (
          items.map((app) => {
            const isExpanded = expandedId === app.id;
            const r = app.ranking;

            return (
              <div 
                key={app.id} 
                className={`glass-card rounded-2xl border transition ${
                  isExpanded ? "border-white/10" : "border-white/5 hover:border-white/10"
                }`}
              >
                {/* Main Row */}
                <div 
                  onClick={() => toggleExpand(app.id)}
                  className="p-6 flex flex-col sm:flex-row sm:items-center justify-between gap-4 cursor-pointer select-none"
                >
                  <div className="flex-1">
                    <h3 className="font-extrabold text-white text-base">{app.job?.title || "Job Posting"}</h3>
                    <div className="text-sm font-semibold text-slate-400 mt-1">{app.job?.company} &bull; {app.job?.location}</div>
                    <div className="text-[10px] text-slate-500 mt-2">Applied {formatDate(app.created_at)}</div>
                  </div>

                  <div className="flex items-center gap-4 self-start sm:self-center">
                    {r && (
                      <div className="text-right">
                        <span className="text-[10px] text-slate-500 font-bold block">Match Score</span>
                        <span className="text-sm font-extrabold text-indigo-400">{Math.round(r.overall_score)}%</span>
                      </div>
                    )}
                    <StatusBadge status={app.status} />
                    {isExpanded ? <ChevronUp className="w-5 h-5 text-slate-500" /> : <ChevronDown className="w-5 h-5 text-slate-500" />}
                  </div>
                </div>

                {/* Expanded Details */}
                {isExpanded && (
                  <div className="px-6 pb-6 pt-2 border-t border-white/5 space-y-6 animate-fade-in">
                    
                    {/* Score details */}
                    {r ? (
                      <div className="space-y-6">
                        
                        {/* Progress bars */}
                        <div className="grid grid-cols-1 md:grid-cols-4 gap-4 bg-white/[0.01] p-4 rounded-xl border border-white/5">
                          {[
                            { label: "Semantic Score (40%)", value: r.semantic_score },
                            { label: "Skills Overlap (30%)", value: r.skill_score },
                            { label: "Experience Match (20%)", value: r.experience_score },
                            { label: "Education Level (10%)", value: r.education_score },
                          ].map((score, i) => (
                            <div key={i} className="space-y-1.5">
                              <div className="flex justify-between text-[10px] font-bold text-slate-400">
                                <span>{score.label}</span>
                                <span>{Math.round(score.value)}%</span>
                              </div>
                              <div className="w-full h-1.5 bg-white/5 rounded-full overflow-hidden">
                                <div 
                                  className="h-full bg-indigo-500 rounded-full transition-all duration-1000"
                                  style={{ width: `${score.value}%` }}
                                />
                              </div>
                            </div>
                          ))}
                        </div>

                        {/* Matched / Missing skills */}
                        <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
                          <div className="space-y-2">
                            <h4 className="text-xs font-bold text-slate-300 flex items-center gap-1">
                              <Award className="w-3.5 h-3.5 text-green-400" /> Key Skill Matches
                            </h4>
                            <div className="flex flex-wrap gap-1.5">
                              {r.skill_matches?.length === 0 ? (
                                <span className="text-xs text-slate-500">No matching skills detected</span>
                              ) : (
                                r.skill_matches?.map((skill: string, i: number) => (
                                  <span key={i} className="px-2 py-0.5 rounded bg-green-500/5 text-green-400 border border-green-500/10 text-[9px] font-semibold">
                                    {skill}
                                  </span>
                                ))
                              )}
                            </div>
                          </div>

                          <div className="space-y-2">
                            <h4 className="text-xs font-bold text-slate-300 flex items-center gap-1">
                              <BookOpen className="w-3.5 h-3.5 text-orange-400" /> Missing Required Skills
                            </h4>
                            <div className="flex flex-wrap gap-1.5">
                              {r.missing_skills?.length === 0 ? (
                                <span className="text-xs text-slate-500">None! You match all requirements.</span>
                              ) : (
                                r.missing_skills?.map((skill: string, i: number) => (
                                  <span key={i} className="px-2 py-0.5 rounded bg-orange-500/5 text-orange-400 border border-orange-500/10 text-[9px] font-semibold">
                                    {skill}
                                  </span>
                                ))
                              )}
                            </div>
                          </div>
                        </div>

                        {/* AI Summary */}
                        {r.ai_summary && (
                          <div className="space-y-2">
                            <h4 className="text-xs font-bold text-slate-300 flex items-center gap-1">
                              <Brain className="w-3.5 h-3.5 text-indigo-400" /> AI Application Summary
                            </h4>
                            <p className="text-xs text-slate-400 leading-relaxed bg-white/5 p-4 rounded-xl border border-white/5">
                              {r.ai_summary}
                            </p>
                          </div>
                        )}

                      </div>
                    ) : (
                      <div className="text-xs text-slate-500 flex items-center gap-1">
                        <HelpCircle className="w-4 h-4 text-slate-600" /> Matching score report is being computed. Check back soon.
                      </div>
                    )}

                    {/* Cover Letter */}
                    {app.cover_letter && (
                      <div className="space-y-2">
                        <h4 className="text-xs font-bold text-slate-300 flex items-center gap-1">
                          <FileText className="w-3.5 h-3.5 text-slate-400" /> Cover Letter Submitted
                        </h4>
                        <p className="text-xs text-slate-400 leading-relaxed bg-white/5 p-4 rounded-xl border border-white/5">
                          {app.cover_letter}
                        </p>
                      </div>
                    )}

                    {/* Actions */}
                    {app.status !== "withdrawn" && app.status !== "rejected" && (
                      <div className="flex justify-end pt-2">
                        <button
                          onClick={(e) => {
                            e.stopPropagation();
                            if (confirm("Are you sure you want to withdraw this application?")) {
                              withdrawMutation.mutate(app.id);
                            }
                          }}
                          disabled={withdrawMutation.isPending}
                          className="px-4 py-2 border border-red-500/20 hover:bg-red-500/5 transition rounded-xl text-red-400 font-bold text-xs flex items-center gap-1.5 cursor-pointer"
                        >
                          <XCircle className="w-4 h-4" />
                          Withdraw Application
                        </button>
                      </div>
                    )}

                  </div>
                )}
              </div>
            );
          })
        )}
      </div>
    </div>
  );
}
