"""Rule-based resume parser to extract structured facts without inventing data."""

from __future__ import annotations

import re
from typing import Optional

from app.data.roles_catalog import SKILL_ALIASES, get_all_canonical_skills
from app.models.schemas import ParsedResume
from app.services.skill_analyzer import extract_and_categorize_skills

_KNOWN_SKILL_WORDS: set[str] = {
    word.lower()
    for term in (*get_all_canonical_skills(), *SKILL_ALIASES.keys())
    for word in re.findall(r"[A-Za-z]+", term)
}

EMAIL_REGEX = re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b")
PHONE_REGEX = re.compile(r"(?<!\w)(?:\+?\d{1,3}[\s.-]?)?(?:\(?\d{3,5}\)?[\s.-]?)?\d{3,5}[\s.-]?\d{4}(?!\w)")

SECTION_HEADERS: dict[str, list[str]] = {
    "summary": ["summary", "objective", "profile", "about me", "professional summary", "career objective"],
    "skills": ["skills", "technical skills", "core competencies", "technologies", "tech stack", "tools and technologies"],
    "education": ["education", "academic background", "academics", "qualifications"],
    "experience": ["experience", "work experience", "employment", "professional experience", "work history"],
    "internships": ["internships", "internship", "internship experience"],
    "projects": ["projects", "academic projects", "personal projects", "key projects", "selected projects"],
    "certifications": ["certifications", "certificates", "licenses", "licenses and certifications", "courses"],
    "other": ["achievements", "awards", "languages", "hobbies", "interests", "references", "publications", "volunteer"],
}

# Pre-build header lookup sorted by phrase length for reliable matching.
_HEADER_MAP: dict[str, str] = {}
for section_name, phrases in SECTION_HEADERS.items():
    for phrase in phrases:
        _HEADER_MAP[phrase] = section_name


def _detect_section_header(line: str) -> Optional[str]:
    """Return canonical section name if a line looks like a resume section heading."""
    cleaned = re.sub(r"[:|\-–—•*]+", " ", line.strip().lower())
    cleaned = " ".join(cleaned.split())
    if not cleaned or len(cleaned) > 45:
        return None
    if cleaned in _HEADER_MAP:
        return _HEADER_MAP[cleaned]
    return None


def _extract_email(text: str) -> Optional[str]:
    match = EMAIL_REGEX.search(text)
    return match.group(0) if match else None


def _extract_phone(text: str) -> Optional[str]:
    for match in PHONE_REGEX.finditer(text):
        candidate = match.group(0).strip()
        digits = re.sub(r"\D", "", candidate)
        # Filter out short numbers or year ranges (e.g., 2020-2024)
        if 10 <= len(digits) <= 15:
            return candidate
    return None


def _extract_candidate_name(lines: list[str], email: Optional[str]) -> Optional[str]:
    """Best-effort name detection from the top header lines of a resume."""
    blocked_words = {
        "resume",
        "curriculum",
        "vitae",
        "cv",
        "summary",
        "profile",
        "objective",
        "email",
        "phone",
        "mobile",
        "linkedin",
        "github",
        "portfolio",
        "address",
        "http",
        "https",
        "skills",
        "education",
        "experience",
    }

    for line in lines[:6]:
        stripped = line.strip()
        if not stripped:
            continue
        if _detect_section_header(stripped):
            continue
        if email and email in stripped:
            continue
        if "@" in stripped or "http" in stripped.lower() or "www." in stripped.lower():
            continue
        if any(char.isdigit() for char in stripped):
            continue
        words = re.findall(r"[A-Za-z][A-Za-z.'-]*", stripped)
        if 1 < len(words) <= 4:
            lowered_words = {w.lower() for w in words}
            if lowered_words & blocked_words:
                continue
            # Avoid treating a line made purely of known technical skill words as a person's name.
            if lowered_words.issubset(_KNOWN_SKILL_WORDS):
                continue
            if len(stripped) <= 45:
                return stripped.title() if stripped.isupper() else stripped
    return None


def _split_into_sections(lines: list[str]) -> dict[str, list[str]]:
    """Group non-empty lines under detected resume sections."""
    sections: dict[str, list[str]] = {}
    current_section: Optional[str] = None

    for raw_line in lines:
        line = raw_line.strip()
        if not line:
            continue
        header = _detect_section_header(line)
        if header:
            current_section = header
            sections.setdefault(current_section, [])
            continue
        if current_section:
            # Remove leading bullet glyphs cleanly
            normalized_line = re.sub(r"^[•▪◦‣\-*]+\s*", "", line).strip()
            if normalized_line:
                sections[current_section].append(normalized_line)

    return sections


def _limit_items(items: list[str], max_items: int = 25) -> list[str]:
    """Deduplicate while preserving order and cap length for clean API responses."""
    seen: set[str] = set()
    result: list[str] = []
    for item in items:
        key = item.lower()
        if key not in seen:
            seen.add(key)
            result.append(item)
        if len(result) >= max_items:
            break
    return result


def parse_resume_text(text: str) -> ParsedResume:
    """Parse extracted resume text into structured facts."""
    lines = text.splitlines()
    email = _extract_email(text)
    phone = _extract_phone(text)
    candidate_name = _extract_candidate_name(lines, email)
    sections = _split_into_sections(lines)

    skills, categorized_skills = extract_and_categorize_skills(text)

    # Also detect internship mentions inside the experience section if no dedicated heading exists.
    experience_items = _limit_items(sections.get("experience", []))
    internship_items = _limit_items(sections.get("internships", []))
    if not internship_items:
        internship_items = [line for line in experience_items if "intern" in line.lower()][:10]

    return ParsedResume(
        candidate_name=candidate_name,
        email=email,
        phone=phone,
        education=_limit_items(sections.get("education", [])),
        experience=experience_items,
        internships=internship_items,
        projects=_limit_items(sections.get("projects", [])),
        certifications=_limit_items(sections.get("certifications", [])),
        skills=skills,
        categorized_skills=categorized_skills,
    )
