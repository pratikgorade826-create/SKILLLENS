import React from "react";
import { BrowserRouter, Navigate, Route, Routes } from "react-router-dom";
import { AuthProvider, useAuth } from "./context/AuthContext";
import { ToastProvider } from "./context/ToastContext";
import { LoadingState } from "./components/UIPrimitives";
import DashboardLayout from "./layouts/DashboardLayout";
import LandingPage from "./pages/LandingPage";
import LoginPage from "./pages/LoginPage";
import RegisterPage from "./pages/RegisterPage";
import OnboardingPage from "./pages/OnboardingPage";
import DashboardPage from "./pages/DashboardPage";
import AssessmentPage from "./pages/AssessmentPage";
import CareersPage from "./pages/CareersPage";
import SkillGapPage from "./pages/SkillGapPage";
import RoadmapPage from "./pages/RoadmapPage";
import ProjectsPage from "./pages/ProjectsPage";
import ChatbotPage from "./pages/ChatbotPage";
import ProgressPage from "./pages/ProgressPage";
import AnalyzePage from "./pages/AnalyzePage";
import SimulatorPage from "./pages/SimulatorPage";
import SettingsPage from "./pages/SettingsPage";

function ProtectedRoute({ children }: { children: React.ReactNode }) {
  const { user, loading } = useAuth();
  if (loading) {
    return (
      <div className="min-h-screen bg-[#101827] flex items-center justify-center p-6">
        <LoadingState label="Restoring your SkillLens session..." />
      </div>
    );
  }
  if (!user) {
    return <Navigate to="/login" replace />;
  }
  return <>{children}</>;
}

function RequireOnboarding({ children }: { children: React.ReactNode }) {
  const { user } = useAuth();
  if (user && !user.profile_completed) {
    return <Navigate to="/onboarding" replace />;
  }
  return <>{children}</>;
}

export default function App() {
  return (
    <AuthProvider>
      <ToastProvider>
        <BrowserRouter>
          <Routes>
            <Route path="/" element={<LandingPage />} />
            <Route path="/login" element={<LoginPage />} />
            <Route path="/register" element={<RegisterPage />} />
            <Route
              element={
                <ProtectedRoute>
                  <DashboardLayout />
                </ProtectedRoute>
              }
            >
              <Route path="/onboarding" element={<OnboardingPage />} />
              <Route
                path="/dashboard"
                element={
                  <RequireOnboarding>
                    <DashboardPage />
                  </RequireOnboarding>
                }
              />
              <Route
                path="/assessment"
                element={
                  <RequireOnboarding>
                    <AssessmentPage />
                  </RequireOnboarding>
                }
              />
              <Route
                path="/careers"
                element={
                  <RequireOnboarding>
                    <CareersPage />
                  </RequireOnboarding>
                }
              />
              <Route
                path="/skill-gap"
                element={
                  <RequireOnboarding>
                    <SkillGapPage />
                  </RequireOnboarding>
                }
              />
              <Route
                path="/roadmap"
                element={
                  <RequireOnboarding>
                    <RoadmapPage />
                  </RequireOnboarding>
                }
              />
              <Route
                path="/projects"
                element={
                  <RequireOnboarding>
                    <ProjectsPage />
                  </RequireOnboarding>
                }
              />
              <Route
                path="/chatbot"
                element={
                  <RequireOnboarding>
                    <ChatbotPage />
                  </RequireOnboarding>
                }
              />
              <Route
                path="/progress"
                element={
                  <RequireOnboarding>
                    <ProgressPage />
                  </RequireOnboarding>
                }
              />
              <Route
                path="/analyze"
                element={
                  <RequireOnboarding>
                    <AnalyzePage />
                  </RequireOnboarding>
                }
              />
              <Route
                path="/simulator"
                element={
                  <RequireOnboarding>
                    <SimulatorPage />
                  </RequireOnboarding>
                }
              />
              <Route
                path="/settings"
                element={
                  <RequireOnboarding>
                    <SettingsPage />
                  </RequireOnboarding>
                }
              />
            </Route>
            <Route path="*" element={<Navigate to="/" replace />} />
          </Routes>
        </BrowserRouter>
      </ToastProvider>
    </AuthProvider>
  );
}
