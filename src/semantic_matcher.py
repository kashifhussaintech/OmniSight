from difflib import SequenceMatcher


MIN_SEMANTIC_SCORE = 0.85
MIN_SCORE_MARGIN = 0.10


def normalize_text(value):
    return " ".join(str(value or "").lower().split())


def text_similarity(actual, expected):
    actual = normalize_text(actual)
    expected = normalize_text(expected)

    if not actual or not expected:
        return 0.0

    if actual == expected:
        return 1.0

    return SequenceMatcher(
        None,
        actual,
        expected
    ).ratio()


def calculate_semantic_score(candidate, expected):
    if not candidate.get("visible", False):
        return 0.0

    if not candidate.get("enabled", False):
        return 0.0

    expected_role = normalize_text(expected.get("role"))
    expected_name = normalize_text(expected.get("name"))
    expected_text = normalize_text(expected.get("text"))

    if not expected_role:
        return 0.0

    if not expected_name and not expected_text:
        return 0.0

    candidate_role = normalize_text(candidate.get("role"))

    if candidate_role != expected_role:
        return 0.0

    score = 0.40

    if expected_name:
        score += 0.60 * text_similarity(
            candidate.get("name"),
            expected_name
        )
    else:
        score += 0.60 * text_similarity(
            candidate.get("text"),
            expected_text
        )

    return round(score, 4)


def rank_candidates(candidates, expected):
    results = []

    for candidate in candidates:
        score = calculate_semantic_score(
            candidate,
            expected
        )

        results.append({
            "candidate": candidate,
            "score": score
        })

    return sorted(
        results,
        key=lambda item: item["score"],
        reverse=True
    )


def select_best_candidate(
    candidates,
    expected,
    min_score=MIN_SEMANTIC_SCORE,
    min_margin=MIN_SCORE_MARGIN
):
    ranked = rank_candidates(candidates, expected)

    if not ranked:
        raise RuntimeError(
            "Semantic recovery failed: No candidates available."
        )

    best = ranked[0]

    if best["score"] < min_score:
        raise RuntimeError(
            "Semantic recovery failed: Confidence below threshold."
        )

    if len(ranked) > 1:
        second_best = ranked[1]

        if best["score"] - second_best["score"] < min_margin:
            raise RuntimeError(
                "Semantic recovery failed: Ambiguous candidates."
            )

    return {
        "candidate": best["candidate"],
        "score": best["score"],
        "explanation": (
            "Candidate selected using matching role, "
            "accessible name or text, visibility, "
            "enabled state, and ambiguity checks."
        ),
        "ranked_candidates": ranked
    }