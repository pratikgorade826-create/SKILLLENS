import re
from typing import Dict, Iterable, List, Optional

from app.schemas.models import (
    EvidenceCategory,
    SkillEvidenceItem,
    SkillRecord,
    VerificationStatus,
    utc_now_iso,
)

SKILL_ALIASES: Dict[str, str] = {
    "python3": "Python",
    "py": "Python",
    "sql": "SQL",
    "mysql": "SQL",
    "postgresql": "SQL",
    "postgres": "SQL",
    "sqlite": "SQL",
    "tsql": "SQL",
    "ms excel": "Excel",
    "microsoft excel": "Excel",
    "spreadsheets": "Excel",
    "excel": "Excel",
    "power bi": "Power BI",
    "powerbi": "Power BI",
    "ms power bi": "Power BI",
    "tableau": "Tableau",
    "statistics": "Statistics",
    "basic statistics": "Statistics",
    "probability": "Statistics",
    "statistical analysis": "Statistics",
    "data visualization": "Data Visualization",
    "data viz": "Data Visualization",
    "matplotlib": "Data Visualization",
    "seaborn": "Data Visualization",
    "plotly": "Data Visualization",
    "pandas": "Pandas",
    "numpy": "Pandas",
    "scikit-learn": "Scikit-learn",
    "sklearn": "Scikit-learn",
    "machine learning": "Machine Learning",
    "ml": "Machine Learning",
    "deep learning": "Deep Learning",
    "pytorch": "Deep Learning",
    "tensorflow": "Deep Learning",
    "javascript": "JavaScript",
    "js": "JavaScript",
    "es6": "JavaScript",
    "typescript": "TypeScript",
    "ts": "TypeScript",
    "react": "React",
    "reactjs": "React",
    "react.js": "React",
    "html": "HTML/CSS",
    "css": "HTML/CSS",
    "html/css": "HTML/CSS",
    "html5": "HTML/CSS",
    "css3": "HTML/CSS",
    "tailwind": "Tailwind CSS",
    "tailwind css": "Tailwind CSS",
    "tailwindcss": "Tailwind CSS",
    "node": "Node.js",
    "nodejs": "Node.js",
    "node.js": "Node.js",
    "express": "APIs",
    "fastapi": "FastAPI",
    "rest api": "APIs",
    "rest apis": "APIs",
    "apis": "APIs",
    "api": "APIs",
    "git": "Git",
    "github": "Git",
    "docker": "Docker",
    "containers": "Docker",
    "linux": "Linux",
    "bash": "Linux",
    "java": "Java",
    "spring boot": "Spring Boot",
    "springboot": "Spring Boot",
    "mongodb": "MongoDB",
    "mongo": "MongoDB",
    "aws": "Cloud",
    "azure": "Cloud",
    "gcp": "Cloud",
    "cloud": "Cloud",
    "ci/cd": "CI/CD",
    "github actions": "CI/CD",
    "jenkins": "CI/CD",
    "networking": "Networking",
    "tcp/ip": "Networking",
    "cybersecurity": "Cybersecurity",
    "owasp": "Cybersecurity",
    "network security": "Cybersecurity",
    "react native": "React Native",
    "react-native": "React Native",
    "flutter": "Flutter",
    "dart": "Flutter",
    "kubernetes": "Kubernetes",
    "k8s": "Kubernetes",
    "terraform": "Terraform",
    "iac": "Terraform",
    "kotlin": "Kotlin",
    "swift": "Swift",
    "c++": "C++",
    "cpp": "C++",
}

EVIDENCE_CONFIDENCE_BASE: Dict[EvidenceCategory, int] = {
    "Self-reported": 28,
    "Resume evidence": 52,
    "Project evidence": 74,
    "Assessment verified": 88,
}

STATUS_RANK: Dict[VerificationStatus, int] = {
    "unverified": 0,
    "resume_claimed": 1,
    "project_supported": 2,
    "assessment_verified": 3,
}


