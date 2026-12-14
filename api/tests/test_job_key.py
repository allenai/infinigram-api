from infini_gram_processor.index_mappings import AvailableInfiniGramIndexId
from infini_gram_processor.models.models import CountRequest, NtdRequest

from src.infinigram.count_service import _job_key

INDEX = next(iter(AvailableInfiniGramIndexId))


def test_job_key_accepts_token_id_queries() -> None:
    # request.__hash__() raised "unhashable type: 'list'" for these
    key = _job_key("count", INDEX, CountRequest(query=[1, 2, 3]))

    assert key.startswith(f"count_{INDEX.value}_")


def test_job_key_is_stable_for_equal_requests() -> None:
    first = _job_key("ntd", INDEX, NtdRequest(query="hello", max_support=10))
    second = _job_key("ntd", INDEX, NtdRequest(query="hello", max_support=10))

    assert first == second


def test_job_key_differs_by_request_and_prefix() -> None:
    request = NtdRequest(query=[1, 2, 3], max_support=None)

    assert _job_key("ntd", INDEX, request) != _job_key("infgram_ntd", INDEX, request)
    assert _job_key("ntd", INDEX, request) != _job_key(
        "ntd", INDEX, NtdRequest(query=[1, 2, 4], max_support=None)
    )
