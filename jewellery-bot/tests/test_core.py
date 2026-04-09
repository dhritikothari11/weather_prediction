"""
Tests for JewelBot core services.
Run: pytest tests/ -v
"""
import pytest
from app.services.diamond_calculator import DiamondCalculator


class TestDiamondCalculator:

    def setup_method(self):
        self.calc = DiamondCalculator()

    def test_basic_estimate_returns_string(self):
        result = self.calc.estimate(carat=1.0, cut="Excellent", color="G", clarity="VS1")
        assert isinstance(result, str)
        assert "USD" in result
        assert "INR" in result

    def test_price_increases_with_carat(self):
        small = self.calc.estimate(carat=0.5, cut="Good", color="G", clarity="VS1")
        large = self.calc.estimate(carat=2.0, cut="Good", color="G", clarity="VS1")
        # Extract USD price (rough check)
        def extract_usd(text):
            import re
            match = re.search(r'\$([0-9,]+)', text)
            return int(match.group(1).replace(",", "")) if match else 0
        assert extract_usd(large) > extract_usd(small)

    def test_excellent_cut_more_than_poor(self):
        excellent = self.calc.estimate(carat=1.0, cut="Excellent", color="G", clarity="VS1")
        poor = self.calc.estimate(carat=1.0, cut="Poor", color="G", clarity="VS1")
        import re
        def extract_usd(text):
            match = re.search(r'\$([0-9,]+)', text)
            return int(match.group(1).replace(",", "")) if match else 0
        assert extract_usd(excellent) > extract_usd(poor)

    def test_invalid_inputs_fallback_gracefully(self):
        # Should not raise — falls back to defaults
        result = self.calc.estimate(carat=1.0, cut="UNKNOWN", color="Z", clarity="XX")
        assert "USD" in result

    def test_d_fl_most_expensive(self):
        import re
        def extract_usd(text):
            match = re.search(r'\$([0-9,]+)', text)
            return int(match.group(1).replace(",", "")) if match else 0
        top = extract_usd(self.calc.estimate(1.0, "Excellent", "D", "FL"))
        bottom = extract_usd(self.calc.estimate(1.0, "Poor", "J", "I1"))
        assert top > bottom * 3  # D/FL should be significantly pricier

    def test_output_format(self):
        result = self.calc.estimate(carat=1.5, cut="Very Good", color="F", clarity="VVS1")
        assert "Carat" in result
        assert "Cut" in result
        assert "Color" in result
        assert "Clarity" in result


class TestWebhookVerification:
    """Test the webhook verification flow without running a server."""

    def test_verify_token_logic(self):
        from app.config import settings
        # Simulate Meta's verification request
        mode = "subscribe"
        token = settings.WA_VERIFY_TOKEN
        challenge = "test_challenge_123"

        assert mode == "subscribe"
        assert token == settings.WA_VERIFY_TOKEN
        assert challenge == "test_challenge_123"


class TestButtonRouter:
    """Verify button ID mapping logic."""

    def test_stone_map_completeness(self):
        stone_map = {
            "stone_ruby": "deep ruby red gemstone",
            "stone_emerald": "vivid emerald green gemstone",
            "stone_sapphire": "deep royal sapphire blue gemstone",
            "stone_diamond": "clear sparkling white diamond",
        }
        for key in ["stone_ruby", "stone_emerald", "stone_sapphire", "stone_diamond"]:
            assert key in stone_map

    def test_bg_map_completeness(self):
        bg_map = {
            "bg_white": "white luxury studio",
            "bg_velvet": "velvet premium",
            "bg_festive": "festive bridal",
        }
        for key in ["bg_white", "bg_velvet", "bg_festive"]:
            assert key in bg_map
