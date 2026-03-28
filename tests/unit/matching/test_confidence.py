from app.matching.confidence import format_confidence, confidence_color


class TestFormatConfidence:
    def test_very_high(self):
        assert "Very High" in format_confidence(0.95)

    def test_high(self):
        assert "High" in format_confidence(0.80)

    def test_medium(self):
        assert "Medium" in format_confidence(0.60)

    def test_low(self):
        assert "Low" in format_confidence(0.35)

    def test_very_low(self):
        assert "Very Low" in format_confidence(0.10)

    def test_contains_percentage(self):
        result = format_confidence(0.73)
        assert "73%" in result


class TestConfidenceColor:
    def test_red_for_high(self):
        assert confidence_color(0.95) == "red"

    def test_orange_for_medium_high(self):
        assert confidence_color(0.80) == "orange"

    def test_yellow_for_medium(self):
        assert confidence_color(0.60) == "yellow"

    def test_gray_for_low(self):
        assert confidence_color(0.20) == "gray"
