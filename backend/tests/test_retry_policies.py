import pytest
from app.services.retry_service import RetryService

def test_fixed_retry():
    assert RetryService.next_delay_seconds('fixed', 1, 10, 100, False) == 10
    assert RetryService.next_delay_seconds('fixed', 5, 10, 100, False) == 10

def test_linear_retry():
    assert RetryService.next_delay_seconds('linear', 1, 10, 100, False) == 10
    assert RetryService.next_delay_seconds('linear', 2, 10, 100, False) == 20
    assert RetryService.next_delay_seconds('linear', 5, 10, 100, False) == 50

def test_exponential_retry():
    assert RetryService.next_delay_seconds('exponential', 1, 10, 100, False) == 10
    assert RetryService.next_delay_seconds('exponential', 2, 10, 100, False) == 20
    assert RetryService.next_delay_seconds('exponential', 3, 10, 100, False) == 40
    assert RetryService.next_delay_seconds('exponential', 4, 10, 100, False) == 80
    assert RetryService.next_delay_seconds('exponential', 5, 10, 100, False) == 100 # Capped at max_delay

def test_jitter():
    delay_no_jitter = RetryService.next_delay_seconds('fixed', 1, 100, 1000, False)
    assert delay_no_jitter == 100.0
    
    # Test multiple times to ensure it falls within range
    for _ in range(50):
        delay_with_jitter = RetryService.next_delay_seconds('fixed', 1, 100, 1000, True)
        assert 90.0 <= delay_with_jitter <= 110.0
