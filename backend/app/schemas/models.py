from datetime import datetime, timezone
import re
from typing import Any, Dict, List, Literal, Optional
from pydantic import BaseModel, EmailStr, Field, field_validator


EvidenceCategory = Literal[
    "Self-reported",
    "Resume evidence",
    "Project evidence",
    "Assessment verified",
]

VerificationStatus = Literal[
    "unverified",
    "resume_claimed",
    "project_supported",
    "assessment_verified",
]

SkillClassification = Literal["Strong", "Developing", "Beginner", "Not Assessed"]
PriorityLevel = Literal["Critical", "High", "Medium", "Low"]
ExperienceLevel = Literal["Beginner", "Intermediate", "Advanced"]
TaskStatus = Literal["pending", "in_progress", "completed"]
LearningStyle = Literal["Hands-on Projects", "Structured Courses", "Documentation & Reading", "Mixed"]


def utc_now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


# ---------------------------------------------------------------------------
# Auth & User Schemas
# ---------------------------------------------------------------------------

class UserRegisterRequest(BaseModel):
    full_name: str = Field(min_length=2, max_length=120)
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)

    @field_validator("password")
    @classmethod
    def validate_password_strength(cls, v: str) -> str:
        if not re.search(r"[A-Z]", v) or not re.search(r"[a-z]", v) or not re.search(r"\d", v):
            raise ValueError(
                "Password must be at least 8 characters and include uppercase, lowercase, and a number."
            )
        return v


class UserLoginRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=1, max_length=128)


class UserPublic(BaseModel):
    user_id: str
    full_name: str
    email: EmailStr
    profile_completed: bool = False
    has_master_profile: bool = False
    master_profile_version: int = 0
    profile_completion_pct: int = 0
    created_at: str


class AuthResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserPublic


# ---------------------------------------------------------------------------
# Onboarding & Student Profile Schemas (6-Step Wizard)
# ---------------------------------------------------------------------------

class TechnicalSkillInput(BaseModel):
    name: str = Field(min_length=1, max_length=60)
    category: Literal["Language", "Framework", "Database", "Tool", "Concept"] = "Tool"
    proficiency: float = Field(default=2.0, ge=1.0, le=5.0)


class StudentProjectEntry(BaseModel):
    title: str = Field(min_length=1, max_length=120)
    description: str = Field(default="", max_length=600)
    technologies: List[str] = Field(default_factory=list)
    link: Optional[str] = None


class InternshipEntry(BaseModel):
    role: str = Field(min_length=1, max_length=120)
    organization: str = Field(default="", max_length=120)
    duration: str = Field(default="", max_length=60)
    highlights: str = Field(default="", max_length=500)


class UserProfileUpdate(BaseModel):
    # Step 1: Personal Info
    full_name: Optional[str] = Field(default=None, min_length=1, max_length=120)
    email: Optional[EmailStr] = None
    age: Optional[int] = Field(default=None, ge=14, le=100)

    # Step 2: Education
    degree: Optional[str] = Field(default=None, max_length=80)
    branch: Optional[str] = Field(default=None, max_length=120)
    college: Optional[str] = Field(default=None, max_length=160)
    academic_year: Optional[str] = Field(default=None, max_length=40)
    graduation_year: Optional[int] = Field(default=None, ge=2018, le=2036)

    # Step 3: Technical Skills
    programming_languages: Optional[List[str]] = None
    frameworks: Optional[List[str]] = None
    databases: Optional[List[str]] = None
    tools: Optional[List[str]] = None
    technical_skills: Optional[List[TechnicalSkillInput]] = None

    # Step 4: Interests
    interests: Optional[List[str]] = None

    # Step 5: Experience
    experience_level: Optional[ExperienceLevel] = None
    projects: Optional[List[StudentProjectEntry]] = None
    internships: Optional[List[InternshipEntry]] = None

    # Step 6: Career Preferences
    preferred_roles: Optional[List[str]] = None
    target_role_id: Optional[str] = None
    weekly_learning_hours: Optional[int] = Field(default=None, ge=1, le=60)
    target_duration_weeks: Optional[Literal[4, 8, 12]] = None
    preferred_learning_style: Optional[LearningStyle] = None

    # Optional External Integrations
    github_url: Optional[str] = None
    onboarding_completed: Optional[bool] = None


class StudentProfile(BaseModel):
    user_id: str
    full_name: str
    email: str
    age: Optional[int] = None

    degree: str = ""
    branch: str = ""
    college: str = ""
    academic_year: str = ""
    graduation_year: Optional[int] = None

    programming_languages: List[str] = Field(default_factory=list)
    frameworks: List[str] = Field(default_factory=list)
    databases: List[str] = Field(default_factory=list)
    tools: List[str] = Field(default_factory=list)
    technical_skills: List[TechnicalSkillInput] = Field(default_factory=list)

    interests: List[str] = Field(default_factory=list)
    experience_level: ExperienceLevel = "Beginner"
    projects: List[StudentProjectEntry] = Field(default_factory=list)
    internships: List[InternshipEntry] = Field(default_factory=list)

    preferred_roles: List[str] = Field(default_factory=list)
    target_role_id: Optional[str] = None
    weekly_learning_hours: int = 10
    target_duration_weeks: int = 8
    preferred_learning_style: LearningStyle = "Hands-on Projects"

    github_url: Optional[str] = ""
    resume_filename: Optional[str] = None
    resume_extracted_text_preview: Optional[str] = None
    onboarding_completed: bool = False
    profile_completion_pct: int = 0
    created_at: str = Field(default_factory=utc_now_iso)
    updated_at: str = Field(default_factory=utc_now_iso)


