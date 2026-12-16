from calc import average, fmt_price

def test_average():
    assert average([2, 4, 6]) == 4

def test_price():
    assert fmt_price(1999) == "$19.99"
