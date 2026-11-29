import React, { useState } from "react";
import { Link, NavLink, Outlet, useNavigate } from "react-router-dom";
import {
  Activity,
  Bot,
  CheckSquare,
  ChevronLeft,
  ChevronRight,
  Compass,
  FolderGit2,
  Gauge,
  Lock,
  LogOut,
  Map,
  Menu,
  Settings,
  SlidersHorizontal,
  Target,
  UploadCloud,
  UserCheck,
  X,
} from "lucide-react";
import { SkillLensLogo } from "../components/SkillLensLogo";
import { ConfirmDialog } from "../components/UIPrimitives";
import { useAuth } from "../context/AuthContext";

const NAV_ITEMS = [
  { to: "/dashboard", label: "Dashboard", icon: Gauge },
  { to: "/onboarding", label: "Onboarding Wizard", icon: UserCheck },
  { to: "/assessment", label: "Skill Assessment", icon: CheckSquare },
  { to: "/careers", label: "Career Intelligence", icon: Compass },
  { to: "/skill-gap", label: "Skill Gap Analyzer", icon: Target },
  { to: "/roadmap", label: "Learning Roadmap", icon: Map },
  { to: "/projects", label: "Projects & GitHub", icon: FolderGit2 },
  { to: "/chatbot", label: "AI Career Coach", icon: Bot },
  { to: "/progress", label: "Progress Analytics", icon: Activity },
  { to: "/analyze", label: "Resume & GitHub Analyzer", icon: UploadCloud },
  { to: "/simulator", label: "What-If Simulator", icon: SlidersHorizontal },
  { to: "/settings", label: "Profile Settings", icon: Settings },
];

export default function DashboardLayout() {
  const { user, logout } = useAuth();
  const navigate = useNavigate();
  const [collapsed, setCollapsed] = useState(false);
  const [mobileOpen, setMobileOpen] = useState(false);
  const [confirmLogout, setConfirmLogout] = useState(false);

  const handleLogout = () => {
    setConfirmLogout(false);
    logout();
    navigate("/login");
  };

  const renderNav = (isCollapsed: boolean) => (
    <div className="flex flex-col h-full bg-[#0D1424] border-r border-slate-800/80">
      <div className="flex items-center justify-between px-4 py-4 border-b border-slate-800/80">
        <Link to="/" onClick={() => setMobileOpen(false)}>
          <SkillLensLogo size={34} showText={!isCollapsed} compact />
        </Link>
        <button
          type="button"
          onClick={() => setCollapsed((c) => !c)}
          className="hidden lg:inline-flex p-1.5 rounded-lg text-slate-400 hover:text-white hover:bg-slate-800"
          aria-label={isCollapsed ? "Expand sidebar" : "Collapse sidebar"}
          title={isCollapsed ? "Expand sidebar" : "Collapse sidebar"}
        >
          {isCollapsed ? <ChevronRight className="w-4 h-4" /> : <ChevronLeft className="w-4 h-4" />}
        </button>
      </div>

      <nav className="flex-1 overflow-y-auto px-2.5 py-4 space-y-1">
        {!user?.profile_completed && !isCollapsed && (
          <div className="mx-1 mb-3 p-3 rounded-xl bg-amber-500/10 border border-amber-500/30 text-[11px] text-amber-200 space-y-1">
            <div className="font-semibold flex items-center gap-1.5 text-amber-300">
              <Lock className="w-3.5 h-3.5" /> Mandatory Setup
            </div>
            <div>Complete Onboarding & Master Profile to unlock all modules.</div>
          </div>
        )}
        {NAV_ITEMS.map((item) => {
          const Icon = item.icon;
          const locked = !user?.profile_completed && item.to !== "/onboarding";
          return (
            <NavLink
              key={item.to}
              to={locked ? "/onboarding" : item.to}
              onClick={() => setMobileOpen(false)}
              title={isCollapsed ? item.label : locked ? "Complete Onboarding first" : undefined}
              className={({ isActive }) =>
                `flex items-center ${isCollapsed ? "justify-center px-2" : "justify-between px-3"} py-2.5 rounded-xl text-sm font-medium transition-colors ${
                  locked
                    ? "text-slate-600 cursor-not-allowed opacity-70"
                    : isActive
                    ? "bg-[#3B82F6]/20 text-white border border-[#3B82F6]/40"
                    : "text-slate-400 hover:text-slate-100 hover:bg-[#172338] border border-transparent"
                }`
              }
            >
              <span className="flex items-center gap-3 min-w-0">
                <Icon className="w-4 h-4 shrink-0 text-[#22D3EE]" />
                {!isCollapsed && <span className="truncate">{item.label}</span>}
              </span>
              {!isCollapsed && locked && <Lock className="w-3.5 h-3.5 shrink-0 text-slate-600" />}
            </NavLink>
          );
        })}
      </nav>

      <div className="p-3 border-t border-slate-800/80 space-y-2">
        {!isCollapsed && user && (
          <div className="px-2.5 py-2 rounded-xl bg-[#172338] border border-slate-700/60">
            <div className="text-xs font-semibold text-white truncate">{user.full_name}</div>
            <div className="text-[11px] text-slate-400 truncate">{user.email}</div>
          </div>
        )}
        <button
          type="button"
          onClick={() => setConfirmLogout(true)}
          title="Log out"
          className={`w-full flex items-center ${
            isCollapsed ? "justify-center px-2" : "gap-2.5 px-3"
          } py-2 rounded-xl text-xs font-semibold text-slate-300 hover:text-rose-300 hover:bg-rose-500/10 border border-slate-800 transition`}
        >
          <LogOut className="w-4 h-4 shrink-0" />
          {!isCollapsed && <span>Sign Out</span>}
        </button>
      </div>
    </div>
  );

  return (
    <div className="min-h-screen bg-[#101827] text-white flex">
      {/* Collapsible Desktop Sidebar */}
      <aside
        className={`hidden lg:block shrink-0 sticky top-0 h-screen transition-all duration-200 ${
          collapsed ? "w-20" : "w-64"
        }`}
      >
        {renderNav(collapsed)}
      </aside>

      {/* Mobile Drawer */}
      {mobileOpen && (
        <div className="fixed inset-0 z-50 lg:hidden flex">
          <div
            className="fixed inset-0 bg-black/70 backdrop-blur-sm"
            onClick={() => setMobileOpen(false)}
          />
          <div className="relative w-64 max-w-[82vw] h-full z-10">{renderNav(false)}</div>
        </div>
      )}

      {/* Main Content */}
      <div className="flex-1 flex flex-col min-w-0">
        <header className="lg:hidden flex items-center justify-between px-4 py-3 border-b border-slate-800 bg-[#0D1424] sticky top-0 z-30">
          <Link to="/dashboard">
            <SkillLensLogo size={30} compact />
          </Link>
          <button
            onClick={() => setMobileOpen((v) => !v)}
            className="p-2 rounded-lg bg-[#172338] text-slate-200"
            aria-label="Toggle navigation menu"
          >
            {mobileOpen ? <X className="w-5 h-5" /> : <Menu className="w-5 h-5" />}
          </button>
        </header>

        <main className="flex-1 px-4 sm:px-6 lg:px-8 py-6 max-w-7xl w-full mx-auto">
          <Outlet />
        </main>
      </div>

      <ConfirmDialog
        open={confirmLogout}
        title="Sign Out of SkillLens?"
        description="Your progress, assessments, and roadmaps are safely saved in the database. You can sign back in anytime."
        confirmLabel="Sign Out"
        danger
        onConfirm={handleLogout}
        onCancel={() => setConfirmLogout(false)}
      />
    </div>
  );
}
