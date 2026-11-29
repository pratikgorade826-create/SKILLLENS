export type EvidenceCategory =
  | "Self-reported"
  | "Resume evidence"
  | "Project evidence"
  | "Assessment verified";

export type VerificationStatus =
  | "unverified"
  | "resume_claimed"
  | "project_supported"
  | "assessment_verified";

export type SkillClassification = "Strong" | "Developing" | "Beginner" | "Not Assessed";
export type PriorityLevel = "Critical" | "High" | "Medium" | "Low";
export type ExperienceLevel = "Beginner" | "Intermediate" | "Advanced";
export type TaskStatus = "pending" | "in_progress" | "completed";
export type LearningStyle =
  | "Hands-on Projects"
  | "Structured Courses"
  | "Documentation & Reading"
  | "Mixed";

export interface UserPublic {
  user_id: string;
  full_name: string;
  email: string;
  profile_completed: boolean;
  has_master_profile: boolean;
  master_profile_version: number;
  profile_completion_pct: number;
  created_at: string;
}

export interface AuthResponse {
  access_token: string;
  token_type: string;
  user: UserPublic;
}

export interface TechnicalSkillInput {
  name: string;
  category: "Language" | "Framework" | "Database" | "Tool" | "Concept";
  proficiency: number;
}

export interface StudentProjectEntry {
  title: string;
  description: string;
  technologies: string[];
  link?: string | null;
}

export interface InternshipEntry {
  role: string;
  organization: string;
  duration: string;
  highlights: string;
}

export interface StudentProfile {
  user_id: string;
  full_name: string;
  email: string;
  age?: number | null;
  degree: string;
  branch: string;
  college: string;
  academic_year: string;
  graduation_year?: number | null;
  programming_languages: string[];
  frameworks: string[];
  databases: string[];
  tools: string[];
  technical_skills: TechnicalSkillInput[];
  interests: string[];
  experience_level: ExperienceLevel;
  projects: StudentProjectEntry[];
  internships: InternshipEntry[];
  preferred_roles: string[];
  target_role_id?: string | null;
  weekly_learning_hours: number;
  target_duration_weeks: 4 | 8 | 12;
  preferred_learning_style: LearningStyle;
  github_url?: string | null;
  resume_filename?: string | null;
  resume_extracted_text_preview?: string | null;
  onboarding_completed: boolean;
  profile_completion_pct: number;
  created_at: string;
  updated_at: string;
}

export interface ProfileAnalysisAI {
  summary: string;
  strengths: string[];
  focus_areas: string[];
  recommended_assessment_skills: string[];
}

export interface ProfileResponse {
  profile: StudentProfile;
  analysis?: ProfileAnalysisAI | null;
}

export interface SkillEvidenceItem {
  source: EvidenceCategory;
  description: string;
  strength: "weak" | "moderate" | "strong";
  confidence_contribution: number;
  timestamp: string;
}

export interface SkillRecord {
  name: string;
  normalized_name: string;
  proficiency: number;
  claimed_proficiency?: number | null;
  demonstrated_proficiency?: number | null;
  confidence: number;
  evidence_sources: EvidenceCategory[];
  evidence_items: SkillEvidenceItem[];
  verification_status: VerificationStatus;
  assessment_score?: number | null;
  project_evidence_score?: number | null;
  verified_evidence_score?: number | null;
  last_updated: string;
}

export interface SkillProfileResponse {
  user_id: string;
  skills: SkillRecord[];
  summary: {
    total_skills: number;
    assessment_verified: number;
    project_supported: number;
    resume_claimed: number;
    unverified_self_reported: number;
    average_confidence: number;
  };
  updated_at: string;
}

export interface ResumeExtractionAI {
  education: string[];
  programming_languages: string[];
  frameworks_and_tools: string[];
  projects: {
    name: string;
    description: string;
    technologies: string[];
    achievements: string[];
  }[];
  internships_and_experience: {
    role: string;
    organization: string;
    duration: string;
    highlights: string[];
  }[];
  skills: {
    name: string;
    category: string;
    proficiency_estimate: number;
    evidence_description: string;
    evidence_strength: "weak" | "moderate" | "strong";
  }[];
  summary: string;
}

