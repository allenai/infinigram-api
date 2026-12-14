import asyncio
from typing import Any, Callable

from infini_gram_processor.models.models import NtdResponse
from infini_gram_processor.processor import InfiniGramProcessor
from infinigram_api_shared.saq.queue_constants import TASK_NAME_KEY, TASK_TAG_KEY
from opentelemetry import trace
from opentelemetry.semconv._incubating.attributes.messaging_attributes import (
    MESSAGING_CLIENT_ID,
    MESSAGING_MESSAGE_ID,
    MESSAGING_SYSTEM,
)
from opentelemetry.trace import SpanKind
from opentelemetry.trace.propagation.tracecontext import TraceContextTextMapPropagator

from attribution_worker.attribution_worker_context import AttributionWorkerContext
from attribution_worker.config import get_config

config = get_config()

tracer = trace.get_tracer(config.application_name)


async def count_job(
    ctx: AttributionWorkerContext,
    *,
    index: str,
    query: str | list[int],
    otel_context: dict[str, Any],
) -> str:
    extracted_context = TraceContextTextMapPropagator().extract(otel_context)

    with tracer.start_as_current_span(
        name="attribution-worker/count",
        kind=SpanKind.CLIENT,
        context=extracted_context,
        attributes={
            MESSAGING_SYSTEM: "saq",
            TASK_NAME_KEY: "attribute",
            TASK_TAG_KEY: "apply_async",
        },
    ) as otel_span:
        job = ctx.get("job")
        if job is not None:
            otel_span.set_attribute(MESSAGING_MESSAGE_ID, job.key)

        worker = ctx.get("worker")
        if worker is not None:
            otel_span.set_attribute(MESSAGING_CLIENT_ID, worker.id)

        infini_gram_index = ctx["infini_gram_processor"]

        count_result = await asyncio.to_thread(infini_gram_index.count, query=query)

        return count_result.model_dump_json()


async def count_cnf_job(
    ctx: AttributionWorkerContext,
    *,
    index: str,
    query: str | list[list[list[int]]],
    max_clause_freq: int | None = None,
    max_diff_tokens: int | None = None,
    otel_context: dict[str, Any],
) -> str:
    extracted_context = TraceContextTextMapPropagator().extract(otel_context)

    with tracer.start_as_current_span(
        name="attribution-worker/count",
        kind=SpanKind.CLIENT,
        context=extracted_context,
        attributes={
            MESSAGING_SYSTEM: "saq",
            TASK_NAME_KEY: "attribute",
            TASK_TAG_KEY: "apply_async",
        },
    ) as otel_span:
        job = ctx.get("job")
        if job is not None:
            otel_span.set_attribute(MESSAGING_MESSAGE_ID, job.key)

        worker = ctx.get("worker")
        if worker is not None:
            otel_span.set_attribute(MESSAGING_CLIENT_ID, worker.id)

        infini_gram_index = ctx["infini_gram_processor"]

        count_result = await asyncio.to_thread(
            infini_gram_index.count_cnf,
            query=query,
            max_clause_freq=max_clause_freq,
            max_diff_tokens=max_diff_tokens,
        )

        return count_result.model_dump_json()


async def _ntd_job(
    ctx: AttributionWorkerContext,
    *,
    name: str,
    method: Callable[[InfiniGramProcessor, str | list[int], int | None], NtdResponse],
    query: str | list[int],
    max_support: int | None,
    otel_context: dict[str, Any],
) -> str:
    extracted_context = TraceContextTextMapPropagator().extract(otel_context)

    with tracer.start_as_current_span(
        name=f"attribution-worker/{name}",
        kind=SpanKind.CLIENT,
        context=extracted_context,
        attributes={
            MESSAGING_SYSTEM: "saq",
            TASK_NAME_KEY: name,
            TASK_TAG_KEY: "apply_async",
        },
    ) as otel_span:
        job = ctx.get("job")
        if job is not None:
            otel_span.set_attribute(MESSAGING_MESSAGE_ID, job.key)

        worker = ctx.get("worker")
        if worker is not None:
            otel_span.set_attribute(MESSAGING_CLIENT_ID, worker.id)

        infini_gram_index = ctx["infini_gram_processor"]

        result = await asyncio.to_thread(method, infini_gram_index, query, max_support)

        return result.model_dump_json()


async def ntd_job(
    ctx: AttributionWorkerContext,
    *,
    index: str,
    query: str | list[int],
    max_support: int | None = None,
    otel_context: dict[str, Any],
) -> str:
    return await _ntd_job(
        ctx,
        name="ntd",
        method=InfiniGramProcessor.ntd,
        query=query,
        max_support=max_support,
        otel_context=otel_context,
    )


async def infgram_ntd_job(
    ctx: AttributionWorkerContext,
    *,
    index: str,
    query: str | list[int],
    max_support: int | None = None,
    otel_context: dict[str, Any],
) -> str:
    return await _ntd_job(
        ctx,
        name="infgram_ntd",
        method=InfiniGramProcessor.infgram_ntd,
        query=query,
        max_support=max_support,
        otel_context=otel_context,
    )
