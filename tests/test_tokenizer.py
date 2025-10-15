from tinysearch.tokenizer import tokenize


def test_basic_tokenization():
    text = "The quick, brown fox jumps over the lazy dog."
    tokens = tokenize(text)
    # stopwords removed, basic words preserved
    assert "the" not in tokens
    assert "quick" in tokens
    assert "brown" in tokens
    assert "fox" in tokens


def test_empty_input():
    assert tokenize("") == []