class ProfileAnalysisAI(BaseModel):
    summary: str
    strengths: List[str] = Field(default_factory=list)
    focus_areas: List[str] = Field(default_factory=list)
    recommended_assessment_skills: List[str] = Field(default_factory=list)


class ProfileResponse(BaseModel):
    profile: StudentProfile
    analysis: Optional[ProfileAnalysisAI] = None


# ---------------------------------------------------------------------------
# Skill & Evidence Schemas
# ---------------------------------------------------------------------------

class SkillEvidenceItem(BaseModel):
    source: EvidenceCategory
    description: str
    strength: Literal["weak", "moderate", "strong"] = "moderate"
    confidence_contribution: int = Field(ge=0, le=100, default=35)
    timestamp: str = Field(default_factory=utc_now_iso)


class SkillRecord(BaseModel):
    name: str
    normalized_name: str
    proficiency: float = Field(ge=0.0, le=5.0, default=1.0)
    claimed_proficiency: Optional[float] = Field(default=None, ge=0.0, le=5.0)
    demonstrated_proficiency: Optional[float] = Field(default=None, ge=0.0, le=5.0)
    confidence: int = Field(ge=0, le=100, default=25)
    evidence_sources: List[EvidenceCategory] = Field(default_factory=list)
    evidence_items: List[SkillEvidenceItem] = Field(default_factory=list)
    verification_status: VerificationStatus = "unverified"
    assessment_score: Optional[float] = None
    project_evidence_score: Optional[float] = None
    verified_evidence_score: Optional[float] = None
    last_updated: str = Field(default_factory=utc_now_iso)


class SkillProfileResponse(BaseModel):
    user_id: str
    skills: List[SkillRecord]
    summary: Dict[str, Any]
    updated_at: str


# ---------------------------------------------------------------------------
# Resume & GitHub Schemas
# ---------------------------------------------------------------------------

class ExtractedProject(BaseModel):
    name: str
    description: str
    technologies: List[str] = Field(default_factory=list)
    achievements: List[str] = Field(default_factory=list)


class ExtractedExperience(BaseModel):
    role: str
    organization: str
    duration: str = ""
    highlights: List[str] = Field(default_factory=list)


class ExtractedSkillFromAI(BaseModel):
    name: str
    category: str = "Technical"
    proficiency_estimate: float = Field(ge=1.0, le=5.0, default=2.0)
    evidence_description: str
    evidence_strength: Literal["weak", "moderate", "strong"] = "moderate"


class ResumeExtractionAI(BaseModel):
    education: List[str] = Field(default_factory=list)
    programming_languages: List[str] = Field(default_factory=list)
    frameworks_and_tools: List[str] = Field(default_factory=list)
    projects: List[ExtractedProject] = Field(default_factory=list)
    internships_and_experience: List[ExtractedExperience] = Field(default_factory=list)
    skills: List[ExtractedSkillFromAI] = Field(default_factory=list)
    summary: str = ""


class ResumeAnalyzeResponse(BaseModel):
    user_id: str
    filename: str
    char_count: int
    applied_to_profile: bool = False
    ai_mode: Literal["gemini", "demo_fallback"]
    ai_note: Optional[str] = None
    disclaimer: str = "Resume claims are recorded as unverified resume evidence until confirmed via assessment or projects."
    extraction: ResumeExtractionAI
    skills_updated: List[SkillRecord]


class GithubAnalyzeRequest(BaseModel):
    github_url: str = Field(min_length=2, max_length=300)
    use_demo_fallback: bool = False


class GithubRepoSummary(BaseModel):
    name: str
    full_name: str
    html_url: str
    description: Optional[str] = None
    language: Optional[str] = None
    languages_used: List[str] = Field(default_factory=list)
    stars: int = 0
    forks: int = 0
    topics: List[str] = Field(default_factory=list)
    has_readme: bool = False
    readme_excerpt: str = ""
    updated_at: Optional[str] = None


class GithubSkillRepoLink(BaseModel):
    skill: str
    supporting_repos: List[str] = Field(default_factory=list)
    evidence_note: str


class GithubAnalyzeResponse(BaseModel):
    user_id: str
    github_username: str
    profile_url: str
    public_repos_count: int
    followers: int = 0
    scope_disclaimer: str = (
        "Repository metadata reflects public code and documentation signals only; "
        "it is distinct from verified assessment ability."
    )
    ai_mode: Literal["gemini", "demo_fallback"]
    ai_note: Optional[str] = None
    repos_analyzed: List[GithubRepoSummary]
    demonstrated_technologies: List[str]
    skill_repo_links: List[GithubSkillRepoLink] = Field(default_factory=list)
    resume_connections: List[str]
    skills_updated: List[SkillRecord]