export interface ResumeAnalyzeResponse {
  user_id: string;
  filename: string;
  char_count: number;
  applied_to_profile: boolean;
  ai_mode: "gemini" | "demo_fallback";
  ai_note?: string | null;
  disclaimer: string;
  extraction: ResumeExtractionAI;
  skills_updated: SkillRecord[];
}

export interface GithubRepoSummary {
  name: string;
  full_name: string;
  html_url: string;
  description?: string | null;
  language?: string | null;
  languages_used: string[];
  stars: number;
  forks: number;
  topics: string[];
  has_readme: boolean;
  readme_excerpt: string;
}

export interface GithubAnalyzeResponse {
  user_id: string;
  github_username: string;
  profile_url: string;
  public_repos_count: number;
  followers: number;
  scope_disclaimer: string;
  ai_mode: "gemini" | "demo_fallback";
  ai_note?: string | null;
  repos_analyzed: GithubRepoSummary[];
  demonstrated_technologies: string[];
  skill_repo_links: {
    skill: string;
    supporting_repos: string[];
    evidence_note: string;
  }[];
  resume_connections: string[];
  skills_updated: SkillRecord[];
}

export interface CareerRole {
  role_id: string;
  role_name: string;
  category: string;
  role_description: string;
  expected_beginner_proficiency: string;
  educational_foundations: string[];
  tools_and_technologies: string[];
  required_skills: {
    name: string;
    required_proficiency: number;
    importance: "critical" | "high" | "medium" | "low";
    weight: number;
    why_it_matters: string;
  }[];
  preferred_skills: {
    name: string;
    required_proficiency: number;
    importance: "critical" | "high" | "medium" | "low";
    weight: number;
    why_it_matters: string;
  }[];
  beginner_projects: RoleProjectTierItem[];
  intermediate_projects: RoleProjectTierItem[];
  advanced_projects: RoleProjectTierItem[];
  learning_resources: {
    skill: string;
    title: string;
    provider: string;
    url: string;
    search_query: string;
    resource_type: string;
  }[];
}

export interface RoleProjectTierItem {
  title: string;
  description: string;
  difficulty: "Beginner" | "Intermediate" | "Advanced";
  technologies: string[];
  required_skills: string[];
  learning_outcomes: string[];
  implementation_milestones: string[];
}

export interface CareerRecommendationItem {
  role_id: string;
  role_name: string;
  category: string;
  role_description: string;
  compatibility_score: number;
  readiness_score: number;
  score_breakdown: {
    skill_alignment: number;
    interest_alignment: number;
    education_experience_alignment: number;
    preference_alignment: number;
  };
  why_recommended: string[];
  existing_strengths: string[];
  required_skills: string[];
  missing_skills: string[];
  next_recommended_action: string;
}

export interface CareerRecommendResponse {
  user_id: string;
  ai_mode: "gemini" | "demo_fallback";
  ai_note?: string | null;
  compatibility_disclaimer: string;
  recommendations: CareerRecommendationItem[];
  generated_at: string;
}

export interface SkillGapItem {
  skill: string;
  claimed_proficiency?: number | null;
  demonstrated_proficiency?: number | null;
  current_proficiency: number;
  required_proficiency: number;
  gap: number;
  importance: "critical" | "high" | "medium" | "low";
  evidence_source: string[];
  evidence_breakdown: {
    assessment_score?: number | null;
    practical_project_score?: number | null;
    verified_evidence_score?: number | null;
    available_sources: string[];
    unavailable_sources: string[];
    coverage_label: string;
  };
  confidence_score?: number | null;
  classification: SkillClassification;
  verification_status: VerificationStatus;
  priority: PriorityLevel;
  recommended_improvement: string;
  why_it_matters: string;
}

