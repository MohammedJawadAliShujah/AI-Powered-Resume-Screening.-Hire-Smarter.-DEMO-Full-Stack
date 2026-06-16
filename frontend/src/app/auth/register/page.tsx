"use client";

import React, { useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { useForm } from "react-hook-form";
import { zodResolver } from "@hookform/resolvers/zod";
import * as zod from "zod";
import { apiClient } from "@/lib/api-client";
import { Brain, Eye, EyeOff, Loader2, Briefcase, User as UserIcon } from "lucide-react";
import { toast } from "sonner";

const registerSchema = zod
  .object({
    fullName: zod.string().min(1, "Full Name is required").max(100),
    email: zod.string().email("Please enter a valid email address"),
    role: zod.enum(["candidate", "recruiter"]),
    password: zod
      .string()
      .min(8, "Password must be at least 8 characters long")
      .regex(/[A-Z]/, "Password must contain at least one uppercase letter")
      .regex(/[a-z]/, "Password must contain at least one lowercase letter")
      .regex(/[0-9]/, "Password must contain at least one number"),
    confirmPassword: zod.string().min(1, "Please confirm your password"),
  })
  .refine((data) => data.password === data.confirmPassword, {
    message: "Passwords do not match",
    path: ["confirmPassword"],
  });

type RegisterFields = zod.infer<typeof registerSchema>;

export default function RegisterPage() {
  const router = useRouter();
  const [showPassword, setShowPassword] = useState(false);
  const [isLoading, setIsLoading] = useState(false);
  const [selectedRole, setSelectedRole] = useState<"candidate" | "recruiter">("candidate");

  const {
    register,
    handleSubmit,
    setValue,
    watch,
    formState: { errors },
  } = useForm<RegisterFields>({
    resolver: zodResolver(registerSchema),
    defaultValues: {
      role: "candidate",
    },
  });

  const passwordVal = watch("password") || "";

  // Password strength checks
  const hasMinLen = passwordVal.length >= 8;
  const hasUpper = /[A-Z]/.test(passwordVal);
  const hasLower = /[a-z]/.test(passwordVal);
  const hasNumber = /[0-9]/.test(passwordVal);

  const onSubmit = async (data: RegisterFields) => {
    setIsLoading(true);
    try {
      await apiClient.auth.register({
        email: data.email,
        password: data.password,
        full_name: data.fullName,
        role: data.role,
      });
      toast.success("Account created successfully! Please sign in.");
      router.push("/auth/login");
    } catch (error: unknown) {
      const err = error as Error;
      toast.error(err.message || "Registration failed. Email might already be taken.");
    } finally {
      setIsLoading(false);
    }
  };

  const handleRoleSelect = (role: "candidate" | "recruiter") => {
    setSelectedRole(role);
    setValue("role", role);
  };

  return (
    <div className="min-h-screen grid grid-cols-1 lg:grid-cols-12 bg-[#0a0a0f] text-white">
      {/* Left panel - Branding */}
      <div className="hidden lg:flex lg:col-span-5 relative flex-col justify-between p-12 bg-gradient-to-br from-indigo-900 via-[#131326] to-[#0a0a0f] border-r border-white/5 overflow-hidden">
        <div className="absolute top-1/4 left-1/4 w-96 h-96 bg-indigo-500/10 rounded-full blur-[100px] pointer-events-none" />
        <div className="absolute bottom-1/4 right-1/4 w-96 h-96 bg-purple-500/10 rounded-full blur-[100px] pointer-events-none" />

        <Link href="/" className="flex items-center gap-2 z-10">
          <Brain className="w-8 h-8 text-indigo-400" />
          <span className="font-extrabold text-xl bg-gradient-to-r from-white to-indigo-300 bg-clip-text text-transparent">
            ResumeAI
          </span>
        </Link>

        <div className="z-10">
          <h2 className="text-4xl font-extrabold mb-4 leading-tight">
            Accelerate your hiring journey.
          </h2>
          <p className="text-slate-400">
            Create an account to upload CVs, compile compliance scores, and check top match lists.
          </p>
        </div>

        <p className="text-sm text-slate-500 z-10">&copy; ResumeAI Inc.</p>
      </div>

      {/* Right panel - Form */}
      <div className="col-span-1 lg:col-span-7 flex items-center justify-center p-8 sm:p-16 relative">
        <div className="lg:hidden absolute top-8 left-8">
          <Link href="/" className="flex items-center gap-2">
            <Brain className="w-6 h-6 text-indigo-400" />
            <span className="font-bold text-lg">ResumeAI</span>
          </Link>
        </div>

        <div className="w-full max-w-md animate-fade-in py-12">
          <div className="mb-8">
            <h1 className="text-3xl font-extrabold mb-2 bg-gradient-to-r from-white to-slate-300 bg-clip-text text-transparent">
              Create an account
            </h1>
            <p className="text-slate-400 text-sm">
              Sign up today and get access to our AI suite.
            </p>
          </div>

          <form onSubmit={handleSubmit(onSubmit)} className="space-y-5">
            {/* Role Selector Card */}
            <div>
              <label className="block text-sm font-semibold text-slate-300 mb-3">
                Select Your Role
              </label>
              <div className="grid grid-cols-2 gap-4">
                <button
                  type="button"
                  onClick={() => handleRoleSelect("candidate")}
                  className={`flex items-center gap-3 p-4 rounded-xl border text-left transition-all ${
                    selectedRole === "candidate"
                      ? "border-indigo-500 bg-indigo-500/10 text-white"
                      : "border-white/5 bg-white/5 text-slate-400 hover:border-white/10"
                  }`}
                >
                  <UserIcon className="w-5 h-5 text-indigo-400" />
                  <div>
                    <div className="font-bold text-sm">Candidate</div>
                    <div className="text-xs text-slate-500">Apply & screen CV</div>
                  </div>
                </button>

                <button
                  type="button"
                  onClick={() => handleRoleSelect("recruiter")}
                  className={`flex items-center gap-3 p-4 rounded-xl border text-left transition-all ${
                    selectedRole === "recruiter"
                      ? "border-indigo-500 bg-indigo-500/10 text-white"
                      : "border-white/5 bg-white/5 text-slate-400 hover:border-white/10"
                  }`}
                >
                  <Briefcase className="w-5 h-5 text-indigo-400" />
                  <div>
                    <div className="font-bold text-sm">Recruiter</div>
                    <div className="text-xs text-slate-500">Post jobs & rank</div>
                  </div>
                </button>
              </div>
            </div>

            <div>
              <label htmlFor="fullName" className="block text-sm font-semibold text-slate-300 mb-2">
                Full Name
              </label>
              <input
                id="fullName"
                type="text"
                placeholder="John Doe"
                {...register("fullName")}
                className={`w-full px-4 py-3 bg-white/5 border rounded-xl text-white placeholder-slate-500 focus:outline-none focus:ring-2 focus:ring-indigo-500/50 transition ${
                  errors.fullName ? "border-red-500" : "border-white/10 focus:border-indigo-500"
                }`}
              />
              {errors.fullName && (
                <p className="mt-2 text-xs text-red-500">{errors.fullName.message}</p>
              )}
            </div>

            <div>
              <label htmlFor="email" className="block text-sm font-semibold text-slate-300 mb-2">
                Email Address
              </label>
              <input
                id="email"
                type="email"
                placeholder="you@example.com"
                {...register("email")}
                className={`w-full px-4 py-3 bg-white/5 border rounded-xl text-white placeholder-slate-500 focus:outline-none focus:ring-2 focus:ring-indigo-500/50 transition ${
                  errors.email ? "border-red-500" : "border-white/10 focus:border-indigo-500"
                }`}
              />
              {errors.email && (
                <p className="mt-2 text-xs text-red-500">{errors.email.message}</p>
              )}
            </div>

            <div>
              <label htmlFor="password" className="block text-sm font-semibold text-slate-300 mb-2">
                Password
              </label>
              <div className="relative">
                <input
                  id="password"
                  type={showPassword ? "text" : "password"}
                  placeholder="••••••••"
                  {...register("password")}
                  className={`w-full px-4 py-3 bg-white/5 border rounded-xl text-white placeholder-slate-500 focus:outline-none focus:ring-2 focus:ring-indigo-500/50 transition pr-10 ${
                    errors.password ? "border-red-500" : "border-white/10 focus:border-indigo-500"
                  }`}
                />
                <button
                  type="button"
                  onClick={() => setShowPassword(!showPassword)}
                  className="absolute right-3 top-1/2 -translate-y-1/2 text-slate-400 hover:text-white transition"
                >
                  {showPassword ? <EyeOff className="w-5 h-5" /> : <Eye className="w-5 h-5" />}
                </button>
              </div>
              
              {/* Strength Indicators */}
              <div className="mt-3 grid grid-cols-4 gap-2">
                <div className={`h-1 rounded ${hasMinLen ? "bg-emerald-500" : "bg-white/10"}`} />
                <div className={`h-1 rounded ${hasUpper ? "bg-emerald-500" : "bg-white/10"}`} />
                <div className={`h-1 rounded ${hasLower ? "bg-emerald-500" : "bg-white/10"}`} />
                <div className={`h-1 rounded ${hasNumber ? "bg-emerald-500" : "bg-white/10"}`} />
              </div>
              <p className="text-[10px] text-slate-500 mt-1.5">
                Must be at least 8 chars with 1 uppercase, 1 lowercase, and 1 digit.
              </p>
              {errors.password && (
                <p className="mt-2 text-xs text-red-500">{errors.password.message}</p>
              )}
            </div>

            <div>
              <label htmlFor="confirmPassword" className="block text-sm font-semibold text-slate-300 mb-2">
                Confirm Password
              </label>
              <input
                id="confirmPassword"
                type="password"
                placeholder="••••••••"
                {...register("confirmPassword")}
                className={`w-full px-4 py-3 bg-white/5 border rounded-xl text-white placeholder-slate-500 focus:outline-none focus:ring-2 focus:ring-indigo-500/50 transition ${
                  errors.confirmPassword ? "border-red-500" : "border-white/10 focus:border-indigo-500"
                }`}
              />
              {errors.confirmPassword && (
                <p className="mt-2 text-xs text-red-500">{errors.confirmPassword.message}</p>
              )}
            </div>

            <button
              type="submit"
              disabled={isLoading}
              className="w-full py-3 bg-indigo-600 hover:bg-indigo-500 disabled:bg-indigo-600/50 rounded-xl font-bold transition flex items-center justify-center gap-2 shadow-[0_0_15px_rgba(99,102,241,0.3)] mt-2 cursor-pointer"
            >
              {isLoading ? (
                <>
                  <Loader2 className="w-5 h-5 animate-spin" />
                  Creating Account...
                </>
              ) : (
                "Create Account"
              )}
            </button>
          </form>

          <p className="mt-6 text-center text-sm text-slate-400">
            Already have an account?{" "}
            <Link href="/auth/login" className="font-semibold text-indigo-400 hover:text-indigo-300 transition">
              Sign In
            </Link>
          </p>
        </div>
      </div>
    </div>
  );
}
