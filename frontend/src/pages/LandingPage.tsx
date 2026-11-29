import React from "react";
import { Link } from "react-router-dom";
import {
  ArrowRight,
  Award,
  CheckCircle2,
  Compass,
  FileSearch,
  FolderGit2,
  Layers,
  Map,
  ShieldCheck,
  Target,
  TrendingUp,
} from "lucide-react";
import { SkillLensLogo } from "../components/SkillLensLogo";
import { useAuth } from "../context/AuthContext";

const HOW_IT_WORKS = [
  {
    step: "01",
    title: "Build Your Profile",
    desc: "Complete the 6-step onboarding wizard and optionally extract skills from your resume or public GitHub.",
  },
  {
    step: "02",
    title: "Analyze Resume & GitHub",
    desc: "Upload your PDF/DOCX resume or link public GitHub repositories to enrich your structured skill profile.",
  },
  {
    step: "03",
    title: "Discover & Analyze Gaps",
    desc: "Explore your top 3 career matches and inspect skill gaps between your current proficiency and target role competencies.",
  },
  {
    step: "04",
    title: "Follow Adaptive Roadmaps",
    desc: "Execute 4, 8, or 12-week plans aligned with your weekly hours, build portfolio projects, and track real progress.",
  },
];

const KEY_FEATURES = [
  {
    icon: Award,
    title: "Profile & GitHub Intelligence",
    desc: "Extracts structured skills and project experience from onboarding inputs, PDF/DOCX resumes, and public GitHub repositories.",
  },
  {
    icon: Compass,
    title: "AI Career Intelligence",
    desc: "Transparent compatibility scoring combining Skill (35%), Interest (25%), Education/Experience (20%), and Preferences (20%).",
  },
  {
    icon: Target,
    title: "Skill Gap Analyzer",
    desc: "Compares your current skills against career competencies so you know exactly which skills to prioritize next.",
  },
  {
    icon: Map,
    title: "Personalised Roadmaps",
    desc: "4, 8, or 12-week weekly timelines with pending, in-progress, and completed task tracking and trusted learning resources.",
  },
  {
    icon: FolderGit2,
    title: "Project Recommender & Rubric",
    desc: "Actionable beginner-to-advanced portfolio project blueprints plus static GitHub repository evaluation.",
  },
  {
    icon: TrendingUp,
    title: "Adaptive Learning & Progress",
    desc: "Dynamically adjusts future tasks based on your performance while preserving every completed milestone.",
  },
];

const CAREER_CATEGORIES = [
  { group: "Data & Artificial Intelligence", roles: ["AI/ML Engineer", "Data Scientist", "Data Analyst"] },
  { group: "Software & Web Engineering", roles: ["Full Stack Developer", "Backend Developer", "Frontend Developer", "Mobile App Developer"] },
  { group: "Cloud, DevOps & Security", roles: ["Cybersecurity Analyst", "Cloud Engineer", "DevOps Engineer"] },
];