# ---------------------------------------------------------------------------
# Career Intelligence & Role Catalogue Schemas
# ---------------------------------------------------------------------------

class RoleSkillRequirement(BaseModel):
    name: str
    required_proficiency: float = Field(ge=1.0, le=5.0)
    importance: Literal["critical", "high", "medium", "low"]
    weight: float
    why_it_matters: str


class RoleProjectTierItem(BaseModel):
    title: str
    description: str
    difficulty: Literal["Beginner", "Intermediate", "Advanced"]
    technologies: List[str] = Field(default_factory=list)
    required_skills: List[str] = Field(default_factory=list)
    learning_outcomes: List[str] = Field(default_factory=list)
    implementation_milestones: List[str] = Field(default_factory=list)


class RoleProjectSuggestion(BaseModel):
    title: str
    description: str
    skills_covered: List[str]
    difficulty: str


class RoleLearningResource(BaseModel):
    skill: str
    title: str
    provider: str
    url: str
    search_query: str
    resource_type: str


class CareerRole(BaseModel):
    role_id: str
    role_name: str
    category: str
    role_description: str
    expected_beginner_proficiency: str
    educational_foundations: List[str] = Field(default_factory=list)
    tools_and_technologies: List[str] = Field(default_factory=list)
    required_skills: List[RoleSkillRequirement]
    preferred_skills: List[RoleSkillRequirement] = Field(default_factory=list)
    typical_entry_level_responsibilities: List[str] = Field(default_factory=list)
    beginner_projects: List[RoleProjectTierItem] = Field(default_factory=list)
    intermediate_projects: List[RoleProjectTierItem] = Field(default_factory=list)
    advanced_projects: List[RoleProjectTierItem] = Field(default_factory=list)
    suggested_portfolio_projects: List[RoleProjectSuggestion] = Field(default_factory=list)
    learning_resources: List[RoleLearningResource] = Field(default_factory=list)


class CareerMatchBreakdown(BaseModel):
    skill_alignment: float = Field(ge=0, le=100)
    interest_alignment: float = Field(ge=0, le=100)
    education_experience_alignment: float = Field(ge=0, le=100)
    preference_alignment: float = Field(ge=0, le=100)


class CareerRecommendationItem(BaseModel):
    role_id: str
    role_name: str
    category: str
    role_description: str
    compatibility_score: float = Field(ge=0, le=100)
    readiness_score: float = Field(ge=0, le=100)
    score_breakdown: CareerMatchBreakdown
    why_recommended: List[str]
    existing_strengths: List[str]
    required_skills: List[str]
    missing_skills: List[str]
    career_opportunities: List[str] = Field(default_factory=list)
    recommended_next_steps: List[str] = Field(default_factory=list)
    next_recommended_action: str


class CareerRecommendResponse(BaseModel):
    user_id: str
    ai_mode: Literal["gemini", "demo_fallback"]
    ai_note: Optional[str] = None
    compatibility_disclaimer: str = (
        "Compatibility Score reflects alignment across skills (35%), interests (25%), "
        "education/experience (20%), and career preferences (20%). It is a fit indicator, "
        "not a probability or guarantee of employment."
    )
    recommendations: List[CareerRecommendationItem]
    generated_at: str = Field(default_factory=utc_now_iso)


# ---------------------------------------------------------------------------
# Evidence-Based Skill Gap Analyzer Schemas
# ---------------------------------------------------------------------------

class SkillAnalyzeRequest(BaseModel):
    role_id: Optional[str] = None


class EvidenceSourceBreakdown(BaseModel):
    assessment_score: Optional[float] = None
    practical_project_score: Optional[float] = None
    verified_evidence_score: Optional[float] = None
    available_sources: List[str] = Field(default_factory=list)
    unavailable_sources: List[str] = Field(default_factory=list)
    coverage_label: str = "0/3 evidence sources"


class SkillGapItem(BaseModel):
    skill: str
    claimed_proficiency: Optional[float] = None
    demonstrated_proficiency: Optional[float] = None
    current_proficiency: float
    required_proficiency: float
    gap: float
    importance: Literal["critical", "high", "medium", "low"]
    evidence_source: List[str] = Field(default_factory=list)
    evidence_breakdown: EvidenceSourceBreakdown
    confidence_score: Optional[int] = None
    classification: SkillClassification
    verification_status: VerificationStatus
    priority: PriorityLevel
    recommended_improvement: str
    recommended_resources: List[str] = Field(default_factory=list)
    why_it_matters: str


class SkillGapExplanationAI(BaseModel):
    executive_summary: str
    strengths_summary: List[str]
    top_priorities_rationale: List[str]


