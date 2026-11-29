import io
import re
from pathlib import Path
from typing import Any, Dict, List, Tuple

from docx import Document
from pypdf import PdfReader

try:
    import fitz  # PyMuPDF
except ImportError:
    fitz = None

from app.core.config import get_settings
from app.utils.skills_normalizer import normalize_skill_name


TECH_PATTERNS: Dict[str, Tuple[str, ...]] = {
    "Python": (r"\bpython\b",),
    "JavaScript": (r"\bjavascript\b", r"\bjs\b"),
    "TypeScript": (r"\btypescript\b", r"\bts\b"),
    "Java": (r"\bjava\b(?!script)",),
    "C++": (r"\bc\+\+\b", r"\bcpp\b"),
    "C": (r"(?<![a-zA-Z0-9])c(?:\s+language|\s*,|\s*\)|$)",),
    "Go": (r"\bgolang\b", r"\bgo\b"),
    "SQL": (r"\bsql\b", r"\bmysql\b", r"\bpostgresql\b", r"\bsqlite\b"),
    "HTML/CSS": (r"\bhtml5?\b", r"\bcss3?\b"),
    "React": (r"\breact(?:\.js|js)?\b",),
    "Next.js": (r"\bnext\.?js\b",),
    "Node.js": (r"\bnode\.?js\b", r"\bnodejs\b"),
    "Express": (r"\bexpress(?:\.js)?\b",),
    "FastAPI": (r"\bfastapi\b",),
    "Django": (r"\bdjango\b",),
    "Flask": (r"\bflask\b",),
    "Tailwind CSS": (r"\btailwind(?:\s*css)?\b",),
    "MongoDB": (r"\bmongodb\b",),
    "PostgreSQL": (r"\bpostgresql\b", r"\bpostgres\b"),
    "SQLite": (r"\bsqlite\b",),
    "Redis": (r"\bredis\b",),
    "Machine Learning": (r"\bmachine\s+learning\b",),
    "Deep Learning": (r"\bdeep\s+learning\b",),
    "PyTorch": (r"\bpytorch\b",),
    "TensorFlow": (r"\btensorflow\b",),
    "Scikit-learn": (r"\bscikit-learn\b", r"\bsklearn\b"),
    "Pandas": (r"\bpandas\b",),
    "NumPy": (r"\bnumpy\b",),
    "NLP": (r"\bnlp\b", r"\bnatural\s+language\s+processing\b"),
    "Docker": (r"\bdocker\b",),
    "Kubernetes": (r"\bkubernetes\b", r"\bk8s\b"),
    "AWS": (r"\baws\b", r"\bamazon\s+web\s+services\b"),
    "GCP": (r"\bgcp\b", r"\bgoogle\s+cloud\b"),
    "Linux": (r"\blinux\b", r"\bubuntu\b"),
    "Git": (r"\bgit\b",),
    "REST APIs": (r"\brest\s+apis?\b", r"\brestful\b"),
    "GraphQL": (r"\bgraphql\b",),
    "Power BI": (r"\bpower\s*bi\b",),
    "Tableau": (r"\btableau\b",),
    "Cybersecurity": (r"\bcybersecurity\b", r"\bowasp\b", r"\bpenetration\s+testing\b"),
}


SECTION_KEYWORDS: Dict[str, Tuple[str, ...]] = {
    "education": ("education", "university", "college", "b.tech", "b.e.", "b.sc", "m.tech", "cgpa", "gpa"),
    "experience": ("experience", "internship", "intern", "software engineer", "developer at", "worked at"),
    "projects": ("projects", "project:", "built ", "developed ", "github.com/"),
    "certifications": ("certification", "certified", "certificate", "coursera", "udemy", "aws certified"),
    "achievements": ("achievement", "award", "winner", "finalist", "rank ", "scholarship"),
    "hackathons": ("hackathon", "competition", "contest", "icpc", "smart india"),
    "leadership": ("leadership", "president", "lead ", "coordinator", "mentor", "volunteer", "club"),
}


def extract_resume_structured_signals(cleaned_text: str) -> Dict[str, Any]:
    """Deterministically extract verifiable factual hints from resume text without logging PII."""
    lower = cleaned_text.lower()
    detected_techs: List[str] = []
    for canonical, patterns in TECH_PATTERNS.items():
        if any(re.search(pat, lower) for pat in patterns):
            detected_techs.append(normalize_skill_name(canonical) or canonical)

    lines = [ln.strip() for ln in cleaned_text.splitlines() if ln.strip()]
    top_line = lines[0][:80] if lines else ""
    has_email = bool(re.search(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}", cleaned_text))
    has_phone = bool(re.search(r"(\+?\d[\d\s\-().]{8,}\d)", cleaned_text))
    has_github_link = "github.com/" in lower
    has_linkedin_link = "linkedin.com/" in lower

    section_hits: Dict[str, List[str]] = {}
    for sec, kws in SECTION_KEYWORDS.items():
        matched_lines = [
            ln[:180]
            for ln in lines
            if any(kw in ln.lower() for kw in kws)
        ]
        section_hits[sec] = matched_lines[:6]

    return {
        "header_preview": top_line if "@" not in top_line else "",
        "contact_indicators": {
            "email_detected": has_email,
            "phone_detected": has_phone,
            "github_link_detected": has_github_link,
            "linkedin_link_detected": has_linkedin_link,
        },
        "detected_technologies": list(dict.fromkeys(detected_techs)),
        "section_evidence_lines": section_hits,
    }


class ResumeParseError(ValueError):
    """Raised when an uploaded resume cannot be validated or parsed."""


def extract_text_from_resume(filename: str, content: bytes) -> Tuple[str, int]:
    """Validate file type/size and extract plain text from PDF or DOCX bytes."""
    settings = get_settings()

    if not filename:
        raise ResumeParseError("Missing filename.")

    ext = Path(filename).suffix.lower()
    if ext not in {".pdf", ".docx"}:
        raise ResumeParseError(
            f"Unsupported resume format '{ext}'. Please upload a .pdf or .docx file."
        )

    if len(content) == 0:
        raise ResumeParseError("Uploaded file is empty.")

    if len(content) > settings.max_resume_bytes:
        raise ResumeParseError(
            f"File exceeds maximum size of {settings.MAX_RESUME_SIZE_MB} MB."
        )

    text = ""
    if ext == ".pdf":
        try:
            if fitz is not None:
                with fitz.open(stream=content, filetype="pdf") as doc:
                    text = "\n".join(page.get_text("text") for page in doc)
            else:
                reader = PdfReader(io.BytesIO(content))
                text = "\n".join((page.extract_text() or "") for page in reader.pages)
        except Exception as exc:
            raise ResumeParseError(f"Failed to read PDF file: {exc}") from exc
    elif ext == ".docx":
        try:
            doc = Document(io.BytesIO(content))
            parts = [p.text for p in doc.paragraphs if p.text.strip()]
            for table in doc.tables:
                for row in table.rows:
                    row_text = " | ".join(cell.text.strip() for cell in row.cells if cell.text.strip())
                    if row_text:
                        parts.append(row_text)
            text = "\n".join(parts)
        except Exception as exc:
            raise ResumeParseError(f"Failed to read DOCX file: {exc}") from exc

    cleaned = "\n".join(line.strip() for line in text.splitlines() if line.strip())
    if len(cleaned) < 40:
        raise ResumeParseError(
            "Could not extract enough readable text from the resume. "
            "If this is a scanned image PDF, please upload a text-based PDF or DOCX."
        )

    return cleaned, len(cleaned)
