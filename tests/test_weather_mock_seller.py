"""
Tests for the mock Weather API seller (mock-api/app.py).

Contract after migration to native CloudFront + WAF x402: the origin no longer
emits HTTP 402. AWS WAF gates payment natively, so the seller always serves
weather data regardless of the (now-ignored) X-Payment-Proof header.
"""

import importlib.util
import os

# mock-api is not a Python package (hyphenated dir), so load app.py by path.
_APP_PATH = os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
    "mock-api",
    "app.py",
)
_spec = importlib.util.spec_from_file_location("mock_api_app", _APP_PATH)
mock_api_app = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(mock_api_app)


def test_weather_served_without_inapp_402():
    # WAF now gates payment natively; the origin always serves weather data.
    result = mock_api_app.get_weather("Tokyo", x_payment_proof=None)
    assert result["city"] == "Tokyo"
    assert result["payment_verified"] is True
