import logging
import os
from typing import cast

from infini_gram_processor.index_mappings import AvailableInfiniGramIndexId
from infini_gram_processor.processor import InfiniGramProcessor
from infinigram_api_shared.saq.queue_utils import (
    Jobs,
    get_attribute_job_name_for_index,
    get_queue_name,
)
from saq import Queue
from saq.types import Function, SettingsDict

from attribution_worker.attribution_worker_context import AttributionWorkerContext
from attribution_worker.count_handler import (
    count_cnf_job,
    count_job,
    infgram_ntd_job,
    ntd_job,
)

from .attribution_handler import attribution_job
from .config import get_config

config = get_config()

try:
    assigned_index = os.getenv("ASSIGNED_INDEX")
    assigned_index_enum = AvailableInfiniGramIndexId(assigned_index)
except Exception as e:
    raise Exception("Invalid index ID") from e

# set_up_tracing(
#     is_otel_enabled=config.is_otel_enabled,
#     is_prod_environment=config.is_prod_environment,
#     otel_service_name=config.otel_service_name,
#     env=config.skiff_env,
# )

queue = Queue.from_url(
    config.attribution_queue_url,
    name=get_queue_name(
        index_id=assigned_index_enum, base_queue_name=config.attribution_queue_name
    ),
)


async def startup(ctx: AttributionWorkerContext) -> None:
    logging.getLogger().info(
        "Worker starting up for index %s", assigned_index_enum.value
    )

    ctx["infini_gram_processor"] = InfiniGramProcessor(assigned_index_enum)

    logging.getLogger().info(
        "Worker finished starting up for index %s", assigned_index_enum.value
    )


settings = SettingsDict(
    queue=queue,
    functions=[
        (
            get_attribute_job_name_for_index(assigned_index_enum),
            cast(Function[AttributionWorkerContext], attribution_job),
        ),
        (Jobs.COUNT, cast(Function[AttributionWorkerContext], count_job)),
        (Jobs.COUNT_CNF, cast(Function[AttributionWorkerContext], count_cnf_job)),
        (Jobs.NTD, cast(Function[AttributionWorkerContext], ntd_job)),
        (Jobs.INFGRAM_NTD, cast(Function[AttributionWorkerContext], infgram_ntd_job)),
    ],
    startup=startup,
    concurrency=1,
)
