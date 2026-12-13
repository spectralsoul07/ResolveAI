import pytest
from agent.llm import request_with_retry

class ApiFailure(Exception):
    def __init__(self, code):
        self.code = code


def test_recovers_after_transient_failure():
    values = iter([ApiFailure(503), ApiFailure(503), 'success'])
    waits = []
    def call():
        value = next(values)
        if isinstance(value, Exception):
            raise value
        return value
    assert request_with_retry(call, sleep=waits.append) == ('success', 2)
    assert len(waits) == 2
    assert 2 <= waits[0] <= 2.5 and 4 <= waits[1] <= 4.5

@pytest.mark.parametrize('code', [400, 401, 403, 404, 429])
def test_permanent_or_quota_error_not_retried(code):
    waits = []
    def call():
        raise ApiFailure(code)
    with pytest.raises(ApiFailure):
        request_with_retry(call, sleep=waits.append)
    assert waits == []


def test_persistent_outage_is_bounded():
    waits = []
    def call():
        raise ApiFailure(503)
    with pytest.raises(ApiFailure):
        request_with_retry(call, sleep=waits.append)
    assert len(waits) == 3