export interface SkillGapReport {
  user_id: string;
  role_id: string;
  role_name: string;
  readiness_score: number;
  assessed_skills_count: number;
  unassessed_skills_count: number;
  ai_mode: "gemini" | "demo_fallback";
  ai_note?: string | null;
  items: SkillGapItem[];
  missing_skills: string[];
  unassessed_skills: string[];
  strengths: string[];
  recommended_priorities: string[];
  explanation: {
    executive_summary: string;
    strengths_summary: string[];
    top_priorities_rationale: string[];
  };
  generated_at: string;
}

export interface RoadmapTaskItem {
  task_id: string;
  title: string;
  description: string;
  skill: string;
  task_type: "study" | "practice" | "project" | "assessment";
  estimated_hours: number;
  status: TaskStatus;
  hours_logged: number;
  adaptive_tag?: string | null;
  completed_at?: string | null;
}

export interface RoadmapWeek {
  week_number: number;
  phase: "Foundation" | "Applied Practice" | "Portfolio & Mastery";
  learning_focus: string;
  learning_objectives: string[];
  skills_to_develop: string[];
  tasks: RoadmapTaskItem[];
  estimated_hours: number;
  resources: {
    title: string;
    provider: string;
    url?: string | null;
    suggested_search_term: string;
    resource_type: string;
  }[];
  practical_exercises: string[];
  projects: string[];
  milestone: string;
}

export interface LearningRoadmap {
  roadmap_id: string;
  user_id: string;
  role_id: string;
  role_name: string;
  weekly_hours: number;
  duration_weeks: number;
  ai_mode: "gemini" | "demo_fallback";
  ai_note?: string | null;
  roadmap_summary: string;
  weeks: RoadmapWeek[];
  adaptive_notes: string[];
  generated_at: string;
  updated_at: string;
}

export interface UserProjectRecord {
  project_id: string;
  user_id: string;
  role_id: string;
  title: string;
  description: string;
  difficulty: "Beginner" | "Intermediate" | "Advanced";
  technologies: string[];
  required_skills: string[];
  learning_outcomes: string[];
  implementation_milestones: string[];
  status: "recommended" | "in_progress" | "completed";
  why_recommended: string;
  github_repo_url?: string | null;
  created_at: string;
  updated_at: string;
}

export interface ProjectEvaluationResult {
  project_id: string;
  user_id: string;
  repo_url: string;
  repo_name: string;
  target_role_id: string;
  overall_score: number;
  rubric_weights: Record<string, number>;
  evaluation: {
    rubric_scores: {
      technical_implementation: number;
      code_organization: number;
      problem_solving: number;
      documentation: number;
      practical_relevance: number;
    };
    category_feedback: Record<string, string>;
    strengths: string[];
    weaknesses: string[];
    missing_components: string[];
    actionable_improvements: string[];
    skills_demonstrated: string[];
  };
  execution_disclaimer: string;
  ai_mode: "gemini" | "demo_fallback";
  ai_note?: string | null;
  added_to_portfolio: boolean;
  evaluated_at: string;
}

export interface ProgressEvent {
  event_id: string;
  user_id: string;
  event_type: string;
  reason: string;
  previous_readiness: number;
  new_readiness: number;
  delta: number;
  hours_logged: number;
  skills_affected: string[];
  activity_date: string;
  timestamp: string;
}

export interface ProgressAnalyticsResponse {
  user_id: string;
  overall_completion_pct: number;
  completed_tasks: number;
  in_progress_tasks: number;
  pending_tasks: number;
  total_tasks: number;
  milestones_completed: number;
  total_milestones: number;
  total_learning_hours: number;
  learning_streak_days: number;
  weekly_learning_hours: {
    week: string;
    focus: string;
    planned_hours: number;
    logged_hours: number;
    completed_tasks: number;
    total_tasks: number;
  }[];
  assessment_score_history: {
    date: string;
    score: number;
    role: string;
    skills: string;
  }[];
  skill_improvement_summary: {
    skill: string;
    proficiency: number;
    claimed_proficiency?: number | null;
    demonstrated_proficiency?: number | null;
    confidence: number;
    status: VerificationStatus;
  }[];
  recent_events: ProgressEvent[];
}

