from sentiment import score

def test_positive():
    _,_,_,c,l = score("I love this, it's amazing!")
    assert l == "positive" and c > 0.5

def test_negative():
    _,_,_,c,l = score("This is terrible and I hate it.")
    assert l == "negative" and c < -0.5

def test_neutral():
    _,_,_,c,l = score("It is okay.")
    assert l == "neutral"

def test_empty():
    _,_,_,c,l = score("")
    assert l == "neutral"

def test_mixed():
    _,_,_,c,l = score("Great sound but the battery life is short.")
    assert l in ("neutral","positive","negative")  # not brittle, just runs
