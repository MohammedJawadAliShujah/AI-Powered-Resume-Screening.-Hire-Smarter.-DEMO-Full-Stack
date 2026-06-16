"use client";

import React, { useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { useForm } from "react-hook-form";
import { zodResolver } from "@hookform/resolvers/zod";
import * as zod from "zod";
import { useAuth } from "@/contexts/AuthContext";
import { Brain, Eye, EyeOff, Loader2 } from "lucide-react";
import { toast } from "sonner";

const loginSchema = zod.object({
  email: zod.string().email("Please enter a valid email address"),
  password: zod.string().min(1, "Password is required"),
});

type LoginFields = zod.infer<typeof loginSchema>;

export default function LoginPage() {
  const { login } = useAuth();
  const router = useRouter();
  const [showPassword, setShowPassword] = useState(false);
  const [isLoading, setIsLoading] = useState(false);

  const {
    register,
    handleSubmit,
    formState: { errors },
  } = useForm<LoginFields>({
    resolver: zodResolver(loginSchema),
  });

  const onSubmit = async (data: LoginFields) => {
    setIsLoading(true);
    try {
      await login(data.email, data.password);
      toast.success("Welcome back!");
      // Redirect based on role
      // In a real application, the auth user role dictates where they land.
      // We will parse the JWT payload or user response.
      // We wait for user state.
      setTimeout(() => {
        // Simple client-side routing based on localStorage or user context
        const userStr = localStorage.getItem("user") || "{}";
        const parsedUser = JSON.parse(userStr);
        if (parsedUser.role === "recruiter" || parsedUser.role === "admin") {
          router.push("/recruiter/dashboard");
        } else {
          router.push("/candidate/dashboard");
        }
      }, 500);
    } catch (error: unknown) {
      const err = error as Error;
      toast.error(err.message || "Failed to sign in. Please check your credentials.");
    } finally {
      setIsLoading(false);
    }
  };

  return (
    <div className="min-h-screen grid grid-cols-1 lg:grid-cols-12 bg-[#0a0a0f] text-white">
      {/* Left panel - Branding */}
      <div className="hidden lg:flex lg:col-span-5 relative flex-col justify-between p-12 bg-gradient-to-br from-indigo-900 via-[#131326] to-[#0a0a0f] border-r border-white/5 overflow-hidden">
        {/* Glow circles */}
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
            Streamlining the path to your next hire.
          </h2>
          <p className="text-slate-400">
            Securely upload resumes, run compatibility checks, and view match dashboards instantly.
          </p>
        </div>

        <p className="text-sm text-slate-500 z-10">&copy; ResumeAI Inc.</p>
      </div>

      {/* Right panel - Form */}
      <div className="col-span-1 lg:col-span-7 flex items-center justify-center p-8 sm:p-16 relative">
        {/* Mobile Logo */}
        <div className="lg:hidden absolute top-8 left-8">
          <Link href="/" className="flex items-center gap-2">
            <Brain className="w-6 h-6 text-indigo-400" />
            <span className="font-bold text-lg">ResumeAI</span>
          </Link>
        </div>

        <div className="w-full max-w-md animate-fade-in">
          <div className="mb-8">
            <h1 className="text-3xl font-extrabold mb-2 bg-gradient-to-r from-white to-slate-300 bg-clip-text text-transparent">
              Welcome back
            </h1>
            <p className="text-slate-400 text-sm">
              Enter your credentials to access your dashboard.
            </p>
          </div>

          <form onSubmit={handleSubmit(onSubmit)} className="space-y-6">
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
              <div className="flex justify-between items-center mb-2">
                <label htmlFor="password" className="text-sm font-semibold text-slate-300">
                  Password
                </label>
                <Link href="#" className="text-xs text-indigo-400 hover:text-indigo-300 transition">
                  Forgot Password?
                </Link>
              </div>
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
              {errors.password && (
                <p className="mt-2 text-xs text-red-500">{errors.password.message}</p>
              )}
            </div>

            <button
              type="submit"
              disabled={isLoading}
              className="w-full py-3 bg-indigo-600 hover:bg-indigo-500 disabled:bg-indigo-600/50 rounded-xl font-bold transition flex items-center justify-center gap-2 shadow-[0_0_15px_rgba(99,102,241,0.3)] cursor-pointer"
            >
              {isLoading ? (
                <>
                  <Loader2 className="w-5 h-5 animate-spin" />
                  Signing In...
                </>
              ) : (
                "Sign In"
              )}
            </button>
          </form>

          <p className="mt-8 text-center text-sm text-slate-400">
            Don&apos;t have an account?{" "}
            <Link href="/auth/register" className="font-semibold text-indigo-400 hover:text-indigo-300 transition">
              Create an account
            </Link>
          </p>
        </div>
      </div>
    </div>
  );
}
