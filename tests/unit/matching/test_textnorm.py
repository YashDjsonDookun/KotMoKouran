from app.matching.textnorm import compact_alnum, normalize_for_match


def test_normalize_strips_accents():
    assert normalize_for_match("Floréal") == "floreal"
    assert normalize_for_match("floreal") == "floreal"


def test_normalize_hyphens_to_spaces():
    assert normalize_for_match("Rose-Hill") == "rose hill"
    assert compact_alnum("Rose-Hill") == compact_alnum("rosehill")
