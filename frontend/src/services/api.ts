import axios from "axios";
import type {
  AssessmentGenerateResponse,
  AssessmentHistoryItem,
  AssessmentSubmitResponse,
  AuthResponse,
  CareerRecommendResponse,
  CareerRole,
  ChatMessageItem,
  ChatResponse,
  CombinedProfileAnalysisResponse,
  DashboardResponse,
  FreeResourceItem,
  GithubAnalyzeResponse,
  LearningRoadmap,
  MasterUserProfile,
  OnboardingAnalyzeResponse,
  OnboardingPersonalPayload,
  OnboardingPreferencesPayload,
  OnboardingStatusResponse,
  ProfileAnalysisListItem,
  ProfileResponse,
  ProgressAnalysisResponse,
  ProgressAnalyticsResponse,
  ProjectEvaluationResult,
  ResumeAnalyzeResponse,
  SimulatorResponse,
  SkillGapReport,
  StudentProfile,
  TaskStatus,
  UserProjectRecord,
  UserPublic,
} from "../types/api";

const API_BASE = (import.meta.env.VITE_API_BASE_URL || "").replace(/\/$/, "");
export const TOKEN_STORAGE_KEY = "skilllens_jwt_token";

export const apiClient = axios.create({
  baseURL: `${API_BASE}/api/v1`,
  timeout: 35000,
});

apiClient.interceptors.request.use((config) => {
  const token = localStorage.getItem(TOKEN_STORAGE_KEY);
  if (token) {
    config.headers.Authorization = `Bearer ${token}`;
  }
  return config;
});

apiClient.interceptors.response.use(
  (response) => response,
  (error) => {
    const status = error?.response?.status;
    if (status === 401 && localStorage.getItem(TOKEN_STORAGE_KEY)) {
      const path = window.location.pathname;
      if (path !== "/login" && path !== "/register" && path !== "/") {
        localStorage.removeItem(TOKEN_STORAGE_KEY);
        window.dispatchEvent(new Event("skilllens:unauthorized"));
      }
    }
    const detail = error?.response?.data?.detail;
    const message =
      typeof detail === "string"
        ? detail
        : Array.isArray(detail)
          ? detail.map((d: any) => d.msg).join("; ")
          : error?.message || "Request failed. Please try again.";
    return Promise.reject(new Error(message));
  }
);