class SkillGapReport(BaseModel):
    user_id: str
    role_id: str
    role_name: str
    readiness_score: float
    assessed_skills_count: int
    unassessed_skills_count: int
    ai_mode: Literal["gemini", "demo_fallback"]
    ai_note: Optional[str] = None
    items: List[SkillGapItem]
    missing_skills: List[str]
    unassessed_skills: List[str] = Field(default_factory=list)
    strengths: List[str]
    recommended_priorities: List[str]
    explanation: SkillGapExplanationAI
    generated_at: str = Field(default_factory=utc_now_iso)


# ---------------------------------------------------------------------------
# Learning Roadmap & Task Schemas (4 / 8 / 12 Weeks)
# ---------------------------------------------------------------------------

class RoadmapResourceItem(BaseModel):
    title: str
    provider: str
    url: Optional[str] = None
    suggested_search_term: str
    resource_type: str


class RoadmapTaskItem(BaseModel):
    task_id: str
    title: str
    description: str
    skill: str
    task_type: Literal["study", "practice", "project", "assessment"] = "study"
    estimated_hours: float = Field(ge=0.5, le=30.0)
    status: TaskStatus = "pending"
    hours_logged: float = 0.0
    adaptive_tag: Optional[str] = None
    completed_at: Optional[str] = None


class RoadmapWeek(BaseModel):
    week_number: int
    phase: Literal["Foundation", "Applied Practice", "Portfolio & Mastery"]
    learning_focus: str
    learning_objectives: List[str]
    skills_to_develop: List[str]
    tasks: List[RoadmapTaskItem]
    estimated_hours: float
    resources: List[RoadmapResourceItem]
    practical_exercises: List[str]
    projects: List[str]
    completion_criteria: List[str] = Field(default_factory=list)
    milestone: str


class RoadmapGenerateAI(BaseModel):
    roadmap_summary: str
    weeks: List[RoadmapWeek]


class RoadmapGenerateRequest(BaseModel):
    role_id: Optional[str] = None
    weekly_hours: Optional[int] = Field(default=None, ge=2, le=60)
    duration_weeks: Literal[4, 8, 12] = 8


class LearningRoadmap(BaseModel):
    roadmap_id: str
    user_id: str
    role_id: str
    role_name: str
    weekly_hours: int
    duration_weeks: int
    ai_mode: Literal["gemini", "demo_fallback"]
    ai_note: Optional[str] = None
    roadmap_summary: str
    weeks: List[RoadmapWeek]
    adaptive_notes: List[str] = Field(default_factory=list)
    generated_at: str = Field(default_factory=utc_now_iso)
    updated_at: str = Field(default_factory=utc_now_iso)


class TaskStatusUpdateRequest(BaseModel):
    status: TaskStatus
    hours_spent: Optional[float] = Field(default=None, ge=0.0, le=60.0)


# ---------------------------------------------------------------------------
# Project Recommender & GitHub Evaluator Schemas
# ---------------------------------------------------------------------------

class ProjectRecommendRequest(BaseModel):
    role_id: Optional[str] = None
    difficulty: Optional[Literal["Beginner", "Intermediate", "Advanced"]] = None


class UserProjectRecord(BaseModel):
    project_id: str
    user_id: str
    role_id: str
    title: str
    description: str
    difficulty: Literal["Beginner", "Intermediate", "Advanced"]
    technologies: List[str] = Field(default_factory=list)
    required_skills: List[str] = Field(default_factory=list)
    learning_outcomes: List[str] = Field(default_factory=list)
    implementation_milestones: List[str] = Field(default_factory=list)
    status: Literal["recommended", "in_progress", "completed"] = "recommended"
    why_recommended: str = ""
    github_repo_url: Optional[str] = None
    created_at: str = Field(default_factory=utc_now_iso)
    updated_at: str = Field(default_factory=utc_now_iso)


class ProjectStatusUpdateRequest(BaseModel):
    status: Literal["recommended", "in_progress", "completed"]
    github_repo_url: Optional[str] = None


class ProjectEvaluateRequest(BaseModel):
    repo_url: str = Field(min_length=5, max_length=300)
    target_role_id: Optional[str] = None
    add_to_portfolio: bool = True


class ProjectRubricScores(BaseModel):
    technical_implementation: float = Field(ge=0, le=100)
    code_organization: float = Field(ge=0, le=100)
    problem_solving: float = Field(ge=0, le=100)
    documentation: float = Field(ge=0, le=100)
    practical_relevance: float = Field(ge=0, le=100)


class ProjectCategoryFeedback(BaseModel):
    technical_implementation: str
    code_organization: str
    problem_solving: str
    documentation: str
    practical_relevance: str


class ProjectEvaluationAI(BaseModel):
    rubric_scores: ProjectRubricScores
    category_feedback: ProjectCategoryFeedback
    strengths: List[str]
    weaknesses: List[str]
    missing_components: List[str]
    actionable_improvements: List[str]
    skills_demonstrated: List[str]


class FreeResourceItem(BaseModel):
    skill: str
    title: str
    provider: str
    url: Optional[str] = None
    suggested_search_term: str
    resource_type: str
    why_helpful: str = ""


