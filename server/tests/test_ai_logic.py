"""Tests for the pure-Python analysis helpers (no ML models involved)."""
import numpy as np
import pytest

from app.services.ai import (
    calculate_overall_score,
    convert_numpy_types,
    generate_suggestions,
)


def test_overall_score_weights_never_exceed_one():
    # Regression for the weight bug: component term was 0.3, making the
    # weighted total sum to 1.1 (scores could exceed 100%). All-perfect
    # inputs must now yield exactly 1.0.
    results = {
        "layout": {"alignment_score": 1.0, "spacing_score": 1.0,
                   "hierarchy_score": 1.0},
        "colors": {"color_metrics": {"harmony_score": 1.0}},
        "accessibility": {"contrast_ratio": 21,
                          "text_readability": {"readability_score": 1.0}},
        "ui_components": [{"confidence": 1.0}],
    }
    score = calculate_overall_score(results)
    assert score == pytest.approx(1.0, abs=1e-6)
    assert score <= 1.0


def test_convert_numpy_types_to_native():
    out = convert_numpy_types({
        "i": np.int64(3),
        "f": [np.float32(1.5)],
        "arr": np.array([1, 2]),
        "b": np.bool_(True),
    })
    assert out == {"i": 3, "f": [1.5], "arr": [1, 2], "b": True}
    assert isinstance(out["i"], int)
    assert isinstance(out["f"][0], float)
    assert isinstance(out["b"], bool)


def test_generate_suggestions_returns_structured_dicts():
    # Regression for the `input_path` NameError that made suggestions always
    # return []. With image=None the content type defaults to "mixed" so no
    # OpenCV call is needed, and poor scores should produce suggestions.
    suggestions = generate_suggestions(
        image=None,
        ui_components=[{"confidence": 0.9, "type": "box",
                        "position": {"x1": 0, "y1": 0, "x2": 1, "y2": 1}}],
        text_elements=[{"text": "Hi", "confidence": 0.9,
                        "estimated_font_size": 12,
                        "position": {"x1": 0, "y1": 0, "x2": 5, "y2": 5}}],
        layout={"alignment_score": 0.2},
        colors={"color_metrics": {"harmony_score": 0.1}},
        accessibility={"contrast_ratio": 2.0},
    )

    assert isinstance(suggestions, list)
    assert suggestions, "expected at least one suggestion"
    assert all(isinstance(s, dict) for s in suggestions)

    categories = {s["category"] for s in suggestions}
    assert "layout" in categories
    assert "accessibility" in categories


def test_generate_suggestions_empty_when_design_is_good():
    suggestions = generate_suggestions(
        image=None,
        ui_components=[],
        text_elements=[],
        layout={"alignment_score": 0.95},
        colors={"color_metrics": {"harmony_score": 0.9}},
        accessibility={"contrast_ratio": 10.0},
    )
    assert suggestions == []
