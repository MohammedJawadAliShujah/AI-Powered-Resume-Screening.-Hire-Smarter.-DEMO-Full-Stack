"use client";

import React, { useState, useEffect } from "react";
import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import { useAuth } from "@/contexts/AuthContext";
import { apiClient } from "@/lib/api-client";
import { getInitials } from "@/lib/utils";
import type { Notification } from "@/types";
import { 
  Brain, 
  Bell, 
  Menu, 
  X, 
  LogOut, 
  User as UserIcon, 
  Settings,
  HelpCircle,
  Check
} from "lucide-react";
import { toast } from "sonner";

export default function Navigation() {
  const { user, logout } = useAuth();
  const pathname = usePathname();
  const router = useRouter();
  
  const [mobileMenuOpen, setMobileMenuOpen] = useState(false);
  const [userDropdownOpen, setUserDropdownOpen] = useState(false);
  const [notificationsOpen, setNotificationsOpen] = useState(false);
  
  const [notifications, setNotifications] = useState<Notification[]>([]);
  const [unreadCount, setUnreadCount] = useState(0);

  const isRecruiter = user?.role === "recruiter" || user?.role === "admin";

  const navLinks = isRecruiter
    ? [
        { label: "Dashboard", href: "/recruiter/dashboard" },
        { label: "Jobs Management", href: "/recruiter/jobs" },
      ]
    : [
        { label: "Dashboard", href: "/candidate/dashboard" },
        { label: "My Resumes", href: "/candidate/resumes" },
        { label: "Browse Jobs", href: "/candidate/jobs" },
        { label: "My Applications", href: "/candidate/applications" },
      ];

  useEffect(() => {
    const fetchNotifications = async () => {
      if (!user) return;
      try {
        const data = await apiClient.notifications.list();
        setNotifications(data);
        const countRes = await apiClient.notifications.unreadCount();
        setUnreadCount(countRes.count);
      } catch (err) {
        console.error("Failed to load notifications", err);
      }
    };

    fetchNotifications();
    const interval = setInterval(fetchNotifications, 30000); // Poll every 30 seconds
    return () => clearInterval(interval);
  }, [user]);

  const handleMarkAllRead = async () => {
    try {
      await apiClient.notifications.markAllRead();
      setUnreadCount(0);
      setNotifications((prev) => prev.map((n) => ({ ...n, is_read: true })));
      toast.success("All notifications marked as read");
    } catch {
      toast.error("Failed to update notifications");
    }
  };

  const handleMarkOneRead = async (id: string, e: React.MouseEvent) => {
    e.stopPropagation();
    try {
      await apiClient.notifications.markRead(id);
      setNotifications((prev) =>
        prev.map((n) => (n.id === id ? { ...n, is_read: true } : n))
      );
      setUnreadCount((prev) => Math.max(0, prev - 1));
    } catch {
      toast.error("Failed to update notification");
    }
  };

  const handleLogout = async () => {
    try {
      await logout();
      toast.success("Successfully logged out");
    } catch {
      toast.error("Failed to log out");
    }
  };

  if (!user) return null;

  return (
    <nav className="sticky top-0 z-50 w-full glass-panel border-b border-white/5 py-3 px-6 md:px-12 flex justify-between items-center">
      {/* Brand logo */}
      <Link href="/" className="flex items-center gap-2">
        <Brain className="w-7 h-7 text-indigo-500" />
        <span className="font-extrabold text-lg tracking-tight bg-gradient-to-r from-white to-indigo-300 bg-clip-text text-transparent">
          ResumeAI
        </span>
      </Link>

      {/* Desktop Links */}
      <div className="hidden md:flex items-center gap-6">
        {navLinks.map((link) => (
          <Link
            key={link.href}
            href={link.href}
            className={`text-sm font-semibold hover:text-indigo-400 transition ${
              pathname === link.href ? "text-indigo-400" : "text-slate-300"
            }`}
          >
            {link.label}
          </Link>
        ))}
      </div>

      {/* Actions */}
      <div className="flex items-center gap-4 relative">
        
        {/* Notifications Icon & Dropdown */}
        <div className="relative">
          <button
            onClick={() => {
              setNotificationsOpen(!notificationsOpen);
              setUserDropdownOpen(false);
            }}
            className="p-2 text-slate-300 hover:text-white rounded-lg hover:bg-white/5 transition relative cursor-pointer"
          >
            <Bell className="w-5 h-5" />
            {unreadCount > 0 && (
              <span className="absolute top-1.5 right-1.5 w-4 h-4 rounded-full bg-indigo-600 text-[9px] font-bold text-white flex items-center justify-center border border-[#0a0a0f]">
                {unreadCount}
              </span>
            )}
          </button>

          {/* Notifications Dropdown Panel */}
          {notificationsOpen && (
            <div className="absolute right-0 mt-3 w-80 rounded-2xl glass-panel shadow-2xl border border-white/10 overflow-hidden z-50 animate-fade-in">
              <div className="p-4 border-b border-white/5 flex justify-between items-center bg-white/[0.02]">
                <h3 className="font-bold text-sm">Notifications</h3>
                {unreadCount > 0 && (
                  <button
                    onClick={handleMarkAllRead}
                    className="text-xs text-indigo-400 hover:text-indigo-300 font-semibold cursor-pointer"
                  >
                    Mark all read
                  </button>
                )}
              </div>
              <div className="max-h-64 overflow-y-auto">
                {notifications.length === 0 ? (
                  <div className="p-6 text-center text-slate-500 text-xs">
                    No notifications yet.
                  </div>
                ) : (
                  notifications.map((notif) => (
                    <div
                      key={notif.id}
                      onClick={() => {
                        if (notif.action_url) router.push(notif.action_url);
                        setNotificationsOpen(false);
                      }}
                      className={`p-4 border-b border-white/5 flex gap-3 text-left transition hover:bg-white/5 cursor-pointer ${
                        !notif.is_read ? "bg-indigo-500/[0.03]" : ""
                      }`}
                    >
                      <div className="flex-1">
                        <h4 className="font-bold text-xs text-white mb-1">
                          {notif.title}
                        </h4>
                        <p className="text-slate-400 text-[11px] leading-relaxed">
                          {notif.message}
                        </p>
                      </div>
                      {!notif.is_read && (
                        <button
                          onClick={(e) => handleMarkOneRead(notif.id, e)}
                          className="self-center p-1 rounded bg-white/5 hover:bg-indigo-500/20 text-indigo-400 cursor-pointer"
                        >
                          <Check className="w-3.5 h-3.5" />
                        </button>
                      )}
                    </div>
                  ))
                )}
              </div>
            </div>
          )}
        </div>

        {/* User Profile Avatar Dropdown */}
        <div className="relative">
          <button
            onClick={() => {
              setUserDropdownOpen(!userDropdownOpen);
              setNotificationsOpen(false);
            }}
            className="flex items-center gap-2 p-1 rounded-xl bg-white/5 hover:bg-white/10 transition border border-white/5 cursor-pointer"
          >
            <div className="w-8 h-8 rounded-lg bg-indigo-600/20 border border-indigo-500/30 text-indigo-400 text-xs font-bold flex items-center justify-center">
              {getInitials(user.full_name)}
            </div>
            <span className="hidden sm:inline text-sm font-semibold text-slate-300 pr-2">
              {user.full_name}
            </span>
          </button>

          {/* User Dropdown Panel */}
          {userDropdownOpen && (
            <div className="absolute right-0 mt-3 w-56 rounded-2xl glass-panel shadow-2xl border border-white/10 overflow-hidden z-50 animate-fade-in">
              <div className="p-4 border-b border-white/5 bg-white/[0.02]">
                <div className="font-bold text-sm text-white">{user.full_name}</div>
                <div className="text-xs text-slate-500 truncate">{user.email}</div>
                <div className="inline-block px-2 py-0.5 mt-2 rounded bg-indigo-500/10 text-[9px] font-bold text-indigo-400 border border-indigo-500/20 uppercase tracking-wider">
                  {user.role}
                </div>
              </div>
              <div className="p-2 space-y-1">
                <Link
                  href={isRecruiter ? "/recruiter/profile" : "/candidate/profile"}
                  onClick={() => setUserDropdownOpen(false)}
                  className="flex items-center gap-2.5 px-3 py-2 text-xs font-semibold text-slate-300 hover:text-white rounded-lg hover:bg-white/5 transition"
                >
                  <UserIcon className="w-4 h-4 text-slate-400" />
                  My Profile
                </Link>
                <Link
                  href="#"
                  onClick={() => setUserDropdownOpen(false)}
                  className="flex items-center gap-2.5 px-3 py-2 text-xs font-semibold text-slate-300 hover:text-white rounded-lg hover:bg-white/5 transition"
                >
                  <Settings className="w-4 h-4 text-slate-400" />
                  Settings
                </Link>
                <Link
                  href="#"
                  onClick={() => setUserDropdownOpen(false)}
                  className="flex items-center gap-2.5 px-3 py-2 text-xs font-semibold text-slate-300 hover:text-white rounded-lg hover:bg-white/5 transition"
                >
                  <HelpCircle className="w-4 h-4 text-slate-400" />
                  Help Support
                </Link>
                <hr className="border-white/5 my-1" />
                <button
                  onClick={handleLogout}
                  className="w-full flex items-center gap-2.5 px-3 py-2 text-xs font-bold text-red-400 hover:text-red-300 rounded-lg hover:bg-red-500/5 transition text-left cursor-pointer"
                >
                  <LogOut className="w-4 h-4 text-red-400/80" />
                  Sign Out
                </button>
              </div>
            </div>
          )}
        </div>

        {/* Mobile menu button */}
        <button
          onClick={() => setMobileMenuOpen(!mobileMenuOpen)}
          className="md:hidden p-2 text-slate-300 hover:text-white rounded-lg hover:bg-white/5 transition cursor-pointer"
        >
          {mobileMenuOpen ? <X className="w-6 h-6" /> : <Menu className="w-6 h-6" />}
        </button>
      </div>

      {/* Mobile Links Overlay */}
      {mobileMenuOpen && (
        <div className="absolute top-[68px] left-0 w-full glass-panel border-b border-white/10 md:hidden flex flex-col p-6 gap-4 animate-fade-in z-40">
          {navLinks.map((link) => (
            <Link
              key={link.href}
              href={link.href}
              onClick={() => setMobileMenuOpen(false)}
              className={`text-sm font-semibold hover:text-indigo-400 transition py-2 ${
                pathname === link.href ? "text-indigo-400" : "text-slate-300"
              }`}
            >
              {link.label}
            </Link>
          ))}
        </div>
      )}
    </nav>
  );
}
