"""Deterministic career recommendation and rule-based Q&A service."""

from __future__ import annotations

from typing import Optional

from app.data.roles_catalog import ROLE_CATALOG, RoleDefinition, normalize_skill
from app.models.schemas import CareerQuestionResponse, RoleRecommendation


def calculate_skill_coverage(matched_count: int, total_required: int) -> float:
    """Deterministic formula: (matched required skills / total required skills) * 100."""
    if total_required <= 0:
        return 0.0
    return round((matched_count / total_required) * 100.0, 2)


def _check_keyword_alignment(lines: list[str], keywords: list[str], label: str) -> tuple[bool, str]:
    """Check whether education or experience text mentions relevant domain keywords."""
    if not lines:
        return False, f"No {label.lower()} details provided for alignment check."
    joined = " ".join(lines).lower()
    matched = [kw for kw in keywords if kw in joined]
    if matched:
        preview = ", ".join(matched[:3])
        return True, f"Relevant {label.lower()} terms detected ({preview})."
    return False, f"{label} details were provided, but no strong role-specific keywords were detected."


def recommend_roles(
    skills: list[str],
    education: list[str] | None = None,
    experience: list[str] | None = None,
    top_k: int = 5,
) -> list[RoleRecommendation]:
    """Score and rank career roles transparently using extracted facts."""
    normalized_set = {normalize_skill(skill).lower() for skill in skills if skill and skill.strip()}
    education_lines = education or []
    experience_lines = experience or []

    scored: list[tuple[tuple[float, int, int, int], RoleRecommendation]] = []

    for role in ROLE_CATALOG:
        required = role["required_skills"]
        preferred = role["preferred_skills"]

        matched_required = [skill for skill in required if skill.lower() in normalized_set]
        missing_required = [skill for skill in required if skill.lower() not in normalized_set]
        matched_preferred = [skill for skill in preferred if skill.lower() in normalized_set]

        coverage = calculate_skill_coverage(len(matched_required), len(required))
        edu_match, edu_note = _check_keyword_alignment(
            education_lines, role["education_keywords"], "Education"
        )
        exp_match, exp_note = _check_keyword_alignment(
            experience_lines, role["experience_keywords"], "Experience"
        )

        if matched_required:
            explanation = (
                f"Matches {len(matched_required)} of {len(required)} core required skills "
                f"({', '.join(matched_required)})"
            )
            if matched_preferred:
                explanation += f" plus preferred skills ({', '.join(matched_preferred[:4])})"
            explanation += ". This is a skill coverage comparison, not a guarantee of hiring."
        else:
            explanation = (
                f"Currently matches 0 of {len(required)} core required skills for {role['role_name']}. "
                "Start with the missing foundational skills listed below if you want to target this role."
            )

        recommendation = RoleRecommendation(
            role_id=role["role_id"],
            role_name=role["role_name"],
            description=role["description"],
            skill_coverage_percent=coverage,
            matched_skills=matched_required,
            missing_skills=missing_required,
            matched_preferred_skills=matched_preferred,
            recommended_next_steps=role["next_steps"],
            suitability_explanation=explanation,
            education_alignment=edu_note,
            experience_alignment=exp_note,
        )

        sort_key = (
            coverage,
            len(matched_preferred),
            1 if exp_match else 0,
            1 if edu_match else 0,
        )
        scored.append((sort_key, recommendation))

    scored.sort(key=lambda item: item[0], reverse=True)
    return [item[1] for item in scored[:top_k]]


def _find_matching_roles(text: str) -> list[RoleDefinition]:
    lowered = text.lower()
    matches: list[RoleDefinition] = []
    for role in ROLE_CATALOG:
        if role["role_name"].lower() in lowered or role["role_id"].replace("_", " ") in lowered:
            matches.append(role)
    return matches