class ProjectEvaluationResult(BaseModel):
    project_id: str
    user_id: str
    repo_url: str
    repo_name: str
    target_role_id: str
    overall_score: float
    rubric_weights: Dict[str, int] = Field(
        default_factory=lambda: {
            "technical_implementation": 25,
            "code_organization": 20,
            "problem_solving": 20,
            "documentation": 15,
            "practical_relevance": 20,
        }
    )
    evaluation: ProjectEvaluationAI
    execution_disclaimer: str = (
        "Evaluation is based on public repository metadata, file structure, languages, and README "
        "inspection. Source code was not executed in a runtime sandbox."
    )
    ai_mode: Literal["gemini", "demo_fallback"]
    ai_note: Optional[str] = None
    added_to_portfolio: bool
    evaluated_at: str = Field(default_factory=utc_now_iso)


# ---------------------------------------------------------------------------
# Progress, Adaptive Learning & Dashboard Schemas
# ---------------------------------------------------------------------------

class ProgressEvent(BaseModel):
    event_id: str
    user_id: str
    event_type: Literal["profile", "assessment", "roadmap_task", "project", "github", "resume", "adaptive"]
    reason: str
    previous_readiness: float
    new_readiness: float
    delta: float
    hours_logged: float = 0.0
    skills_affected: List[str] = Field(default_factory=list)
    activity_date: str  # YYYY-MM-DD in UTC
    timestamp: str = Field(default_factory=utc_now_iso)


class CompleteTaskRequest(BaseModel):
    task_id: str
    hours_spent: Optional[float] = Field(default=None, ge=0.0, le=60.0)


class ProgressAnalyticsResponse(BaseModel):
    user_id: str
    overall_completion_pct: float
    completed_tasks: int
    in_progress_tasks: int
    pending_tasks: int
    total_tasks: int
    milestones_completed: int
    total_milestones: int
    total_learning_hours: float
    learning_streak_days: int
    weekly_learning_hours: List[Dict[str, Any]]
    assessment_score_history: List[Dict[str, Any]] = Field(default_factory=list)
    skill_improvement_summary: List[Dict[str, Any]]
    recent_events: List[ProgressEvent]


class DashboardResponse(BaseModel):
    user: UserPublic
    profile: StudentProfile
    profile_completion_pct: int
    is_new_user_state: bool
    master_profile: Optional["MasterUserProfile"] = None
    target_role: Optional[CareerRole] = None
    readiness_score: Optional[float] = None
    top_career_recommendation: Optional[CareerRecommendationItem] = None
    skill_proficiency_overview: List[SkillRecord]
    roadmap_summary: Optional[Dict[str, Any]] = None
    weekly_learning_progress: List[Dict[str, Any]]
    completed_tasks: int
    pending_tasks: int
    recommended_next_action: Dict[str, str]
    recent_achievements: List[ProgressEvent]
    assessment_history: List["AssessmentHistoryItem"] = Field(default_factory=list)


# ---------------------------------------------------------------------------
# What-If Simulator Schemas
# ---------------------------------------------------------------------------

class SimulatedSkillInput(BaseModel):
    skill: str
    target_proficiency: float = Field(default=4.0, ge=1.0, le=5.0)


class SimulatorRequest(BaseModel):
    role_id: str = "data-analyst"
    simulated_skills: List[SimulatedSkillInput] = Field(default_factory=list)


class SimulatorSkillDelta(BaseModel):
    skill: str
    current_proficiency: float
    projected_proficiency: float
    required_proficiency: float
    status: Literal["added", "improved", "unchanged"]


class SimulatorResponse(BaseModel):
    user_id: str
    role_id: str
    role_name: str
    current_readiness: float
    projected_readiness: float
    readiness_delta: float
    current_compatibility: float
    projected_compatibility: float
    compatibility_delta: float
    skills_added: List[str]
    skills_improved: List[str]
    skill_comparison: List[SimulatorSkillDelta]
    disclaimer: str = (
        "Projection only: simulated readiness estimates how your role coverage would change "
        "if you achieve the selected proficiencies; it is not a guarantee of employment."
    )


# ---------------------------------------------------------------------------
# AI Progress Analysis Schemas
# ---------------------------------------------------------------------------

class ProgressAnalysisAI(BaseModel):
    progress_summary: str
    momentum_status: Literal["Strong Momentum", "Steady Pace", "Needs Boost", "Getting Started"]
    strengths_observed: List[str] = Field(default_factory=list)
    roadmap_adjustments_made: List[str] = Field(default_factory=list)
    next_week_focus: str


class ProgressAnalysisResponse(BaseModel):
    user_id: str
    ai_mode: Literal["gemini", "demo_fallback"]
    ai_note: Optional[str] = None
    analysis: ProgressAnalysisAI
    roadmap_updated: bool = False
    adjusted_tasks_count: int = 0
    generated_at: str = Field(default_factory=utc_now_iso)


# ---------------------------------------------------------------------------
# Combined Resume & GitHub Profile Analyzer Schemas
# ---------------------------------------------------------------------------