def normalize_skill_name(raw: str) -> str:
    cleaned = re.sub(r"\s+", " ", raw.strip())
    if not cleaned:
        return ""
    lower = cleaned.lower()
    if lower in SKILL_ALIASES:
        return SKILL_ALIASES[lower]
    # Keep sensible casing for multi-word skills
    if cleaned.isupper() and len(cleaned) <= 5:
        return cleaned
    return " ".join(w if w.isupper() else w.capitalize() for w in cleaned.split(" "))


def compute_verification_status(sources: Iterable[EvidenceCategory]) -> VerificationStatus:
    src_set = set(sources)
    if "Assessment verified" in src_set:
        return "assessment_verified"
    if "Project evidence" in src_set:
        return "project_supported"
    if "Resume evidence" in src_set:
        return "resume_claimed"
    return "unverified"


def compute_confidence(
    evidence_items: List[SkillEvidenceItem], assessment_score: Optional[float] = None
) -> int:
    if not evidence_items:
        return 20
    sources = {item.source for item in evidence_items}
    best_base = max(EVIDENCE_CONFIDENCE_BASE.get(s, 25) for s in sources)
    # Multi-source corroboration bonus (+6 per additional distinct source)
    corroboration_bonus = max(0, (len(sources) - 1) * 7)
    strength_bonus = 0
    for item in evidence_items:
        if item.strength == "strong":
            strength_bonus = max(strength_bonus, 6)
    score = best_base + corroboration_bonus + strength_bonus
    if assessment_score is not None:
        # Modulate confidence slightly by how consistent the assessment score was
        score = int(round(0.75 * score + 0.25 * min(98, max(35, assessment_score))))
    return max(15, min(98, score))


def merge_skill_record(
    existing: Optional[SkillRecord],
    skill_name: str,
    evidence: SkillEvidenceItem,
    proficiency_hint: Optional[float] = None,
    assessment_score: Optional[float] = None,
) -> SkillRecord:
    canonical = normalize_skill_name(skill_name)
    now = utc_now_iso()

    if existing is None:
        sources: List[EvidenceCategory] = [evidence.source]
        items = [evidence]
        prof = proficiency_hint if proficiency_hint is not None else (
            1.8 if evidence.source == "Self-reported" else 2.5
        )
        prof = round(max(0.5, min(5.0, prof)), 1)
        conf = compute_confidence(items, assessment_score)
        return SkillRecord(
            name=canonical,
            normalized_name=canonical.lower(),
            proficiency=prof,
            confidence=conf,
            evidence_sources=sources,
            evidence_items=items,
            verification_status=compute_verification_status(sources),
            assessment_score=assessment_score,
            last_updated=now,
        )

    items = list(existing.evidence_items)
    # Avoid exact duplicate descriptions from the same source
    if not any(
        i.source == evidence.source and i.description.strip().lower() == evidence.description.strip().lower()
        for i in items
    ):
        items.append(evidence)

    sources = list(dict.fromkeys([*existing.evidence_sources, evidence.source]))

    # Update proficiency carefully: assessment overrides/updates strongly; project evidence boosts gently
    new_prof = existing.proficiency
    if proficiency_hint is not None:
        if evidence.source == "Assessment verified":
            new_prof = round(max(0.5, min(5.0, 0.3 * existing.proficiency + 0.7 * proficiency_hint)), 1)
        elif evidence.source == "Project evidence":
            new_prof = round(max(existing.proficiency, min(5.0, proficiency_hint)), 1)
        else:
            new_prof = round(max(existing.proficiency, proficiency_hint), 1)

    merged_assessment_score = (
        assessment_score if assessment_score is not None else existing.assessment_score
    )
    conf = compute_confidence(items, merged_assessment_score)

    return SkillRecord(
        name=existing.name,
        normalized_name=existing.normalized_name,
        proficiency=new_prof,
        confidence=conf,
        evidence_sources=sources,
        evidence_items=items,
        verification_status=compute_verification_status(sources),
        assessment_score=merged_assessment_score,
        last_updated=now,
    )
