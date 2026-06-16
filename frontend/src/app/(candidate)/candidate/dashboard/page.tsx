"use client";

import React from "react";
import Link from "next/link";
import { useQuery } from "@tanstack/react-query";
import { apiClient } from "@/lib/api-client";
import { useAuth } from "@/contexts/AuthContext";
import ScoreGauge from "@/components/ui/ScoreGauge";
import StatusBadge from "@/components/ui/StatusBadge";
import { formatDate } from "@/lib/utils";
import { 
  FileText, 
  Search, 
  Upload, 
  Briefcase, 
  Sparkles, 
  ArrowUpRight, 
  ClipboardList, 
  Loader2, 
  CheckCircle2, 
  Users 
} from "lucide-react";
import { 
  ResponsiveContainer, 
  PieChart, 
  Pie, 
  Cell, 
  Tooltip,
  Legend 
} from "recharts";

export default function CandidateDashboard() {
  const { user } = useAuth();

  const { data: dashboard, isLoading } = useQuery({
    queryKey: ["candidate-dashboard"],
    queryFn: () => apiClient.analytics.candidateDashboard(),
  });

  const { data: resumes } = useQuery({
    queryKey: ["resumes"],
    queryFn: () => apiClient.resumes.list(),
  });

  if (isLoading) {
    return (
      <div className="flex justify-center items-center h-96">
        <Loader2 className="w-8 h-8 text-indigo-500 animate-spin" />
      </div>
    );
  }

  // Fallback default values
  const stats = dashboard || {
    total_applications: 0,
    by_status: {},
    avg_match_score: 0,
    recent_applications: [],
  };

  const primaryResume = resumes?.find((r) => r.is_primary);

  // Donut chart formatting
  const chartData = Object.entries(stats.by_status).map(([status, count]) => ({
    name: status.toUpperCase(),
    value: Number(count),
  }));

  const COLORS = ["#6366f1", "#f59e0b", "#22c55e", "#a855f7", "#ef4444", "#64748b"];

  return (
    <div className="space-y-8 animate-fade-in">
      {/* Welcome Header */}
      <div className="flex flex-col md:flex-row justify-between items-start md:items-center gap-4">
        <div>
          <h1 className="text-3xl font-extrabold text-white">
            Hello, {user?.full_name || "Candidate"}!
          </h1>
          <p className="text-slate-400 text-sm mt-1">
            Here&apos;s the latest status on your applications and resume ATS scores.
          </p>
        </div>
        <div className="flex gap-3">
          <Link
            href="/candidate/resumes"
            className="flex items-center gap-2 px-4 py-2 text-sm font-semibold bg-indigo-600 hover:bg-indigo-500 transition rounded-xl text-white shadow-[0_0_15px_rgba(99,102,241,0.3)]"
          >
            <Upload className="w-4 h-4" />
            Upload Resume
          </Link>
          <Link
            href="/candidate/jobs"
            className="flex items-center gap-2 px-4 py-2 text-sm font-semibold bg-white/5 border border-white/10 hover:bg-white/10 transition rounded-xl text-white"
          >
            <Search className="w-4 h-4" />
            Browse Jobs
          </Link>
        </div>
      </div>

      {/* Stats Row */}
      <div className="grid grid-cols-1 md:grid-cols-4 gap-6">
        <div className="glass-card p-6 rounded-2xl flex items-center gap-4">
          <div className="w-12 h-12 rounded-xl bg-indigo-500/10 flex items-center justify-center border border-indigo-500/20">
            <ClipboardList className="w-6 h-6 text-indigo-400" />
          </div>
          <div>
            <div className="text-2xl font-extrabold text-white">{stats.total_applications}</div>
            <div className="text-xs text-slate-400 font-semibold uppercase tracking-wider mt-0.5">
              Total Applications
            </div>
          </div>
        </div>

        <div className="glass-card p-6 rounded-2xl flex items-center gap-4">
          <div className="w-12 h-12 rounded-xl bg-green-500/10 flex items-center justify-center border border-green-500/20">
            <CheckCircle2 className="w-6 h-6 text-green-400" />
          </div>
          <div>
            <div className="text-2xl font-extrabold text-white">
              {stats.by_status.shortlisted || 0}
            </div>
            <div className="text-xs text-slate-400 font-semibold uppercase tracking-wider mt-0.5">
              Shortlisted
            </div>
          </div>
        </div>

        <div className="glass-card p-6 rounded-2xl flex items-center gap-4">
          <div className="w-12 h-12 rounded-xl bg-yellow-500/10 flex items-center justify-center border border-yellow-500/20">
            <Sparkles className="w-6 h-6 text-yellow-400" />
          </div>
          <div>
            <div className="text-2xl font-extrabold text-white">
              {stats.avg_match_score ? `${Math.round(stats.avg_match_score)}%` : "N/A"}
            </div>
            <div className="text-xs text-slate-400 font-semibold uppercase tracking-wider mt-0.5">
              Average Match Score
            </div>
          </div>
        </div>

        <div className="glass-card p-6 rounded-2xl flex items-center gap-4">
          <div className="w-12 h-12 rounded-xl bg-purple-500/10 flex items-center justify-center border border-purple-500/20">
            <Briefcase className="w-6 h-6 text-purple-400" />
          </div>
          <div>
            <div className="text-2xl font-extrabold text-white">
              {resumes?.length || 0}
            </div>
            <div className="text-xs text-slate-400 font-semibold uppercase tracking-wider mt-0.5">
              Resumes Uploaded
            </div>
          </div>
        </div>
      </div>

      {/* Main Grid content */}
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-8">
        
        {/* Left Column - Applications List & Charts */}
        <div className="lg:col-span-8 space-y-8">
          
          {/* Applications list */}
          <div className="glass-card rounded-2xl overflow-hidden border border-white/5">
            <div className="p-6 border-b border-white/5 flex justify-between items-center bg-white/[0.01]">
              <h2 className="font-extrabold text-lg text-white">Recent Applications</h2>
              <Link
                href="/candidate/applications"
                className="text-xs text-indigo-400 hover:text-indigo-300 font-bold flex items-center gap-1"
              >
                View All <ArrowUpRight className="w-3.5 h-3.5" />
              </Link>
            </div>
            
            <div className="divide-y divide-white/5">
              {stats.recent_applications.length === 0 ? (
                <div className="p-8 text-center text-slate-400 text-sm">
                  You haven&apos;t applied to any jobs yet.{" "}
                  <Link href="/candidate/jobs" className="text-indigo-400 hover:underline">
                    Browse jobs &rarr;
                  </Link>
                </div>
              ) : (
                (stats.recent_applications as Array<{ id: string; job_title: string; company_name: string; location: string; created_at: string; match_score?: number; status: string }>).map((app) => (
                  <div key={app.id} className="p-6 flex flex-col sm:flex-row sm:items-center justify-between gap-4 hover:bg-white/[0.01] transition">
                    <div>
                      <h4 className="font-bold text-white text-base">{app.job_title}</h4>
                      <p className="text-sm text-slate-400 mt-1">{app.company_name} &bull; {app.location}</p>
                      <p className="text-xs text-slate-500 mt-2">Applied on {formatDate(app.created_at)}</p>
                    </div>
                    <div className="flex items-center gap-4 self-start sm:self-center">
                      {app.match_score !== undefined && (
                        <div className="text-right">
                          <span className="text-xs text-slate-500 font-bold block">Match Score</span>
                          <span className="text-sm font-extrabold text-indigo-400">{Math.round(app.match_score)}%</span>
                        </div>
                      )}
                      <StatusBadge status={app.status} />
                    </div>
                  </div>
                ))
              )}
            </div>
          </div>

          {/* Status Distribution Chart */}
          {chartData.length > 0 && (
            <div className="glass-card p-6 rounded-2xl">
              <h2 className="font-extrabold text-lg text-white mb-6">Application Status Breakdown</h2>
              <div className="h-64">
                <ResponsiveContainer width="100%" height="100%">
                  <PieChart>
                    <Pie
                      data={chartData}
                      cx="50%"
                      cy="50%"
                      innerRadius={60}
                      outerRadius={80}
                      paddingAngle={5}
                      dataKey="value"
                    >
                      {chartData.map((entry, index) => (
                        <Cell key={`cell-${index}`} fill={COLORS[index % COLORS.length]} />
                      ))}
                    </Pie>
                    <Tooltip 
                      contentStyle={{ background: "rgba(13,13,20,0.95)", border: "1px solid rgba(255,255,255,0.08)", borderRadius: "12px" }}
                      itemStyle={{ color: "#fff" }}
                    />
                    <Legend verticalAlign="bottom" height={36} iconType="circle" />
                  </PieChart>
                </ResponsiveContainer>
              </div>
            </div>
          )}
        </div>

        {/* Right Column - Resume Health Score */}
        <div className="lg:col-span-4 space-y-8">
          <div className="glass-card p-6 rounded-2xl text-center flex flex-col items-center">
            <h2 className="font-extrabold text-lg text-white mb-6 self-start">Resume ATS Health</h2>
            
            {primaryResume ? (
              <div className="space-y-6 w-full">
                <ScoreGauge score={primaryResume.ats_score || 0} size="lg" label="ATS Score" />
                
                <div className="text-left bg-white/5 p-4 rounded-xl border border-white/5 space-y-2">
                  <div className="text-xs font-bold text-slate-400">Primary File</div>
                  <div className="text-sm text-white font-bold truncate flex items-center gap-2">
                    <FileText className="w-4 h-4 text-indigo-400 shrink-0" />
                    {primaryResume.file_name}
                  </div>
                  <div className="text-xs text-slate-500">
                    Uploaded {formatDate(primaryResume.created_at)}
                  </div>
                </div>

                <Link
                  href={`/candidate/resumes`}
                  className="w-full inline-flex items-center justify-center py-3 text-xs font-bold text-indigo-400 hover:text-indigo-300 bg-indigo-500/5 hover:bg-indigo-500/10 border border-indigo-500/10 rounded-xl transition"
                >
                  View Details & Suggestions
                </Link>
              </div>
            ) : (
              <div className="py-8 space-y-4">
                <div className="w-16 h-16 rounded-full bg-slate-500/10 flex items-center justify-center mx-auto border border-slate-500/20">
                  <FileText className="w-8 h-8 text-slate-500" />
                </div>
                <div className="text-sm text-slate-400">No primary resume uploaded yet.</div>
                <Link
                  href="/candidate/resumes"
                  className="inline-flex items-center gap-1.5 px-4 py-2 text-xs font-bold bg-indigo-600 hover:bg-indigo-500 transition rounded-xl text-white shadow-[0_0_15px_rgba(99,102,241,0.2)]"
                >
                  <Upload className="w-3.5 h-3.5" /> Upload Now
                </Link>
              </div>
            )}
          </div>
        </div>
      </div>
    </div>
  );
}