CombinedSkillCategory = Literal[
    "Programming Languages",
    "Frontend Development",
    "Backend Development",
    "Databases",
    "AI and Machine Learning",
    "Cloud and DevOps",
    "Developer Tools",
    "Other Technical Skills",
]


class CombinedEducationItem(BaseModel):
    degree: str
    institution: str = ""
    duration_or_year: str = ""
    details: str = ""
    evidence_source: Literal["Resume", "GitHub", "Both"] = "Resume"


class CombinedSkillItem(BaseModel):
    skill_name: str
    category: CombinedSkillCategory = "Other Technical Skills"
    evidence_source: Literal["Resume", "GitHub", "Both"] = "Resume"
    evidence_description: str
    confidence_level: Literal["High", "Medium", "Low", "Limited Evidence"] = "Medium"


class CombinedExperienceItem(BaseModel):
    title: str
    organization: str = ""
    duration: str = ""
    entry_type: Literal[
        "Internship",
        "Work Experience",
        "Certification",
        "Achievement",
        "Hackathon",
        "Leadership",
        "Extracurricular",
        "Other",
    ] = "Internship"
    highlights: List[str] = Field(default_factory=list)
    evidence_source: Literal["Resume", "GitHub", "Both"] = "Resume"


class CombinedProjectItem(BaseModel):
    project_name: str
    project_objective: str
    technologies_used: List[str] = Field(default_factory=list)
    problem_solved: str
    features_identified: List[str] = Field(default_factory=list)
    github_url: Optional[str] = None
    project_strengths: List[str] = Field(default_factory=list)
    possible_improvements: List[str] = Field(default_factory=list)
    activity_status: Literal["Completed", "Active", "Inactive", "Resume Only", "Empty/Inaccessible"] = "Active"
    evidence_source: Literal["Resume", "GitHub", "Both"] = "Both"


class CombinedSkillGapItem(BaseModel):
    area: str
    gap_type: Literal[
        "Missing Evidence",
        "Limited Project Experience",
        "Needs Improvement",
        "Missing Technology",
    ] = "Missing Evidence"
    description: str
    suggestion: str


class CombinedCareerRecItem(BaseModel):
    role_name: str
    why_it_matches: str
    supporting_evidence: List[str] = Field(default_factory=list)
    required_additional_skills: List[str] = Field(default_factory=list)
    learning_path: List[str] = Field(default_factory=list)


class ResumeGithubComparison(BaseModel):
    verified_skills: List[str] = Field(default_factory=list)
    resume_only_skills: List[str] = Field(default_factory=list)
    github_only_skills: List[str] = Field(default_factory=list)
    project_differences: List[str] = Field(default_factory=list)
    items_to_verify: List[str] = Field(default_factory=list)


class OverallProfileAssessment(BaseModel):
    experience_level: Literal["Beginner", "Intermediate", "Advanced"] = "Beginner"
    strongest_area: str
    best_project: str
    improvement_area: str
    summary: str


class CombinedProfileAnalysisAI(BaseModel):
    professional_summary: str
    education: List[CombinedEducationItem] = Field(default_factory=list)
    technical_skills: List[CombinedSkillItem] = Field(default_factory=list)
    experience: List[CombinedExperienceItem] = Field(default_factory=list)
    projects: List[CombinedProjectItem] = Field(default_factory=list)
    strengths: List[str] = Field(default_factory=list)
    skill_gaps: List[CombinedSkillGapItem] = Field(default_factory=list)
    career_recommendations: List[CombinedCareerRecItem] = Field(default_factory=list)
    resume_github_comparison: ResumeGithubComparison = Field(default_factory=ResumeGithubComparison)
    overall_assessment: OverallProfileAssessment
    evidence_limitations: List[str] = Field(default_factory=list)


class GithubRepoDetailed(BaseModel):
    name: str
    full_name: str
    html_url: str
    description: Optional[str] = None
    language: Optional[str] = None
    languages_used: List[str] = Field(default_factory=list)
    detected_frameworks: List[str] = Field(default_factory=list)
    stars: int = 0
    forks: int = 0
    topics: List[str] = Field(default_factory=list)
    has_readme: bool = False
    readme_excerpt: str = ""
    contributors_count: Optional[int] = None
    recent_commits_count: Optional[int] = None
    last_pushed_at: Optional[str] = None
    is_pinned: bool = False
    is_empty: bool = False
    activity_status: Literal["Completed", "Active", "Inactive", "Empty/Inaccessible"] = "Active"
    analysis_note: Optional[str] = None


class CombinedProfileAnalysisResponse(BaseModel):
    id: str
    user_id: str
    resume_filename: str
    resume_char_count: int
    github_username: str
    github_profile_url: str
    ai_mode: Literal["gemini", "demo_fallback"]
    ai_note: Optional[str] = None
    github_summary: Dict[str, Any] = Field(default_factory=dict)
    analysis: CombinedProfileAnalysisAI
    skills_updated_count: int = 0
    created_at: str = Field(default_factory=utc_now_iso)


