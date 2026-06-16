"use client";

import React from "react";
import Link from "next/link";
import { useQuery } from "@tanstack/react-query";
import { apiClient } from "@/lib/api-client";
import StatusBadge from "@/components/ui/StatusBadge";
import { formatDate } from "@/lib/utils";
import { 
  Briefcase, 
  Users, 
  CheckCircle2, 
  Sparkles, 
  Plus, 
  ArrowUpRight, 
  Loader2, 
  BarChart3, 
  FileText 
} from "lucide-react";
import { 
  ResponsiveContainer, 
  BarChart, 
  Bar, 
  XAxis, 
  YAxis, 
  CartesianGrid, 
  Tooltip, 
  Legend, 
  Cell, 
  PieChart, 
  Pie 
} from "recharts";

export default function RecruiterDashboard() {
  const { data: stats, isLoading } = useQuery({
    queryKey: ["recruiter-dashboard"],
    queryFn: () => apiClient.analytics.recruiterDashboard(),
  });

  if (isLoading) {
    return (
      <div className="flex justify-center items-center h-96">
        <Loader2 className="w-8 h-8 text-indigo-500 animate-spin" />
      </div>
    );
  }

  // Fallback defaults
  const dashboard = stats || {
    total_jobs: 0,
    total_applications: 0,
    shortlisted_count: 0,
    avg_score: 0,
    applications_by_status: {},
    applications_by_job: [],
    recent_applications: [],
    score_distribution: [],
    hiring_funnel: {},
  };

  // Funnel chart formatting
  const funnelData = Object.entries(dashboard.hiring_funnel).map(([stage, count]) => ({
    name: stage.replace("_", " ").toUpperCase(),
    value: Number(count),
  }));

  // Jobs chart formatting
  const jobsChartData = (dashboard.applications_by_job as Array<{ title: string; count: number }>).map((item) => ({
    name: item.title.length > 15 ? `${item.title.slice(0, 15)}...` : item.title,
    count: item.count,
  }));

  const COLORS = ["#6366f1", "#a855f7", "#ec4899", "#22c55e", "#f59e0b", "#3b82f6"];

  return (
    <div className="space-y-8 animate-fade-in">
      {/* Welcome Header */}
      <div className="flex flex-col md:flex-row justify-between items-start md:items-center gap-4">
        <div>
          <h1 className="text-3xl font-extrabold text-white">Recruiter Dashboard</h1>
          <p className="text-slate-400 text-sm mt-1">
            Analyze recruiting stats, manage active job openings, and review matched applicant lists.
          </p>
        </div>
        <Link
          href="/recruiter/jobs"
          className="flex items-center gap-2 px-4 py-2.5 text-sm font-semibold bg-indigo-600 hover:bg-indigo-500 transition rounded-xl text-white shadow-[0_0_15px_rgba(99,102,241,0.3)]"
        >
          <Plus className="w-4 h-4" />
          Create New Job
        </Link>
      </div>

      {/* Stats Cards */}
      <div className="grid grid-cols-1 md:grid-cols-4 gap-6">
        <div className="glass-card p-6 rounded-2xl flex items-center gap-4">
          <div className="w-12 h-12 rounded-xl bg-indigo-500/10 flex items-center justify-center border border-indigo-500/20">
            <Briefcase className="w-6 h-6 text-indigo-400" />
          </div>
          <div>
            <div className="text-2xl font-extrabold text-white">{dashboard.total_jobs}</div>
            <div className="text-xs text-slate-400 font-semibold uppercase tracking-wider mt-0.5">
              Active Jobs
            </div>
          </div>
        </div>

        <div className="glass-card p-6 rounded-2xl flex items-center gap-4">
          <div className="w-12 h-12 rounded-xl bg-purple-500/10 flex items-center justify-center border border-purple-500/20">
            <Users className="w-6 h-6 text-purple-400" />
          </div>
          <div>
            <div className="text-2xl font-extrabold text-white">{dashboard.total_applications}</div>
            <div className="text-xs text-slate-400 font-semibold uppercase tracking-wider mt-0.5">
              Total Applicants
            </div>
          </div>
        </div>

        <div className="glass-card p-6 rounded-2xl flex items-center gap-4">
          <div className="w-12 h-12 rounded-xl bg-green-500/10 flex items-center justify-center border border-green-500/20">
            <CheckCircle2 className="w-6 h-6 text-green-400" />
          </div>
          <div>
            <div className="text-2xl font-extrabold text-white">{dashboard.shortlisted_count}</div>
            <div className="text-xs text-slate-400 font-semibold uppercase tracking-wider mt-0.5">
              Shortlisted Candidates
            </div>
          </div>
        </div>

        <div className="glass-card p-6 rounded-2xl flex items-center gap-4">
          <div className="w-12 h-12 rounded-xl bg-yellow-500/10 flex items-center justify-center border border-yellow-500/20">
            <Sparkles className="w-6 h-6 text-yellow-400" />
          </div>
          <div>
            <div className="text-2xl font-extrabold text-white">
              {dashboard.avg_score ? `${Math.round(dashboard.avg_score)}%` : "N/A"}
            </div>
            <div className="text-xs text-slate-400 font-semibold uppercase tracking-wider mt-0.5">
              Average Match Score
            </div>
          </div>
        </div>
      </div>

      {/* Charts Row */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-8">
        
        {/* Funnel chart */}
        <div className="glass-card p-6 rounded-2xl">
          <h2 className="font-extrabold text-lg text-white mb-6">Hiring Funnel</h2>
          <div className="h-72">
            {funnelData.length === 0 ? (
              <div className="h-full flex items-center justify-center text-slate-500 text-sm">No data available</div>
            ) : (
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={funnelData} layout="vertical" margin={{ left: 10, right: 30 }}>
                  <CartesianGrid strokeDasharray="3 3" stroke="rgba(255,255,255,0.03)" />
                  <XAxis type="number" stroke="rgba(255,255,255,0.3)" />
                  <YAxis dataKey="name" type="category" stroke="rgba(255,255,255,0.3)" width={120} style={{ fontSize: "10px", fontWeight: "bold" }} />
                  <Tooltip contentStyle={{ background: "rgba(13,13,20,0.95)", border: "1px solid rgba(255,255,255,0.08)", borderRadius: "12px", color: "#fff" }} />
                  <Bar dataKey="value" fill="#6366f1" radius={[0, 4, 4, 0]}>
                    {funnelData.map((entry, index) => (
                      <Cell key={`cell-${index}`} fill={COLORS[index % COLORS.length]} />
                    ))}
                  </Bar>
                </BarChart>
              </ResponsiveContainer>
            )}
          </div>
        </div>

        {/* Applications by job */}
        <div className="glass-card p-6 rounded-2xl">
          <h2 className="font-extrabold text-lg text-white mb-6">Applicants by Job Posting</h2>
          <div className="h-72">
            {jobsChartData.length === 0 ? (
              <div className="h-full flex items-center justify-center text-slate-500 text-sm">No data available</div>
            ) : (
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={jobsChartData}>
                  <CartesianGrid strokeDasharray="3 3" stroke="rgba(255,255,255,0.03)" />
                  <XAxis dataKey="name" stroke="rgba(255,255,255,0.3)" style={{ fontSize: "10px" }} />
                  <YAxis stroke="rgba(255,255,255,0.3)" />
                  <Tooltip contentStyle={{ background: "rgba(13,13,20,0.95)", border: "1px solid rgba(255,255,255,0.08)", borderRadius: "12px", color: "#fff" }} />
                  <Bar dataKey="count" fill="#8b5cf6" radius={[4, 4, 0, 0]}>
                    {jobsChartData.map((entry, index) => (
                      <Cell key={`cell-${index}`} fill={COLORS[(index + 2) % COLORS.length]} />
                    ))}
                  </Bar>
                </BarChart>
              </ResponsiveContainer>
            )}
          </div>
        </div>

      </div>

      {/* Recent Applications list */}
      <div className="glass-card rounded-2xl overflow-hidden border border-white/5">
        <div className="p-6 border-b border-white/5 flex justify-between items-center bg-white/[0.01]">
          <h2 className="font-extrabold text-lg text-white">Recent Applications</h2>
          <Link
            href="/recruiter/jobs"
            className="text-xs text-indigo-400 hover:text-indigo-300 font-bold flex items-center gap-1"
          >
            Review Jobs <ArrowUpRight className="w-3.5 h-3.5" />
          </Link>
        </div>

        <div className="divide-y divide-white/5">
          {dashboard.recent_applications.length === 0 ? (
            <div className="p-8 text-slate-500 text-center text-sm">No applications submitted yet.</div>
          ) : (
            (dashboard.recent_applications as Array<{ id: string; candidate_name: string; job_title: string; created_at: string; match_score?: number; status: string }>).map((app) => (
              <div key={app.id} className="p-6 flex flex-col sm:flex-row sm:items-center justify-between gap-4 hover:bg-white/[0.01] transition">
                <div>
                  <h4 className="font-bold text-white text-base">{app.candidate_name}</h4>
                  <p className="text-sm text-slate-400 mt-1">{app.job_title} &bull; Applied {formatDate(app.created_at)}</p>
                </div>
                <div className="flex items-center gap-6 self-start sm:self-center">
                  {app.match_score !== undefined && (
                    <div className="text-right">
                      <span className="text-[10px] text-slate-500 font-bold block">Match Score</span>
                      <span className="text-sm font-extrabold text-indigo-400">{Math.round(app.match_score)}%</span>
                    </div>
                  )}
                  <StatusBadge status={app.status} />
                  <Link
                    href={`/recruiter/jobs/${app.job_id}/applicants`}
                    className="px-3.5 py-1.5 bg-white/5 hover:bg-white/10 transition border border-white/10 text-xs font-bold text-white rounded-lg"
                  >
                    View Match
                  </Link>
                </div>
              </div>
            ))
          )}
        </div>
      </div>
    </div>
  );
}
