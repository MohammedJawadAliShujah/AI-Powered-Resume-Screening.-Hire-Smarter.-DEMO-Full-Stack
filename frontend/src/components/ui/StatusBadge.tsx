import React from "react";
import { 
  FileText, 
  Search, 
  CheckCircle2, 
  Calendar, 
  Award, 
  XCircle, 
  LogOut 
} from "lucide-react";
import { cn } from "@/lib/utils";

interface StatusBadgeProps {
  status: string;
  className?: string;
}

export default function StatusBadge({ status, className }: StatusBadgeProps) {
  const normalized = status.toLowerCase();

  const configMap: Record<string, { label: string; style: string; icon: React.ComponentType<{ className?: string }> }> = {
    applied: {
      label: "Applied",
      style: "text-blue-400 bg-blue-500/10 border-blue-500/20",
      icon: FileText,
    },
    reviewing: {
      label: "Reviewing",
      style: "text-yellow-400 bg-yellow-500/10 border-yellow-500/20",
      icon: Search,
    },
    shortlisted: {
      label: "Shortlisted",
      style: "text-green-400 bg-green-500/10 border-green-500/20",
      icon: CheckCircle2,
    },
    interview: {
      label: "Interview",
      style: "text-purple-400 bg-purple-500/10 border-purple-500/20",
      icon: Calendar,
    },
    interview_scheduled: {
      label: "Interview",
      style: "text-purple-400 bg-purple-500/10 border-purple-500/20",
      icon: Calendar,
    },
    offered: {
      label: "Offered",
      style: "text-emerald-400 bg-emerald-500/10 border-emerald-500/20",
      icon: Award,
    },
    hired: {
      label: "Hired",
      style: "text-emerald-400 bg-emerald-500/10 border-emerald-500/20",
      icon: Award,
    },
    rejected: {
      label: "Rejected",
      style: "text-red-400 bg-red-500/10 border-red-500/20",
      icon: XCircle,
    },
    withdrawn: {
      label: "Withdrawn",
      style: "text-slate-400 bg-slate-500/10 border-slate-500/20",
      icon: LogOut,
    },
  };

  const current = configMap[normalized] || {
    label: status,
    style: "text-slate-400 bg-slate-500/10 border-slate-500/20",
    icon: FileText,
  };

  const Icon = current.icon;

  return (
    <span
      className={cn(
        "inline-flex items-center gap-1.5 px-2.5 py-1 rounded-full text-xs font-semibold border",
        current.style,
        className
      )}
    >
      <Icon className="w-3.5 h-3.5" />
      {current.label}
    </span>
  );
}