class ProfileAnalysisListItem(BaseModel):
    id: str
    user_id: str
    github_username: str
    resume_filename: str
    professional_summary: str
    created_at: str


# ---------------------------------------------------------------------------
# Mandatory Onboarding, Master User Profile, Assessment & Chatbot Schemas
# ---------------------------------------------------------------------------

class OnboardingPersonalRequest(BaseModel):
    full_name: str = Field(min_length=2, max_length=120)
    education_level: str = Field(min_length=2, max_length=80)
    college: str = Field(min_length=2, max_length=160)
    degree: str = Field(min_length=2, max_length=120)
    graduation_year: int = Field(ge=2015, le=2036)
    career_interest: str = Field(min_length=2, max_length=200)
    career_domain: str = Field(min_length=2, max_length=120)


class OnboardingPreferencesRequest(BaseModel):
    preferred_roles: List[str] = Field(min_length=1)
    experience_level: ExperienceLevel = "Beginner"
    weekly_learning_hours: int = Field(ge=1, le=60, default=10)
    target_duration_weeks: Literal[4, 8, 12] = 8
    career_goals: str = Field(min_length=3, max_length=600)
    preferred_learning_style: LearningStyle = "Hands-on Projects"


class OnboardingResumeStatus(BaseModel):
    uploaded: bool = False
    original_filename: str = ""
    char_count: int = 0
    uploaded_at: Optional[str] = None
    detected_skills_preview: List[str] = Field(default_factory=list)
    text_preview: str = ""


class OnboardingGithubStatus(BaseModel):
    connected: bool = False
    github_username: str = ""
    github_url: str = ""
    public_repos_count: int = 0
    analyzed_repos_count: int = 0
    repositories: List[GithubRepoDetailed] = Field(default_factory=list)
    limitations: List[str] = Field(default_factory=list)
    analyzed_at: Optional[str] = None


class OnboardingStatusResponse(BaseModel):
    user_id: str
    onboarding_completed: bool = False
    has_personal_info: bool = False
    has_resume: bool = False
    has_github: bool = False
    has_preferences: bool = False
    has_master_profile: bool = False
    profile_version: int = 0
    recommended_step: int = 1
    personal_info: Dict[str, Any] = Field(default_factory=dict)
    resume: OnboardingResumeStatus = Field(default_factory=OnboardingResumeStatus)
    github: OnboardingGithubStatus = Field(default_factory=OnboardingGithubStatus)
    preferences: Dict[str, Any] = Field(default_factory=dict)


class MasterPersonalAcademic(BaseModel):
    full_name: str = ""
    education_level: str = ""
    degree: str = ""
    college: str = ""
    graduation_year: Optional[int] = None
    academic_background: str = ""
    career_interests: List[str] = Field(default_factory=list)
    career_domain: str = ""
    experience_level: ExperienceLevel = "Beginner"


class MasterSkillItem(BaseModel):
    skill_name: str
    category: CombinedSkillCategory = "Other Technical Skills"
    evidence_source: Literal["Resume", "GitHub", "Both", "Self-reported", "Assessment"] = "Resume"
    evidence_description: str = ""
    confidence_level: Literal["High", "Medium", "Low", "Limited Evidence"] = "Medium"
    estimated_proficiency: Optional[float] = Field(default=None, ge=1.0, le=5.0)


class MasterProjectItem(BaseModel):
    project_name: str
    description: str = ""
    technologies_used: List[str] = Field(default_factory=list)
    project_purpose: str = ""
    identified_features: List[str] = Field(default_factory=list)
    github_url: Optional[str] = None
    strengths: List[str] = Field(default_factory=list)
    possible_improvements: List[str] = Field(default_factory=list)


class MasterExperienceItem(BaseModel):
    title: str
    organization: str = ""
    duration: str = ""
    entry_type: Literal[
        "Internship",
        "Work Experience",
        "Certification",
        "Hackathon",
        "Achievement",
        "Leadership",
        "Other",
    ] = "Internship"
    highlights: List[str] = Field(default_factory=list)


class MasterCareerAssessment(BaseModel):
    strongest_area: str = ""
    current_strengths: List[str] = Field(default_factory=list)
    skill_gaps: List[str] = Field(default_factory=list)
    recommended_career_roles: List[str] = Field(default_factory=list)
    career_goals: str = ""
    recommended_learning_priorities: List[str] = Field(default_factory=list)


class MasterLearningPreferences(BaseModel):
    weekly_learning_hours: int = 10
    preferred_learning_style: LearningStyle = "Hands-on Projects"
    target_career_role: str = ""
    current_skill_level: ExperienceLevel = "Beginner"


class MasterProfileAI(BaseModel):
    professional_summary: str
    personal_and_academic: MasterPersonalAcademic
    technical_skills: List[MasterSkillItem] = Field(default_factory=list)
    project_portfolio: List[MasterProjectItem] = Field(default_factory=list)
    experience_and_achievements: List[MasterExperienceItem] = Field(default_factory=list)
    career_assessment: MasterCareerAssessment
    learning_preferences: MasterLearningPreferences
    evidence_limitations: List[str] = Field(default_factory=list)


