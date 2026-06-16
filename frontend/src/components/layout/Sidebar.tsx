"use client";

import React from "react";
import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import { useAuth } from "@/contexts/AuthContext";
import { 
  LayoutDashboard, 
  FileText, 
  Search, 
  ClipboardList, 
  User as UserIcon, 
  Briefcase, 
  Settings, 
  HelpCircle, 
  LogOut 
} from "lucide-react";
import { cn } from "@/lib/utils";
import { toast } from "sonner";

export default function Sidebar() {
  const { user, logout } = useAuth();
  const pathname = usePathname();

  if (!user) return null;

  const isRecruiter = user.role === "recruiter" || user.role === "admin";

  const candidateLinks = [
    { label: "Dashboard", href: "/candidate/dashboard", icon: LayoutDashboard },
    { label: "My Resumes", href: "/candidate/resumes", icon: FileText },
    { label: "Browse Jobs", href: "/candidate/jobs", icon: Search },
    { label: "My Applications", href: "/candidate/applications", icon: ClipboardList },
    { label: "Profile", href: "/candidate/profile", icon: UserIcon },
  ];

  const recruiterLinks = [
    { label: "Dashboard", href: "/recruiter/dashboard", icon: LayoutDashboard },
    { label: "My Jobs", href: "/recruiter/jobs", icon: Briefcase },
    { label: "Profile", href: "/recruiter/profile", icon: UserIcon },
  ];

  const activeLinks = isRecruiter ? recruiterLinks : candidateLinks;

  const handleLogout = async () => {
    try {
      await logout();
      toast.success("Successfully logged out");
    } catch {
      toast.error("Failed to log out");
    }
  };

  return (
    <aside className="hidden md:flex flex-col w-64 h-[calc(100vh-68px)] bg-[#0d0d14] border-r border-white/5 p-4 justify-between select-none">
      {/* Top Menu Links */}
      <div className="space-y-1">
        {activeLinks.map((link) => {
          const Icon = link.icon;
          const isActive = pathname === link.href;

          return (
            <Link
              key={link.href}
              href={link.href}
              className={cn(
                "flex items-center gap-3 px-4 py-3 text-sm font-semibold rounded-xl border border-transparent transition-all",
                isActive
                  ? "bg-indigo-600/10 border-indigo-500/20 text-indigo-400 shadow-[0_0_15px_rgba(99,102,241,0.05)]"
                  : "text-slate-400 hover:text-white hover:bg-white/5"
              )}
            >
              <Icon className="w-5 h-5" />
              {link.label}
            </Link>
          );
        })}
      </div>

      {/* Bottom links */}
      <div className="space-y-1 border-t border-white/5 pt-4">
        <Link
          href="#"
          className="flex items-center gap-3 px-4 py-2.5 text-sm font-semibold text-slate-400 hover:text-white rounded-xl hover:bg-white/5 transition"
        >
          <HelpCircle className="w-5 h-5" />
          Help & Support
        </Link>
        <Link
          href="#"
          className="flex items-center gap-3 px-4 py-2.5 text-sm font-semibold text-slate-400 hover:text-white rounded-xl hover:bg-white/5 transition"
        >
          <Settings className="w-5 h-5" />
          Settings
        </Link>
        <button
          onClick={handleLogout}
          className="w-full flex items-center gap-3 px-4 py-2.5 text-sm font-bold text-red-400 hover:text-red-300 rounded-xl hover:bg-red-500/5 transition text-left cursor-pointer"
        >
          <LogOut className="w-5 h-5" />
          Sign Out
        </button>
      </div>
    </aside>
  );
}
