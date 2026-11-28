import pytest

from calc.stats import clamp, mean, to_cents


def test_mean():
    assert mean([2, 4]) == 3
    with pytest.raises(ValueError):
        mean([])


def test_clamp():
    assert clamp(5, 0, 3) == 3
    assert clamp(-1, 0, 3) == 0
    assert clamp(2, 0, 3) == 2
    assert clamp(3, 0, 3) == 3
    assert clamp(0, 0, 3) == 0
    with pytest.raises(ValueError):
        clamp(1, 3, 0)
    assert clamp(3, 3, 3) == 3


def test_cents():
    assert to_cents("1.25") == 125