class MasterUserProfile(BaseModel):
    id: str
    user_id: str
    profile_version: int = 1
    ai_mode: Literal["gemini", "demo_fallback"] = "gemini"
    ai_note: Optional[str] = None
    professional_summary: str
    personal_and_academic: MasterPersonalAcademic
    technical_skills: List[MasterSkillItem] = Field(default_factory=list)
    project_portfolio: List[MasterProjectItem] = Field(default_factory=list)
    experience_and_achievements: List[MasterExperienceItem] = Field(default_factory=list)
    career_assessment: MasterCareerAssessment
    learning_preferences: MasterLearningPreferences
    evidence_limitations: List[str] = Field(default_factory=list)
    generated_at: str = Field(default_factory=utc_now_iso)
    updated_at: str = Field(default_factory=utc_now_iso)


class OnboardingAnalyzeResponse(BaseModel):
    master_profile: MasterUserProfile
    top_career_matches: List[CareerRecommendationItem] = Field(default_factory=list)
    roadmap_preview: Optional[LearningRoadmap] = None
    reanalysis_summary: Optional[Dict[str, Any]] = None


# ---------------------------------------------------------------------------
# Adaptive Skill Assessment Schemas (Master Profile Driven)
# ---------------------------------------------------------------------------

class AssessmentGenerateRequest(BaseModel):
    target_role_id: Optional[str] = None
    focus_skills: List[str] = Field(default_factory=list)
    num_questions: int = Field(default=6, ge=5, le=8)
    timer_minutes: Optional[int] = Field(default=15, ge=5, le=60)
    previous_assessment_id: Optional[str] = None


class AssessmentQuestionPublic(BaseModel):
    question_id: str
    skill: str
    question_type: Literal[
        "Programming Fundamentals",
        "Conceptual",
        "Code Output",
        "Problem Solving",
        "Practical Application",
    ]
    difficulty: Literal["beginner", "intermediate", "advanced"]
    question: str
    options: List[str] = Field(min_length=4, max_length=4)


class AssessmentQuestionInternal(AssessmentQuestionPublic):
    correct_answer: str
    explanation: str


class AssessmentQuestionsAI(BaseModel):
    questions: List[AssessmentQuestionInternal]


class AssessmentGenerateResponse(BaseModel):
    assessment_id: str
    user_id: str
    target_role_id: str
    target_role_name: str
    experience_level: ExperienceLevel
    skills_tested: List[str]
    timer_minutes: Optional[int] = 15
    ai_mode: Literal["gemini", "demo_fallback"]
    ai_note: Optional[str] = None
    questions: List[AssessmentQuestionPublic]


class AssessmentAnswerInput(BaseModel):
    question_id: str
    answer: str


class AssessmentSubmitRequest(BaseModel):
    assessment_id: str
    answers: List[AssessmentAnswerInput]
    time_taken_seconds: Optional[int] = None


class QuestionEvaluationResult(BaseModel):
    question_id: str
    skill: str
    difficulty: str
    question_type: str
    question: str
    user_answer: str
    is_correct: bool
    score: float
    correct_answer: str
    explanation: str


class AdaptiveRecommendation(BaseModel):
    skill: str
    score_pct: float
    tier: Literal["foundational", "guided", "intermediate", "advanced"]
    recommendation: str
    roadmap_adjusted: bool = False
    adjusted_tasks_count: int = 0


class AssessmentSubmitResponse(BaseModel):
    assessment_id: str
    user_id: str
    target_role_id: str
    overall_score: float
    correct_count: int
    total_questions: int
    question_results: List[QuestionEvaluationResult]
    verified_skill_profile: List[Dict[str, Any]]
    adaptive_recommendations: List[AdaptiveRecommendation]
    disclaimer: str = "Scores reflect verified objective answers and update skill confidence in your Master Profile."


class AssessmentHistoryItem(BaseModel):
    assessment_id: str
    target_role_id: str
    target_role_name: str
    skills_tested: List[str]
    overall_score: Optional[float] = None
    total_questions: int
    submitted: bool
    created_at: str
    submitted_at: Optional[str] = None


# ---------------------------------------------------------------------------
# AI Career Chatbot Schemas
# ---------------------------------------------------------------------------

class ChatRequest(BaseModel):
    message: str = Field(min_length=1, max_length=1200)


class ChatAssistantAI(BaseModel):
    reply: str
    referenced_profile_facts: List[str] = Field(default_factory=list)
    suggested_followups: List[str] = Field(default_factory=list)


class ChatMessageItem(BaseModel):
    id: str
    role: Literal["user", "assistant"]
    content: str
    referenced_profile_facts: List[str] = Field(default_factory=list)
    suggested_followups: List[str] = Field(default_factory=list)
    created_at: str = Field(default_factory=utc_now_iso)


class ChatResponse(BaseModel):
    user_id: str
    ai_mode: Literal["gemini", "demo_fallback"]
    ai_note: Optional[str] = None
    reply_message: ChatMessageItem
    history: List[ChatMessageItem] = Field(default_factory=list)
