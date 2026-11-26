"""
SocioSolve — Rule-Based Challenge & University Matching Engine
Module: universities.services.matching

Deterministic, explainable matching service calculating institutional alignment
against societal challenge requirements using database records.
Zero external AI APIs or hardcoded heuristics.
"""

import re
from typing import Dict, List, Any, Optional

from challenges.models import Challenge
from universities.models import UniversityProfile, Department, UniversityExpertise


# Common English stopwords to ignore during semantic token analysis
STOPWORDS = {
    'the', 'and', 'in', 'of', 'to', 'for', 'a', 'an', 'with', 'on', 'at', 'by',
    'from', 'as', 'is', 'are', 'was', 'were', 'or', 'be', 'this', 'that', 'which',
    'it', 'its', 'into', 'over', 'after', 'such', 'than', 'our', 'their', 'under'
}

# Generic institutional/academic packaging terms that must not inflate domain matching
GENERIC_ACADEMIC_TERMS = {
    'department', 'faculty', 'school', 'division', 'center', 'centre', 'studies',
    'institute', 'institution', 'college', 'unit', 'program', 'programme', 'office'
}

# Domain stems and semantic aliases for academic disciplines and societal challenges
DOMAIN_STEMS = {
    'agricultural': 'agriculture',
    'agronomy': 'agriculture',
    'farming': 'agriculture',
    'agro': 'agriculture',
    'crops': 'agriculture',
    'crop': 'agriculture',
    'soil': 'agriculture',
    'irrigation': 'water',
    'hydrology': 'water',
    'hydrological': 'water',
    'aquifer': 'water',
    'groundwater': 'water',
    'filtration': 'water',
    'photovoltaic': 'solar',
    'pv': 'solar',
    'biomass': 'energy',
    'renewable': 'energy',
    'electricity': 'energy',
    'power': 'energy',
    'medical': 'healthcare',
    'health': 'healthcare',
    'clinical': 'healthcare',
    'biomedical': 'healthcare',
    'diagnostic': 'healthcare',
    'sanitation': 'waste',
    'recycling': 'waste',
    'composting': 'waste',
    'circular': 'waste',
    'pedagogy': 'education',
    'learning': 'education',
    'pedagogical': 'education',
    'educational': 'education',
    'schooling': 'education',
    'stem': 'education',
    'embedded': 'iot',
    'sensors': 'iot',
    'telemetry': 'iot',
    'electronics': 'hardware',
}


def normalize_text(text: Optional[str]) -> str:
    """Normalizes text by lowercasing, stripping punctuation, and trimming whitespace."""
    if not text:
        return ""
    clean = re.sub(r'[^a-zA-Z0-9\s]', ' ', text.lower())
    return ' '.join(clean.split())


def extract_keywords(text: Optional[str], exclude_generic: bool = False) -> set:
    """
    Extracts normalized, non-stopword tokens and their canonical domain stems.
    If exclude_generic is True, strips generic packaging terms like 'department', 'faculty'.
    """
    norm = normalize_text(text)
    if not norm:
        return set()
    tokens = set()
    for word in norm.split():
        if word in STOPWORDS or len(word) < 2:
            continue
        if exclude_generic and word in GENERIC_ACADEMIC_TERMS:
            continue
        tokens.add(word)
        if word in DOMAIN_STEMS:
            tokens.add(DOMAIN_STEMS[word])
    return tokens