export default function LandingPage() {
  const { user } = useAuth();

  return (
    <div className="min-h-screen bg-[#101827] text-white">
      {/* Navigation Bar */}
      <header className="sticky top-0 z-30 bg-[#101827]/90 backdrop-blur-md border-b border-slate-800">
        <div className="max-w-7xl mx-auto px-6 py-4 flex items-center justify-between">
          <Link to="/">
            <SkillLensLogo size={36} />
          </Link>
          <nav className="hidden md:flex items-center gap-6 text-sm text-slate-300">
            <a href="#how-it-works" className="hover:text-white transition">How It Works</a>
            <a href="#features" className="hover:text-white transition">Features</a>
            <a href="#careers" className="hover:text-white transition">Career Paths</a>
            <a href="#why-skilllens" className="hover:text-white transition">Why SkillLens</a>
          </nav>
          <div className="flex items-center gap-3">
            {user ? (
              <Link
                to="/dashboard"
                className="inline-flex items-center gap-2 px-4 py-2 rounded-xl bg-[#3B82F6] hover:bg-blue-500 text-white text-sm font-semibold transition"
              >
                Open Dashboard
                <ArrowRight className="w-4 h-4" />
              </Link>
            ) : (
              <>
                <Link
                  to="/login"
                  className="text-sm font-medium text-slate-300 hover:text-white px-3 py-2 transition"
                >
                  Sign In
                </Link>
                <Link
                  to="/register"
                  className="inline-flex items-center gap-2 px-4 py-2 rounded-xl bg-[#3B82F6] hover:bg-blue-500 text-white text-sm font-semibold transition"
                >
                  Get Started
                  <ArrowRight className="w-4 h-4" />
                </Link>
              </>
            )}
          </div>
        </div>
      </header>

      {/* Hero Section */}
      <section className="max-w-6xl mx-auto px-6 pt-16 pb-20 text-center">
        <div className="inline-flex items-center gap-2 px-3.5 py-1.5 rounded-full bg-[#172338] border border-slate-700 text-xs text-slate-300 mb-6">
          <ShieldCheck className="w-4 h-4 text-[#22D3EE]" />
          <span>Know Your Skills. Discover Your Career. Build Your Future.</span>
        </div>

        <h1 className="text-4xl sm:text-5xl lg:text-6xl font-extrabold tracking-tight text-white leading-tight max-w-4xl mx-auto">
          Your Career. Your Skills.{" "}
          <span className="text-[#22D3EE]">Your AI-Powered Roadmap.</span>
        </h1>

        <p className="mt-6 text-base sm:text-lg text-slate-300 max-w-3xl mx-auto leading-relaxed">
          Most students guess which tech roles fit them and rely on generic course checklists.
          SkillLens analyzes your skills and career goals, identifies key skill gaps, and builds an adaptive learning
          roadmap fitted to your real weekly schedule.
        </p>

        <div className="mt-8 flex flex-wrap items-center justify-center gap-4">
          <Link
            to={user ? "/dashboard" : "/register"}
            className="inline-flex items-center gap-2 px-6 py-3.5 rounded-xl bg-[#3B82F6] hover:bg-blue-500 text-white font-semibold transition shadow-lg shadow-[#3B82F6]/20"
          >
            Get Started
            <ArrowRight className="w-4 h-4" />
          </Link>
          <a
            href="#features"
            className="inline-flex items-center gap-2 px-6 py-3.5 rounded-xl bg-[#172338] hover:bg-[#1E2D47] border border-slate-700 text-slate-100 font-semibold transition"
          >
            Explore Features
          </a>
        </div>

        {/* Core Pillars */}
        <div className="mt-14 grid grid-cols-1 sm:grid-cols-3 gap-4 max-w-4xl mx-auto text-left">
          {[
            { pillar: "1. DISCOVER", title: "AI Career Intelligence", desc: "Match your skills, interests, and education against 10 curated technology roles." },
            { pillar: "2. DEVELOP", title: "Personalised Skill Roadmaps", desc: "4, 8, or 12-week plans respecting your weekly study hours and skill gaps." },
            { pillar: "3. PROGRESS", title: "Measurable Improvement", desc: "Track task completion, learning streaks, and skill growth over time." },
          ].map((item) => (
            <div key={item.pillar} className="saas-card p-5">
              <div className="text-xs font-bold tracking-wider text-[#22D3EE]">{item.pillar}</div>
              <div className="font-semibold text-white mt-1.5">{item.title}</div>
              <p className="text-xs text-slate-400 mt-1.5 leading-relaxed">{item.desc}</p>
            </div>
          ))}
        </div>
      </section>

      {/* How It Works */}
      <section id="how-it-works" className="border-t border-slate-800/80 bg-[#0B111E]/50 py-16">
        <div className="max-w-6xl mx-auto px-6">
          <div className="text-center mb-10">
            <h2 className="text-2xl sm:text-3xl font-bold text-white">How SkillLens Works</h2>
            <p className="text-sm text-slate-400 mt-2">
              A structured journey from career uncertainty to verifiable readiness.
            </p>
          </div>
          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-5">
            {HOW_IT_WORKS.map((item) => (
              <div key={item.step} className="saas-card p-5">
                <div className="text-xs font-bold text-[#3B82F6]">STEP {item.step}</div>
                <h3 className="font-semibold text-white mt-2">{item.title}</h3>
                <p className="text-xs text-slate-400 mt-2 leading-relaxed">{item.desc}</p>
              </div>
            ))}
          </div>
        </div>
      </section>

      {/* Key Features */}
      <section id="features" className="max-w-6xl mx-auto px-6 py-16">
        <div className="text-center mb-10">
          <h2 className="text-2xl sm:text-3xl font-bold text-white">Key Platform Capabilities</h2>
          <p className="text-sm text-slate-400 mt-2">
            Built with transparent scoring formulas, structured AI outputs, and persistent tracking.
          </p>
        </div>
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-5">
          {KEY_FEATURES.map((f) => {
            const Icon = f.icon;
            return (
              <div key={f.title} className="saas-card saas-card-hover p-6">
                <div className="w-10 h-10 rounded-xl bg-[#3B82F6]/15 border border-[#3B82F6]/30 flex items-center justify-center text-[#22D3EE] mb-4">
                  <Icon className="w-5 h-5" />
                </div>
                <h3 className="font-semibold text-white text-base">{f.title}</h3>
                <p className="text-sm text-slate-400 mt-2 leading-relaxed">{f.desc}</p>
              </div>
            );
          })}
        </div>
      </section>

      {/* Career Categories */}
      <section id="careers" className="border-t border-slate-800/80 bg-[#0B111E]/50 py-16">
        <div className="max-w-6xl mx-auto px-6">
          <div className="text-center mb-10">
            <h2 className="text-2xl sm:text-3xl font-bold text-white">Supported Technology Career Paths</h2>
            <p className="text-sm text-slate-400 mt-2">
              10 curated career tracks with required skills, educational foundations, and tiered projects.
            </p>
          </div>
          <div className="grid grid-cols-1 md:grid-cols-3 gap-5">
            {CAREER_CATEGORIES.map((cat) => (
              <div key={cat.group} className="saas-card p-6">
                <div className="flex items-center gap-2 text-xs font-bold uppercase tracking-wider text-[#22D3EE] mb-3">
                  <Layers className="w-4 h-4" />
                  <span>{cat.group}</span>
                </div>
                <ul className="space-y-2.5">
                  {cat.roles.map((r) => (
                    <li key={r} className="flex items-center gap-2.5 text-sm text-slate-200">
                      <CheckCircle2 className="w-4 h-4 text-[#22C55E] shrink-0" />
                      <span>{r}</span>
                    </li>
                  ))}
                </ul>
              </div>
            ))}
          </div>
        </div>
      </section>

      {/* Why SkillLens */}
      <section id="why-skilllens" className="max-w-5xl mx-auto px-6 py-16">
        <div className="saas-card p-8 sm:p-10">
          <div className="flex items-center gap-2 text-xs font-bold uppercase tracking-wider text-[#22D3EE]">
            <FileSearch className="w-4 h-4" />
            <span>Why SkillLens</span>
          </div>
          <h2 className="text-2xl font-bold text-white mt-2">
            Transparent, Structured Career Intelligence — Never Guesswork
          </h2>
          <div className="grid grid-cols-1 md:grid-cols-2 gap-6 mt-6 text-sm text-slate-300">
            <div className="space-y-2">
              <div className="font-semibold text-white">Maps Skills Directly to Roles</div>
              <p className="text-slate-400 leading-relaxed">
                Combine your onboarding profile, resume projects, and GitHub repositories to uncover targeted skill gaps
                across 10 real-world technology tracks.
              </p>
            </div>
            <div className="space-y-2">
              <div className="font-semibold text-white">Adapts Without Erasing Progress</div>
              <p className="text-slate-400 leading-relaxed">
                As your skills grow and you analyze progress, the adaptive engine tunes upcoming pending tasks while keeping
                every completed milestone intact.
              </p>
            </div>
          </div>
        </div>
      </section>

      {/* Final CTA */}
      <section className="max-w-4xl mx-auto px-6 pb-20 text-center">
        <div className="saas-card p-10 border-[#3B82F6]/30">
          <h2 className="text-2xl sm:text-3xl font-bold text-white">
            Ready to Map Your Career with Confidence?
          </h2>
          <p className="text-sm text-slate-300 mt-3 max-w-xl mx-auto">
            Create your free student account, complete onboarding in minutes, and unlock your personalised roadmap.
          </p>
          <div className="mt-6">
            <Link
              to={user ? "/dashboard" : "/register"}
              className="inline-flex items-center gap-2 px-6 py-3.5 rounded-xl bg-[#3B82F6] hover:bg-blue-500 text-white font-semibold transition"
            >
              Start Your SkillLens Journey
              <ArrowRight className="w-4 h-4" />
            </Link>
          </div>
        </div>
      </section>

      {/* Footer */}
      <footer className="border-t border-slate-800 py-8 px-6">
        <div className="max-w-7xl mx-auto flex flex-col sm:flex-row items-center justify-between gap-4 text-xs text-slate-400">
          <div className="flex items-center gap-3">
            <SkillLensLogo size={26} compact />
            <span>· Know Your Skills. Discover Your Career. Build Your Future.</span>
          </div>
          <div className="flex items-center gap-5">
            <Link to="/login" className="hover:text-white">Sign In</Link>
            <Link to="/register" className="hover:text-white">Register</Link>
            <a href="#features" className="hover:text-white">Features</a>
          </div>
        </div>
      </footer>
    </div>
  );
}
