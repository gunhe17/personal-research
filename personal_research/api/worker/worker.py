from __future__ import annotations

from personal_research.api.config import get_worker_config

from personal_research.api.infrastructure.database.postgresql.notification import notification_connection

from personal_research.api.worker.common.exception import NoWorkRegisteredError
from personal_research.api.worker.lifecycle import Lifecycle
from personal_research.api.worker.work import Work
from personal_research.api.worker.sweep import Sweep
from personal_research.api.worker.pool import Pool


class Worker:
    def __init__(self, name: str, concurrency: int = 16):
        self._name = name
        self._concurrency = concurrency

        self._works: list[Work] = []
        self._sweeps: list[Sweep] = []

    def work(self, work: Work):
        self._works.append(work)

    def sweep(self, sweep: Sweep):
        self._sweeps.append(sweep)

    async def run(self):
        if not self._works:
            raise NoWorkRegisteredError(name=self._name)

        pool = Pool(self._concurrency)
        lifecycle = Lifecycle()

        connection = await notification_connection()
        for work in self._works:
            await work.register(connection=connection, pool=pool)
        loops = [sweep.register(pool=pool) for sweep in self._sweeps]

        await lifecycle.wait()

        for loop in loops:
            loop.cancel()
        await connection.close()
        await pool.wait()


# #
# factory

def personal_research_worker():
    return Worker(
        name="personal-research-worker",
        concurrency=get_worker_config().CONCURRENCY,
    )
