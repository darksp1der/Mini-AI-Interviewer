import math

import pytest

from demo_data.demo import cosine_similarity


def test_identical_vectors():
    v = [1.0, 0.0, 0.0]
    assert cosine_similarity(v, v) == pytest.approx(1.0)


def test_orthogonal_vectors():
    assert cosine_similarity([1.0, 0.0], [0.0, 1.0]) == pytest.approx(0.0)


def test_opposite_vectors():
    assert cosine_similarity([1.0, 0.0], [-1.0, 0.0]) == pytest.approx(-1.0)


def test_45_degree_angle():
    assert cosine_similarity([1.0, 1.0], [1.0, 0.0]) == pytest.approx(
        math.sqrt(2) / 2
    )


def test_scaling_does_not_affect_result():
    assert cosine_similarity([3.0, 0.0], [7.0, 0.0]) == pytest.approx(1.0)
