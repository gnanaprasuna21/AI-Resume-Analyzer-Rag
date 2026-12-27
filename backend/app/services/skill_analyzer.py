"""Skill extraction, categorization, and deterministic resume feedback."""

from __future__ import annotations

import re

from app.data.roles_catalog import (
    SKILL_ALIASES,
    SKILL_CATEGORIES,
    get_skill_category_map,
    normalize_skill,
)
from app.models.schemas import ParsedResume, ResumeAnalysisFeedback, RoleRecommendation


def _term_pattern(term: str) -> re.Pattern[str]:
    """Build a boundary-aware regex that handles symbols like C++, C#, Node.js, CI/CD."""
    escaped = re.escape(term)
    # Single-letter skill "R" needs stricter matching to avoid false positives.
    if term == "R":
        return re.compile(r"(?<![A-Za-z0-9_/.-])R(?![A-Za-z0-9_+#.-])")
    # Avoid matching "Go" inside normal lowercase prose like "go to"
    if term == "Go":
        return re.compile(r"(?<![A-Za-z0-9_])Go(?:\s+(?:lang|programming|developer|backend)|[,/|);:])")
    return re.compile(rf"(?<![A-Za-z0-9]){escaped}(?![A-Za-z0-9])", re.IGNORECASE)


# Pre-compile patterns once at module load.
_CATEGORY_MAP = get_skill_category_map()
_CANONICAL_PATTERNS: list[tuple[str, re.Pattern[str]]] = [
    (skill, _term_pattern(skill)) for skill in _CATEGORY_MAP.keys()
]
_ALIAS_PATTERNS: list[tuple[str, str, re.Pattern[str]]] = [
    (alias, canonical, _term_pattern(alias)) for alias, canonical in SKILL_ALIASES.items()
]


def extract_and_categorize_skills(text: str) -> tuple[list[str], dict[str, list[str]]]:
    """Extract canonical skills from text and group them by category."""
    found: set[str] = set()

    for canonical, pattern in _CANONICAL_PATTERNS:
        if pattern.search(text):
            found.add(canonical)

    for _alias, canonical, pattern in _ALIAS_PATTERNS:
        if pattern.search(text):
            found.add(canonical)

    categorized: dict[str, list[str]] = {}
    ordered_skills: list[str] = []
    for category, category_skills in SKILL_CATEGORIES.items():
        matched_in_cat = [skill for skill in category_skills if skill in found]
        if matched_in_cat:
            categorized[category] = matched_in_cat
            ordered_skills.extend(matched_in_cat)

    return ordered_skills, categorized


def categorize_skill_list(raw_skills: list[str]) -> tuple[list[str], dict[str, list[str]]]:
    """Normalize and categorize an explicit list of skills supplied via API JSON."""
    seen: set[str] = set()
    normalized: list[str] = []
    categorized: dict[str, list[str]] = {}

    for item in raw_skills:
        skill = normalize_skill(item)
        if not skill:
            continue
        key = skill.lower()
        if key in seen:
            continue
        seen.add(key)
        normalized.append(skill)
        category = _CATEGORY_MAP.get(skill, "Other Skills")
        categorized.setdefault(category, []).append(skill)

    return normalized, categorized


def analyze_resume_feedback(
    parsed_resume: ParsedResume,
    recommendations: list[RoleRecommendation],
) -> ResumeAnalysisFeedback:
    """Generate transparent, rule-based strengths, gaps, and suggestions."""
    strengths: list[str] = []
    improvements: list[str] = []
    missing_sections: list[str] = []

    skill_count = len(parsed_resume.skills)
    top_role = recommendations[0] if recommendations else None

    # Contact & identity checks
    if not parsed_resume.candidate_name:
        missing_sections.append("Candidate name was not clearly detected at the top of the resume.")
    if not parsed_resume.email:
        missing_sections.append("Email address was not found.")
        improvements.append("Add a professional email address near the top of your resume.")
    if not parsed_resume.phone:
        missing_sections.append("Phone number was not found.")

    # Section checks
    if parsed_resume.education:
        strengths.append("Education background is clearly included.")
    else:
        missing_sections.append("Education section was not clearly detected.")
        improvements.append("Add a dedicated Education section with degree, institution, and graduation year.")

    if parsed_resume.experience or parsed_resume.internships:
        strengths.append("Practical work or internship experience is present.")
    else:
        missing_sections.append("Work experience / internships section was not detected.")
        improvements.append("Add relevant internships, freelance work, or academic experience with measurable impact.")

    if parsed_resume.projects:
        strengths.append(f"Hands-on project section detected ({len(parsed_resume.projects)} line items).")
    else:
        missing_sections.append("Projects section was not clearly detected.")
        improvements.append("Add 2–3 portfolio projects describing the problem, tech stack, and outcome.")

    if parsed_resume.certifications:
        strengths.append("Certifications section strengthens credibility.")

    # Skills checks
    if skill_count >= 10:
        strengths.append(f"Strong breadth of recognized skills ({skill_count} skills identified across {len(parsed_resume.categorized_skills)} categories).")
    elif skill_count >= 5:
        strengths.append(f"Good foundational skill set ({skill_count} skills identified).")
    elif skill_count > 0:
        improvements.append(f"Only {skill_count} recognized skills were detected. Expand your Skills section with specific tools, frameworks, and libraries.")
    else:
        missing_sections.append("Skills section could not be matched against the skill taxonomy.")
        improvements.append("Include a dedicated Technical Skills section listing languages, frameworks, databases, and tools.")

    # Top role gap insights
    missing_skills: list[str] = []
    if top_role:
        missing_skills = top_role.missing_skills[:8]
        if top_role.skill_coverage_percent >= 70:
            strengths.append(
                f"High required-skill coverage ({top_role.skill_coverage_percent:.1f}%) for {top_role.role_name}."
            )
        elif top_role.missing_skills:
            improvements.append(
                f"To raise your {top_role.role_name} skill coverage ({top_role.skill_coverage_percent:.1f}%), consider learning: "
                + ", ".join(top_role.missing_skills[:4])
                + "."
            )

    if not strengths:
        strengths.append("Resume text was successfully extracted and is ready for further refinement.")

    if not improvements:
        improvements.append("Quantify achievements with metrics (e.g., latency reduced, accuracy improved, users served).")

    # Honest, fact-based summary
    role_summary = (
        f" The closest rule-based match is {top_role.role_name} ({top_role.skill_coverage_percent:.1f}% required skill coverage)."
        if top_role
        else ""
    )
    summary = (
        f"Rule-based analysis extracted {skill_count} recognized skills across "
        f"{len(parsed_resume.categorized_skills)} categories.{role_summary} "
        "Note: Skill coverage measures overlap with listed role requirements, not hiring probability. "
        "AI-powered Gemini analysis and RAG retrieval will be layered on in Phases 3–4."
    )

    return ResumeAnalysisFeedback(
        summary=summary,
        strengths=strengths,
        missing_skills=missing_skills,
        improvement_suggestions=improvements,
        missing_or_unclear_sections=missing_sections,
        analysis_mode="rule_based",
    )