export interface DashboardResponse {
  user: UserPublic;
  profile: StudentProfile;
  profile_completion_pct: number;
  is_new_user_state: boolean;
  master_profile?: MasterUserProfile | null;
  target_role?: CareerRole | null;
  readiness_score?: number | null;
  top_career_recommendation?: CareerRecommendationItem | null;
  skill_proficiency_overview: SkillRecord[];
  roadmap_summary?: {
    roadmap_id: string;
    role_name: string;
    duration_weeks: number;
    weekly_hours: number;
    completion_pct: number;
  } | null;
  weekly_learning_progress: {
    week: string;
    focus: string;
    planned_hours: number;
    logged_hours: number;
    completed_tasks: number;
    total_tasks: number;
  }[];
  completed_tasks: number;
  pending_tasks: number;
  recommended_next_action: {
    title: string;
    description: string;
    route: string;
  };
  recent_achievements: ProgressEvent[];
  assessment_history: AssessmentHistoryItem[];
}

export interface FreeResourceItem {
  skill: string;
  title: string;
  provider: string;
  url?: string | null;
  suggested_search_term: string;
  resource_type: string;
  why_helpful: string;
}

export interface ProgressAnalysisResponse {
  user_id: string;
  ai_mode: "gemini" | "demo_fallback";
  ai_note?: string | null;
  analysis: {
    progress_summary: string;
    momentum_status: "Strong Momentum" | "Steady Pace" | "Needs Boost" | "Getting Started";
    strengths_observed: string[];
    roadmap_adjustments_made: string[];
    next_week_focus: string;
  };
  roadmap_updated: boolean;
  adjusted_tasks_count: number;
  generated_at: string;
}

export interface SimulatorResponse {
  user_id: string;
  role_id: string;
  role_name: string;
  current_readiness: number;
  projected_readiness: number;
  readiness_delta: number;
  current_compatibility: number;
  projected_compatibility: number;
  compatibility_delta: number;
  skills_added: string[];
  skills_improved: string[];
  skill_comparison: {
    skill: string;
    current_proficiency: number;
    projected_proficiency: number;
    required_proficiency: number;
    status: "added" | "improved" | "unchanged";
  }[];
  disclaimer: string;
}

export type CombinedSkillCategory =
  | "Programming Languages"
  | "Frontend Development"
  | "Backend Development"
  | "Databases"
  | "AI and Machine Learning"
  | "Cloud and DevOps"
  | "Developer Tools"
  | "Other Technical Skills";

export interface CombinedEducationItem {
  degree: string;
  institution: string;
  duration_or_year: string;
  details: string;
  evidence_source: "Resume" | "GitHub" | "Both";
}

export interface CombinedSkillItem {
  skill_name: string;
  category: CombinedSkillCategory;
  evidence_source: "Resume" | "GitHub" | "Both";
  evidence_description: string;
  confidence_level: "High" | "Medium" | "Low" | "Limited Evidence";
}

export interface CombinedExperienceItem {
  title: string;
  organization: string;
  duration: string;
  entry_type:
    | "Internship"
    | "Work Experience"
    | "Certification"
    | "Achievement"
    | "Hackathon"
    | "Leadership"
    | "Extracurricular"
    | "Other";
  highlights: string[];
  evidence_source: "Resume" | "GitHub" | "Both";
}

export interface CombinedProjectItem {
  project_name: string;
  project_objective: string;
  technologies_used: string[];
  problem_solved: string;
  features_identified: string[];
  github_url?: string | null;
  project_strengths: string[];
  possible_improvements: string[];
  activity_status: "Completed" | "Active" | "Inactive" | "Resume Only" | "Empty/Inaccessible";
  evidence_source: "Resume" | "GitHub" | "Both";
}

export interface CombinedSkillGapItem {
  area: string;
  gap_type: "Missing Evidence" | "Limited Project Experience" | "Needs Improvement" | "Missing Technology";
  description: string;
  suggestion: string;
}

export interface CombinedCareerRecItem {
  role_name: string;
  why_it_matches: string;
  supporting_evidence: string[];
  required_additional_skills: string[];
  learning_path: string[];
}

