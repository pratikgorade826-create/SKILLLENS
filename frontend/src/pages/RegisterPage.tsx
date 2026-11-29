import React, { useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { useForm } from "react-hook-form";
import { zodResolver } from "@hookform/resolvers/zod";
import { z } from "zod";
import { ArrowRight, Loader2, Lock, Mail, User } from "lucide-react";
import { SkillLensLogo } from "../components/SkillLensLogo";
import { ErrorAlert } from "../components/UIPrimitives";
import { useAuth } from "../context/AuthContext";
import { useToast } from "../context/ToastContext";

const registerSchema = z
  .object({
    fullName: z.string().min(2, "Full name must be at least 2 characters."),
    email: z.string().email("Please enter a valid email address."),
    password: z
      .string()
      .min(8, "Password must be at least 8 characters.")
      .regex(/[A-Z]/, "Password must contain at least one uppercase letter.")
      .regex(/[a-z]/, "Password must contain at least one lowercase letter.")
      .regex(/\d/, "Password must contain at least one number."),
    confirmPassword: z.string().min(8, "Please confirm your password."),
  })
  .refine((data) => data.password === data.confirmPassword, {
    message: "Passwords do not match.",
    path: ["confirmPassword"],
  });

type RegisterValues = z.infer<typeof registerSchema>;

export default function RegisterPage() {
  const { register: registerUser } = useAuth();
  const { showToast } = useToast();
  const navigate = useNavigate();
  const [apiError, setApiError] = useState<string | null>(null);

  const {
    register,
    handleSubmit,
    formState: { errors, isSubmitting },
  } = useForm<RegisterValues>({
    resolver: zodResolver(registerSchema),
  });

  const onSubmit = async (values: RegisterValues) => {
    setApiError(null);
    try {
      await registerUser(values.fullName, values.email, values.password);
      showToast("Account created! Let's complete your onboarding profile.", "success");
      navigate("/onboarding");
    } catch (err: any) {
      setApiError(err.message || "Registration failed. Please try again.");
    }
  };

  return (
    <div className="min-h-screen bg-[#101827] flex flex-col justify-center items-center px-4 py-12">
      <Link to="/" className="mb-8">
        <SkillLensLogo size={42} />
      </Link>

      <div className="saas-card p-7 sm:p-8 w-full max-w-md shadow-2xl">
        <h1 className="text-2xl font-bold text-white">Create your SkillLens account</h1>
        <p className="text-sm text-slate-400 mt-1">
          Start your AI-powered career discovery and personalised learning roadmap.
        </p>

        <div className="mt-5">
          <ErrorAlert message={apiError} />
        </div>

        <form onSubmit={handleSubmit(onSubmit)} className="space-y-4">
          <div>
            <label className="block text-xs font-medium text-slate-300 mb-1.5">Full Name</label>
            <div className="relative">
              <User className="w-4 h-4 text-slate-400 absolute left-3.5 top-3" />
              <input
                type="text"
                {...register("fullName")}
                placeholder="Aarav Verma"
                className="w-full pl-10 pr-3.5 py-2.5 rounded-xl bg-[#101827] border border-slate-700 text-sm text-white focus:outline-none focus:border-[#3B82F6]"
              />
            </div>
            {errors.fullName && <p className="text-xs text-rose-400 mt-1">{errors.fullName.message}</p>}
          </div>

          <div>
            <label className="block text-xs font-medium text-slate-300 mb-1.5">Email Address</label>
            <div className="relative">
              <Mail className="w-4 h-4 text-slate-400 absolute left-3.5 top-3" />
              <input
                type="email"
                {...register("email")}
                placeholder="you@university.edu"
                className="w-full pl-10 pr-3.5 py-2.5 rounded-xl bg-[#101827] border border-slate-700 text-sm text-white focus:outline-none focus:border-[#3B82F6]"
              />
            </div>
            {errors.email && <p className="text-xs text-rose-400 mt-1">{errors.email.message}</p>}
          </div>

          <div>
            <label className="block text-xs font-medium text-slate-300 mb-1.5">Password</label>
            <div className="relative">
              <Lock className="w-4 h-4 text-slate-400 absolute left-3.5 top-3" />
              <input
                type="password"
                {...register("password")}
                placeholder="Min 8 chars, upper, lower & number"
                className="w-full pl-10 pr-3.5 py-2.5 rounded-xl bg-[#101827] border border-slate-700 text-sm text-white focus:outline-none focus:border-[#3B82F6]"
              />
            </div>
            {errors.password && <p className="text-xs text-rose-400 mt-1">{errors.password.message}</p>}
          </div>

          <div>
            <label className="block text-xs font-medium text-slate-300 mb-1.5">Confirm Password</label>
            <div className="relative">
              <Lock className="w-4 h-4 text-slate-400 absolute left-3.5 top-3" />
              <input
                type="password"
                {...register("confirmPassword")}
                placeholder="Re-enter password"
                className="w-full pl-10 pr-3.5 py-2.5 rounded-xl bg-[#101827] border border-slate-700 text-sm text-white focus:outline-none focus:border-[#3B82F6]"
              />
            </div>
            {errors.confirmPassword && (
              <p className="text-xs text-rose-400 mt-1">{errors.confirmPassword.message}</p>
            )}
          </div>

          <button
            type="submit"
            disabled={isSubmitting}
            className="w-full inline-flex items-center justify-center gap-2 py-2.5 px-4 rounded-xl bg-[#3B82F6] hover:bg-blue-500 text-white text-sm font-semibold disabled:opacity-60 transition"
          >
            {isSubmitting ? <Loader2 className="w-4 h-4 animate-spin" /> : <ArrowRight className="w-4 h-4" />}
            Create Account
          </button>
        </form>

        <p className="text-xs text-slate-400 text-center mt-6">
          Already have an account?{" "}
          <Link to="/login" className="text-[#22D3EE] hover:underline font-semibold">
            Sign in
          </Link>
        </p>
      </div>
    </div>
  );
}
