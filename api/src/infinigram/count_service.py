import hashlib
import logging
from typing import Annotated

from fastapi import Depends
from pydantic import BaseModel
from infini_gram_processor.index_mappings import AvailableInfiniGramIndexId
from infini_gram_processor.models.models import (
    CountCnfRequest,
    CountCnfResponse,
    CountRequest,
    CountResponse,
    InfGramNtdResponse,
    NtdRequest,
    NtdResponse,
)
from infinigram_api_shared.saq.queue_utils import Jobs
from opentelemetry import trace
from opentelemetry.trace import Status, StatusCode

from src.attribution.attribution_service import AttributionTimeoutError
from src.queue_service import abort_job, publish_job

tracer = trace.get_tracer(__name__)
logger = logging.getLogger("uvicorn.error")


def _job_key(prefix: str, index: AvailableInfiniGramIndexId, request: BaseModel) -> str:
    # Key on a digest of the request's JSON rather than hash(request): token-id
    # queries hold lists, which are unhashable, and str hashes differ per process.
    digest = hashlib.sha256(request.model_dump_json().encode()).hexdigest()
    return f"{prefix}_{index.value}_{digest}"


class CountService:
    @tracer.start_as_current_span("count_service/count")
    async def count(
        self, index: AvailableInfiniGramIndexId, request: CountRequest
    ) -> CountResponse:
        job_key = _job_key("count", index, request)

        try:
            logger.debug("Adding count request to queue", extra={"index": index})

            count_result_json = await publish_job(
                index, job_key=job_key, job_name=Jobs.COUNT, query=request.query
            )
            count_result = CountResponse.model_validate_json(count_result_json)

            return count_result
        except TimeoutError as ex:
            logger.error(
                "Count request timed out",
                extra={"job_key": job_key, "index": index},
            )

            current_span = trace.get_current_span()
            current_span.set_status(Status(StatusCode.ERROR))
            current_span.record_exception(
                ex, attributes={"job_key": job_key, "index": index.value}
            )

            await abort_job(job_key, index=index)

            raise AttributionTimeoutError(
                "The server wasn't able to process your request in time. It is likely overloaded. Please try again later."
            )

    @tracer.start_as_current_span("count_service/count_cnf")
    async def count_cnf(
        self, index: AvailableInfiniGramIndexId, request: CountCnfRequest
    ) -> CountCnfResponse:
        job_key = _job_key("count_cnf", index, request)

        try:
            logger.debug("Adding count request to queue", extra={"index": index})

            count_result_json = await publish_job(
                index=index,
                job_key=job_key,
                job_name=Jobs.COUNT_CNF,
                query=request.query,
                max_clause_freq=request.max_clause_freq,
                max_diff_tokens=request.max_diff_tokens,
            )
            count_result = CountCnfResponse.model_validate_json(count_result_json)

            return count_result
        except TimeoutError as ex:
            logger.error(
                "Count CNF request timed out",
                extra={"job_key": job_key, "index": index},
            )

            current_span = trace.get_current_span()
            current_span.set_status(Status(StatusCode.ERROR))
            current_span.record_exception(
                ex, attributes={"job_key": job_key, "index": index.value}
            )

            await abort_job(job_key, index=index)

            raise AttributionTimeoutError(
                "The server wasn't able to process your request in time. It is likely overloaded. Please try again later."
            )

    async def _ntd(
        self,
        index: AvailableInfiniGramIndexId,
        request: NtdRequest,
        job_name: Jobs,
    ) -> str:
        job_key = _job_key(job_name.value, index, request)
        try:
            result_json: str = await publish_job(
                index=index,
                job_key=job_key,
                job_name=job_name,
                query=request.query,
                max_support=request.max_support,
            )
            return result_json
        except TimeoutError as ex:
            logger.error(
                "NTD request timed out", extra={"job_key": job_key, "index": index}
            )
            current_span = trace.get_current_span()
            current_span.set_status(Status(StatusCode.ERROR))
            current_span.record_exception(
                ex, attributes={"job_key": job_key, "index": index.value}
            )
            await abort_job(job_key, index=index)
            raise AttributionTimeoutError(
                "The server wasn't able to process your request in time. It is likely overloaded. Please try again later."
            )

    @tracer.start_as_current_span("count_service/ntd")
    async def ntd(
        self, index: AvailableInfiniGramIndexId, request: NtdRequest
    ) -> NtdResponse:
        result_json = await self._ntd(index, request, Jobs.NTD)
        return NtdResponse.model_validate_json(result_json)

    @tracer.start_as_current_span("count_service/infgram_ntd")
    async def infgram_ntd(
        self, index: AvailableInfiniGramIndexId, request: NtdRequest
    ) -> InfGramNtdResponse:
        result_json = await self._ntd(index, request, Jobs.INFGRAM_NTD)
        return InfGramNtdResponse.model_validate_json(result_json)


CountServiceDependency = Annotated[CountService, Depends()]