export interface ResumeGithubComparison {
  verified_skills: string[];
  resume_only_skills: string[];
  github_only_skills: string[];
  project_differences: string[];
  items_to_verify: string[];
}

export interface OverallProfileAssessment {
  experience_level: "Beginner" | "Intermediate" | "Advanced";
  strongest_area: string;
  best_project: string;
  improvement_area: string;
  summary: string;
}

export interface CombinedProfileAnalysisAI {
  professional_summary: string;
  education: CombinedEducationItem[];
  technical_skills: CombinedSkillItem[];
  experience: CombinedExperienceItem[];
  projects: CombinedProjectItem[];
  strengths: string[];
  skill_gaps: CombinedSkillGapItem[];
  career_recommendations: CombinedCareerRecItem[];
  resume_github_comparison: ResumeGithubComparison;
  overall_assessment: OverallProfileAssessment;
  evidence_limitations: string[];
}

export interface GithubRepoDetailed {
  name: string;
  full_name: string;
  html_url: string;
  description?: string | null;
  language?: string | null;
  languages_used: string[];
  detected_frameworks: string[];
  stars: number;
  forks: number;
  topics: string[];
  has_readme: boolean;
  readme_excerpt: string;
  contributors_count?: number | null;
  recent_commits_count?: number | null;
  last_pushed_at?: string | null;
  is_pinned: boolean;
  is_empty: boolean;
  activity_status: "Completed" | "Active" | "Inactive" | "Empty/Inaccessible";
  analysis_note?: string | null;
}

export interface CombinedProfileAnalysisResponse {
  id: string;
  user_id: string;
  resume_filename: string;
  resume_char_count: number;
  github_username: string;
  github_profile_url: string;
  ai_mode: "gemini" | "demo_fallback";
  ai_note?: string | null;
  github_summary: {
    name?: string;
    bio?: string;
    public_repos_count: number;
    followers: number;
    analyzed_repos_count: number;
    pinned_repos: string[];
    empty_or_inaccessible_repos: string[];
    language_breakdown: { language: string; repos: number }[];
    repos: GithubRepoDetailed[];
  };
  analysis: CombinedProfileAnalysisAI;
  skills_updated_count: number;
  created_at: string;
}

export interface ProfileAnalysisListItem {
  id: string;
  user_id: string;
  github_username: string;
  resume_filename: string;
  professional_summary: string;
  created_at: string;
}

export interface OnboardingPersonalPayload {
  full_name: string;
  education_level: string;
  college: string;
  degree: string;
  graduation_year: number;
  career_interest: string;
  career_domain: string;
}

export interface OnboardingPreferencesPayload {
  preferred_roles: string[];
  experience_level: ExperienceLevel;
  weekly_learning_hours: number;
  target_duration_weeks: 4 | 8 | 12;
  career_goals: string;
  preferred_learning_style: LearningStyle;
}

export interface OnboardingStatusResponse {
  user_id: string;
  onboarding_completed: boolean;
  has_personal_info: boolean;
  has_resume: boolean;
  has_github: boolean;
  has_preferences: boolean;
  has_master_profile: boolean;
  profile_version: number;
  recommended_step: number;
  personal_info: {
    full_name: string;
    education_level: string;
    college: string;
    degree: string;
    graduation_year?: number | null;
    career_interest: string;
    career_domain: string;
  };
  resume: {
    uploaded: boolean;
    original_filename: string;
    char_count: number;
    uploaded_at?: string | null;
    detected_skills_preview: string[];
    text_preview: string;
  };
  github: {
    connected: boolean;
    github_username: string;
    github_url: string;
    public_repos_count: number;
    analyzed_repos_count: number;
    repositories: GithubRepoDetailed[];
    limitations: string[];
    analyzed_at?: string | null;
  };
  preferences: {
    preferred_roles: string[];
    experience_level: ExperienceLevel;
    weekly_learning_hours: number;
    target_duration_weeks: 4 | 8 | 12;
    career_goals: string;
    preferred_learning_style: LearningStyle;
  };
}