export const api = {
  health: async () => (await apiClient.get("/health")).data,

  // Auth
  register: async (payload: { full_name: string; email: string; password: string }) =>
    (await apiClient.post<AuthResponse>("/auth/register", payload)).data,

  login: async (payload: { email: string; password: string }) =>
    (await apiClient.post<AuthResponse>("/auth/login", payload)).data,

  me: async () => (await apiClient.get<UserPublic>("/auth/me")).data,

  // Profile & External Integrations
  getProfile: async () => (await apiClient.get<ProfileResponse>("/profile")).data,

  updateProfile: async (payload: Partial<StudentProfile>) =>
    (await apiClient.put<ProfileResponse>("/profile", payload)).data,

  uploadResume: async (file: File, applyToProfile = false) => {
    const fd = new FormData();
    fd.append("file", file);
    fd.append("apply_to_profile", String(applyToProfile));
    return (
      await apiClient.post<ResumeAnalyzeResponse>("/profile/resume", fd, {
        headers: { "Content-Type": "multipart/form-data" },
      })
    ).data;
  },

  analyzeGithub: async (githubUrl: string) =>
    (
      await apiClient.post<GithubAnalyzeResponse>("/profile/github", {
        github_url: githubUrl,
      })
    ).data,

  analyzeCombinedProfile: async (resume: File, githubUrl: string, applyToProfile = true) => {
    const fd = new FormData();
    fd.append("resume", resume);
    fd.append("github_url", githubUrl);
    fd.append("apply_to_profile", String(applyToProfile));
    return (
      await apiClient.post<CombinedProfileAnalysisResponse>("/profile/analyze", fd, {
        headers: { "Content-Type": "multipart/form-data" },
        timeout: 90000,
      })
    ).data;
  },

  getProfileAnalyses: async () =>
    (await apiClient.get<ProfileAnalysisListItem[]>("/profile/analyses")).data,

  getProfileAnalysisDetail: async (analysisId: string) =>
    (
      await apiClient.get<CombinedProfileAnalysisResponse>(
        `/profile/analyses/${encodeURIComponent(analysisId)}`
      )
    ).data,

  downloadProfileAnalysisPdf: async (analysisId: string) =>
    (
      await apiClient.get<Blob>(`/profile/analyses/${encodeURIComponent(analysisId)}/pdf`, {
        responseType: "blob",
        timeout: 30000,
      })
    ).data,

  // Career Intelligence
  getCareerRoles: async () =>
    (await apiClient.get<{ count: number; roles: CareerRole[] }>("/career/roles")).data,

  recommendCareers: async () =>
    (await apiClient.post<CareerRecommendResponse>("/career/recommend")).data,

  getSavedRecommendations: async () =>
    (await apiClient.get<CareerRecommendResponse>("/career/recommendations")).data,

  // Skill Gap Analysis
  analyzeSkillGaps: async (roleId?: string) =>
    (
      await apiClient.post<SkillGapReport>("/skills/analyze", {
        role_id: roleId || undefined,
      })
    ).data,

  // Roadmap
  getRoadmap: async () =>
    (await apiClient.get<{ exists: boolean; roadmap: LearningRoadmap | null }>("/roadmap")).data,

  generateRoadmap: async (
    roleId: string,
    weeklyHours: number,
    durationWeeks: 4 | 8 | 12
  ) =>
    (
      await apiClient.post<LearningRoadmap>("/roadmap/generate", {
        role_id: roleId,
        weekly_hours: weeklyHours,
        duration_weeks: durationWeeks,
      })
    ).data,

  updateTaskStatus: async (taskId: string, status: TaskStatus, hoursSpent?: number) =>
    (
      await apiClient.put(`/roadmap/task/${encodeURIComponent(taskId)}`, {
        status,
        hours_spent: hoursSpent,
      })
    ).data,

  // Projects
  getProjects: async () =>
    (
      await apiClient.get<{
        recommended_projects: UserProjectRecord[];
        evaluated_repositories: ProjectEvaluationResult[];
      }>("/projects")
    ).data,

  recommendProjects: async (roleId?: string, difficulty?: string) =>
    (
      await apiClient.post<{
        role_id: string;
        role_name: string;
        ai_mode: string;
        ai_note?: string | null;
        projects: UserProjectRecord[];
        free_resources: FreeResourceItem[];
      }>("/projects/recommend", {
        role_id: roleId || undefined,
        difficulty: difficulty || undefined,
      })
    ).data,

  updateProjectStatus: async (
    projectId: string,
    status: "recommended" | "in_progress" | "completed",
    githubRepoUrl?: string
  ) =>
    (
      await apiClient.put<UserProjectRecord>(
        `/projects/${encodeURIComponent(projectId)}/status`,
        { status, github_repo_url: githubRepoUrl }
      )
    ).data,

  evaluateRepository: async (repoUrl: string, targetRoleId: string, addToPortfolio = true) =>
    (
      await apiClient.post<ProjectEvaluationResult>("/projects/evaluate", {
        repo_url: repoUrl,
        target_role_id: targetRoleId,
        add_to_portfolio: addToPortfolio,
      })
    ).data,

  // Progress & Dashboard & Simulator
  getProgressAnalytics: async () =>
    (await apiClient.get<ProgressAnalyticsResponse>("/progress/analytics")).data,

  analyzeProgress: async () =>
    (await apiClient.post<ProgressAnalysisResponse>("/progress/analyze")).data,

  getDashboard: async () =>
    (await apiClient.get<DashboardResponse>("/dashboard")).data,

  runSimulator: async (
    roleId: string,
    simulatedSkills: { skill: string; target_proficiency: number }[]
  ) =>
    (
      await apiClient.post<SimulatorResponse>("/simulator", {
        role_id: roleId,
        simulated_skills: simulatedSkills,
      })
    ).data,

  // Mandatory Onboarding & Master Profile
  getOnboardingStatus: async () =>
    (await apiClient.get<OnboardingStatusResponse>("/onboarding/status")).data,

  getMasterProfile: async () =>
    (await apiClient.get<MasterUserProfile>("/onboarding/master-profile")).data,

  saveOnboardingPersonal: async (payload: OnboardingPersonalPayload) =>
    (await apiClient.post<OnboardingStatusResponse>("/onboarding/personal", payload)).data,

  uploadOnboardingResume: async (file: File) => {
    const fd = new FormData();
    fd.append("file", file);
    return (
      await apiClient.post<OnboardingStatusResponse>("/onboarding/resume", fd, {
        headers: { "Content-Type": "multipart/form-data" },
        timeout: 45000,
      })
    ).data;
  },

  connectOnboardingGithub: async (githubUrl: string) =>
    (
      await apiClient.post<OnboardingStatusResponse>(
        "/onboarding/github",
        { github_url: githubUrl },
        { timeout: 45000 }
      )
    ).data,

  saveOnboardingPreferences: async (payload: OnboardingPreferencesPayload) =>
    (await apiClient.post<OnboardingStatusResponse>("/onboarding/preferences", payload)).data,

  runOnboardingMasterAnalysis: async (regenerate = false) =>
    (
      await apiClient.post<OnboardingAnalyzeResponse>(
        `/onboarding/analyze?regenerate=${String(regenerate)}`,
        {},
        { timeout: 90000 }
      )
    ).data,

  // Adaptive Skill Assessment
  generateAssessment: async (payload?: {
    target_role_id?: string;
    focus_skills?: string[];
    num_questions?: number;
    timer_minutes?: number;
    previous_assessment_id?: string;
  }) =>
    (
      await apiClient.post<AssessmentGenerateResponse>("/assessment/generate", payload || {}, {
        timeout: 45000,
      })
    ).data,

  submitAssessment: async (payload: {
    assessment_id: string;
    answers: { question_id: string; answer: string }[];
    time_taken_seconds?: number;
  }) =>
    (await apiClient.post<AssessmentSubmitResponse>("/assessment/submit", payload)).data,

  getAssessmentHistory: async () =>
    (await apiClient.get<AssessmentHistoryItem[]>("/assessment/history")).data,

  // AI Career Chatbot
  getChatHistory: async () =>
    (await apiClient.get<ChatMessageItem[]>("/chat/history")).data,

  sendChatMessage: async (message: string) =>
    (
      await apiClient.post<ChatResponse>("/chat", { message }, { timeout: 45000 })
    ).data,
};
