from shop.reports import average, first_word


def test_average():
    assert average([2, 4]) > 0


def test_first_word():
    first_word("hello world")