export interface MasterUserProfile {
  id: string;
  user_id: string;
  profile_version: number;
  ai_mode: "gemini" | "demo_fallback";
  ai_note?: string | null;
  professional_summary: string;
  personal_and_academic: {
    full_name: string;
    education_level: string;
    degree: string;
    college: string;
    graduation_year?: number | null;
    academic_background: string;
    career_interests: string[];
    career_domain: string;
    experience_level: ExperienceLevel;
  };
  technical_skills: {
    skill_name: string;
    category: CombinedSkillCategory;
    evidence_source: "Resume" | "GitHub" | "Both" | "Self-reported" | "Assessment";
    evidence_description: string;
    confidence_level: "High" | "Medium" | "Low" | "Limited Evidence";
    estimated_proficiency?: number | null;
  }[];
  project_portfolio: {
    project_name: string;
    description: string;
    technologies_used: string[];
    project_purpose: string;
    identified_features: string[];
    github_url?: string | null;
    strengths: string[];
    possible_improvements: string[];
  }[];
  experience_and_achievements: {
    title: string;
    organization: string;
    duration: string;
    entry_type: string;
    highlights: string[];
  }[];
  career_assessment: {
    strongest_area: string;
    current_strengths: string[];
    skill_gaps: string[];
    recommended_career_roles: string[];
    career_goals: string;
    recommended_learning_priorities: string[];
  };
  learning_preferences: {
    weekly_learning_hours: number;
    preferred_learning_style: LearningStyle;
    target_career_role: string;
    current_skill_level: ExperienceLevel;
  };
  evidence_limitations: string[];
  generated_at: string;
  updated_at: string;
}

export interface OnboardingAnalyzeResponse {
  master_profile: MasterUserProfile;
  top_career_matches: CareerRecommendationItem[];
  roadmap_preview?: LearningRoadmap | null;
  reanalysis_summary?: {
    profile_version: number;
    preserved_completed_tasks: number;
    still_relevant_pending_tasks: string[];
    preserved_assessments_count: number;
  } | null;
}

export interface AssessmentQuestionPublic {
  question_id: string;
  skill: string;
  question_type: string;
  difficulty: "beginner" | "intermediate" | "advanced";
  question: string;
  options: string[];
}

export interface AssessmentGenerateResponse {
  assessment_id: string;
  user_id: string;
  target_role_id: string;
  target_role_name: string;
  experience_level: ExperienceLevel;
  skills_tested: string[];
  timer_minutes?: number | null;
  ai_mode: "gemini" | "demo_fallback";
  ai_note?: string | null;
  questions: AssessmentQuestionPublic[];
}

export interface AssessmentSubmitResponse {
  assessment_id: string;
  user_id: string;
  target_role_id: string;
  overall_score: number;
  correct_count: number;
  total_questions: number;
  question_results: {
    question_id: string;
    skill: string;
    difficulty: string;
    question_type: string;
    question: string;
    user_answer: string;
    is_correct: boolean;
    score: number;
    correct_answer: string;
    explanation: string;
  }[];
  verified_skill_profile: {
    skill: string;
    estimated_proficiency: number;
    confidence: number;
    assessment_score: number;
    verification_status: VerificationStatus;
  }[];
  adaptive_recommendations: {
    skill: string;
    score_pct: number;
    tier: string;
    recommendation: string;
    roadmap_adjusted: boolean;
    adjusted_tasks_count: number;
  }[];
  disclaimer: string;
}

export interface AssessmentHistoryItem {
  assessment_id: string;
  target_role_id: string;
  target_role_name: string;
  skills_tested: string[];
  overall_score?: number | null;
  total_questions: number;
  submitted: boolean;
  created_at: string;
  submitted_at?: string | null;
}

export interface ChatMessageItem {
  id: string;
  role: "user" | "assistant";
  content: string;
  referenced_profile_facts: string[];
  suggested_followups: string[];
  created_at: string;
}

export interface ChatResponse {
  user_id: string;
  ai_mode: "gemini" | "demo_fallback";
  ai_note?: string | null;
  reply_message: ChatMessageItem;
  history: ChatMessageItem[];
}