def answer_career_question_rule_based(
    question: str,
    skills: list[str] | None = None,
    target_role: Optional[str] = None,
) -> CareerQuestionResponse:
    """Provide honest, catalog-grounded Q&A before Phase 3–4 RAG + Gemini integration."""
    q_lower = question.lower().strip()
    candidate_skills = skills or []
    sources: list[str] = ["roles_catalog (Phase 2 rule-based catalog)"]

    mentioned_roles = _find_matching_roles(f"{question} {target_role or ''}")

    # Difference / comparison between two roles
    if ("difference" in q_lower or "compare" in q_lower or " vs " in q_lower) and len(mentioned_roles) >= 2:
        r1, r2 = mentioned_roles[0], mentioned_roles[1]
        r1_only = [s for s in r1["required_skills"] if s not in r2["required_skills"]]
        r2_only = [s for s in r2["required_skills"] if s not in r1["required_skills"]]
        shared = [s for s in r1["required_skills"] if s in r2["required_skills"]]
        answer = (
            f"**{r1['role_name']} vs {r2['role_name']}**\n\n"
            f"- **{r1['role_name']}**: {r1['description']}\n"
            f"- **{r2['role_name']}**: {r2['description']}\n"
            f"- **Shared core skills**: {', '.join(shared) if shared else 'None listed'}\n"
            f"- **Unique to {r1['role_name']}**: {', '.join(r1_only) if r1_only else 'None listed'}\n"
            f"- **Unique to {r2['role_name']}**: {', '.join(r2_only) if r2_only else 'None listed'}"
        )
        return CareerQuestionResponse(answer=answer, sources=sources, mode="rule_based_phase2")

    # Best matching role based on supplied skills
    if ("match" in q_lower or "which job" in q_lower or "which role" in q_lower or "suitable" in q_lower) and candidate_skills:
        recs = recommend_roles(skills=candidate_skills, top_k=3)
        lines = [
            f"- **{r.role_name}**: {r.skill_coverage_percent:.1f}% skill coverage "
            f"(matched: {', '.join(r.matched_skills) if r.matched_skills else 'none'}; "
            f"missing: {', '.join(r.missing_skills[:3]) if r.missing_skills else 'none'})"
            for r in recs
        ]
        answer = "Based on the skills extracted from your resume, the top rule-based matches are:\n\n" + "\n".join(lines)
        return CareerQuestionResponse(answer=answer, sources=sources, mode="rule_based_phase2")

    # Specific role skills / roadmap inquiry
    if mentioned_roles:
        role = mentioned_roles[0]
        rec = recommend_roles(skills=candidate_skills, top_k=len(ROLE_CATALOG))
        matched_rec = next((r for r in rec if r.role_id == role["role_id"]), None)
        missing_note = ""
        if candidate_skills and matched_rec:
            missing_note = (
                f"\n- **Your current skill coverage**: {matched_rec.skill_coverage_percent:.1f}%"
                f"\n- **Missing core skills**: {', '.join(matched_rec.missing_skills) if matched_rec.missing_skills else 'None!'}"
            )
        answer = (
            f"**{role['role_name']}**\n\n"
            f"{role['description']}\n"
            f"- **Required skills**: {', '.join(role['required_skills'])}\n"
            f"- **Preferred skills**: {', '.join(role['preferred_skills'])}"
            f"{missing_note}\n"
            f"- **Suggested next steps**: {'; '.join(role['next_steps'])}"
        )
        return CareerQuestionResponse(answer=answer, sources=sources, mode="rule_based_phase2")

    # General resume improvement guidance
    if "improve" in q_lower and "resume" in q_lower:
        answer = (
            "Key ways to strengthen a technical resume:\n"
            "- List specific languages, frameworks, databases, and tools in a dedicated Skills section.\n"
            "- Include 2–3 projects explaining the problem, tech stack, and measurable results.\n"
            "- Highlight internships, certifications, and GitHub links where available.\n"
            "- Ensure the PDF is text-based (not scanned) so automated parsers can read it."
        )
        return CareerQuestionResponse(answer=answer, sources=sources, mode="rule_based_phase2")

    # Honest fallback when Phase 2 rule-based catalog lacks full answer
    role_names = ", ".join(r["role_name"] for r in ROLE_CATALOG)
    answer = (
        "Phase 2 uses a lightweight rule-based career catalog (ChromaDB RAG and Gemini AI will be connected in Phases 3–4). "
        f"Right now I can compare or explain these roles: {role_names}, match roles to your resume skills, "
        "or share general resume improvement tips."
    )
    return CareerQuestionResponse(answer=answer, sources=sources, mode="rule_based_phase2")
