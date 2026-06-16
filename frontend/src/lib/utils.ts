import { clsx, type ClassValue } from "clsx";
import { twMerge } from "tailwind-merge";

export function cn(...inputs: ClassValue[]) {
  return twMerge(clsx(inputs));
}

export function formatDate(dateString: string): string {
  if (!dateString) return "N/A";
  const date = new Date(dateString);
  if (isNaN(date.getTime())) return "N/A";
  return date.toLocaleDateString("en-US", {
    year: "numeric",
    month: "short",
    day: "numeric",
  });
}

export function formatSalary(min?: number, max?: number, currency: string = "USD"): string {
  if (min === undefined && max === undefined) return "Not specified";
  
  const formatter = new Intl.NumberFormat("en-US", {
    style: "currency",
    currency,
    maximumFractionDigits: 0,
  });

  if (min !== undefined && max !== undefined) {
    return `${formatter.format(min)} - ${formatter.format(max)}`;
  } else if (min !== undefined) {
    return `From ${formatter.format(min)}`;
  } else {
    return `Up to ${formatter.format(max)}`;
  }
}

export function getInitials(name: string): string {
  if (!name) return "";
  return name
    .split(" ")
    .map((n) => n[0])
    .slice(0, 2)
    .join("")
    .toUpperCase();
}

export function getScoreColor(score: number): string {
  if (score >= 90) return "text-emerald-500 border-emerald-500/30 bg-emerald-500/10";
  if (score >= 75) return "text-green-500 border-green-500/30 bg-green-500/10";
  if (score >= 60) return "text-yellow-500 border-yellow-500/30 bg-yellow-500/10";
  if (score >= 40) return "text-orange-500 border-orange-500/30 bg-orange-500/10";
  return "text-red-500 border-red-500/30 bg-red-500/10";
}

export function getScoreColorBg(score: number): string {
  if (score >= 90) return "bg-emerald-500";
  if (score >= 75) return "bg-green-500";
  if (score >= 60) return "bg-yellow-500";
  if (score >= 40) return "bg-orange-500";
  return "bg-red-500";
}

export function formatFileSize(bytes: number): string {
  if (bytes === 0) return "0 Bytes";
  const k = 1024;
  const sizes = ["Bytes", "KB", "MB", "GB"];
  const i = Math.floor(Math.log(bytes) / Math.log(k));
  return parseFloat((bytes / Math.pow(k, i)).toFixed(2)) + " " + sizes[i];
}

export function truncate(text: string, maxLength: number): string {
  if (!text) return "";
  if (text.length <= maxLength) return text;
  return text.slice(0, maxLength) + "...";
}

export function sleep(ms: number): Promise<void> {
  return new Promise((resolve) => setTimeout(resolve, ms));
}