def calculate_match_score(university: Optional[UniversityProfile], challenge: Challenge) -> Dict[str, Any]:
    """
    Calculates rule-based alignment score (0 - 100) between a university and a challenge.

    Scoring System:
    - Category match: up to 40 points
    - Department match: up to 30 points
    - University expertise match: up to 20 points
    - Required skills match: up to 10 points
    Total maximum: 100 points.

    Guarantees:
    - Each component is evaluated against independent domain evidence.
    - Zero score if university has no registered departments and no registered expertise.
    - Total score never exceeds 100.
    - Provides a full explainable audit trail for every awarded point.
    """
    # 0. Missing University or Missing Academic Records Defense
    if not university:
        return _empty_score_dict("No university specified.", challenge)

    departments = list(university.departments.all())
    expertise_areas = list(university.expertise_areas.all())

    if not departments and not expertise_areas:
        return _empty_score_dict(f"No academic departments or expertise registered for {university.name}.", challenge)

    # 1. Challenge Target Profile
    challenge_cat_name = challenge.category.name if challenge.category else ""
    # Category domain keywords (e.g. 'agriculture', 'food', 'security' + stems)
    challenge_cat_keywords = extract_keywords(challenge_cat_name, exclude_generic=True)

    # Subject matter keywords from title, description, desired outcome
    challenge_text = f"{challenge.title} {challenge.description} {challenge.expected_solution}"
    challenge_keywords = extract_keywords(challenge_text, exclude_generic=True)

    # Required skills list
    raw_skills = [s.strip() for s in (challenge.required_skills or "").split(',') if s.strip()]
    normalized_skills = {s: extract_keywords(s, exclude_generic=True) for s in raw_skills}
    all_skill_keywords = set().union(*normalized_skills.values()) if normalized_skills else set()

    # 2. CATEGORY MATCH (Max: 40 points)
    # Evaluates whether the university possesses departments or expertise aligned with the challenge category.
    category_score = 0
    cat_matched_elements = []

    dept_domain_map = {d: extract_keywords(d.name, exclude_generic=True) for d in departments}
    exp_domain_map = {e: extract_keywords(f"{e.area_name} {e.description}", exclude_generic=True) for e in expertise_areas}

    for d, d_kw in dept_domain_map.items():
        overlap = challenge_cat_keywords & d_kw
        if overlap:
            cat_matched_elements.append(f"Department: {d.name} (matched: {', '.join(overlap)})")

    for e, e_kw in exp_domain_map.items():
        overlap = challenge_cat_keywords & e_kw
        if overlap:
            cat_matched_elements.append(f"Expertise: {e.area_name} (matched: {', '.join(overlap)})")

    if cat_matched_elements:
        category_score = 40
        cat_explanation = f"Direct alignment with category '{challenge_cat_name}' via {len(cat_matched_elements)} institutional asset(s)."
    else:
        category_score = 0
        cat_explanation = f"No department or expertise aligns with category '{challenge_cat_name}'."

    # 3. DEPARTMENT MATCH (Max: 30 points)
    # Matches specific departmental domains against challenge subject matter and skills
    dept_matches = []
    department_score = 0
    dept_target_keywords = challenge_keywords | all_skill_keywords

    for dept, d_kw in dept_domain_map.items():
        overlap = d_kw & dept_target_keywords
        if overlap:
            dept_matches.append({
                'department_name': dept.name,
                'matched_terms': sorted(list(overlap))[:3]
            })

    if dept_matches:
        if len(dept_matches) >= 2:
            department_score = 30
        else:
            department_score = 20
    else:
        department_score = 0

    # 4. UNIVERSITY EXPERTISE MATCH (Max: 20 points)
    # Matches specialized laboratory and research expertise records against problem requirements
    expertise_matches = []
    expertise_score = 0

    for exp, e_kw in exp_domain_map.items():
        overlap = e_kw & dept_target_keywords
        if overlap:
            expertise_matches.append({
                'area_name': exp.area_name,
                'department': exp.department.name if exp.department else "General University",
                'matched_terms': sorted(list(overlap))[:3]
            })

    if expertise_matches:
        if len(expertise_matches) >= 2:
            expertise_score = 20
        else:
            expertise_score = 12
    else:
        expertise_score = 0

    # 5. REQUIRED SKILLS MATCH (Max: 10 points)
    # Evaluates explicit coverage of required skills against university keywords
    skills_matches = []
    missing_requirements = []
    all_uni_domain_keywords = set().union(*dept_domain_map.values()) | set().union(*exp_domain_map.values())

    for skill_name, skill_kws in normalized_skills.items():
        if skill_kws & all_uni_domain_keywords:
            skills_matches.append(skill_name)
        else:
            missing_requirements.append(skill_name)

    if raw_skills:
        skill_coverage_ratio = len(skills_matches) / len(raw_skills)
        skills_score = round(skill_coverage_ratio * 10)
    else:
        skills_score = 0

    # Total Score Calculation (Hard capped at 100)
    total_score = min(100, category_score + department_score + expertise_score + skills_score)

    summary = (
        f"Alignment Score: {total_score}/100. Category: {category_score}/40, "
        f"Departments: {department_score}/30, Expertise: {expertise_score}/20, Skills: {skills_score}/10."
    )

    return {
        'total_score': total_score,
        'category_score': category_score,
        'department_score': department_score,
        'expertise_score': expertise_score,
        'skills_score': skills_score,
        'category_match': {
            'matched': category_score > 0,
            'points': category_score,
            'explanation': cat_explanation,
            'elements': cat_matched_elements
        },
        'department_matches': dept_matches,
        'expertise_matches': expertise_matches,
        'skills_matches': skills_matches,
        'missing_requirements': missing_requirements,
        'summary': summary
    }


def _empty_score_dict(reason: str, challenge: Challenge) -> Dict[str, Any]:
    """Generates an authentic 0-score breakdown for institutions with no registered academic records."""
    raw_skills = [s.strip() for s in (challenge.required_skills or "").split(',') if s.strip()]
    return {
        'total_score': 0,
        'category_score': 0,
        'department_score': 0,
        'expertise_score': 0,
        'skills_score': 0,
        'category_match': {'matched': False, 'points': 0, 'explanation': reason, 'elements': []},
        'department_matches': [],
        'expertise_matches': [],
        'skills_matches': [],
        'missing_requirements': raw_skills,
        'summary': f"Zero Alignment (0/100): {reason}"
    }


def find_matching_universities(challenge: Challenge, limit: int = 10) -> List[Dict[str, Any]]:
    """Evaluates all registered universities against a challenge, sorted descending by match score."""
    universities = UniversityProfile.objects.prefetch_related('departments', 'expertise_areas').all()
    results = []

    for uni in universities:
        match_data = calculate_match_score(uni, challenge)
        results.append({
            'university': uni,
            'match_data': match_data,
            'score': match_data['total_score']
        })

    results.sort(
        key=lambda r: (
            r['score'],
            r['university'].verification_status == UniversityProfile.VerificationStatus.VERIFIED,
            r['university'].name
        ),
        reverse=True
    )
    return results[:limit]


def find_matching_challenges(university: Optional[UniversityProfile], limit: int = 10) -> List[Dict[str, Any]]:
    """Ranks eligible societal challenges for a university, sorted descending by score."""
    if not university:
        return []
    eligible_challenges = Challenge.objects.public_visible().select_related('category', 'submitter')
    results = []

    for ch in eligible_challenges:
        match_data = calculate_match_score(university, ch)
        results.append({
            'challenge': ch,
            'match_data': match_data,
            'score': match_data['total_score']
        })

    results.sort(key=lambda r: (r['score'], r['challenge'].created_at), reverse=True)
    return results[:limit]
