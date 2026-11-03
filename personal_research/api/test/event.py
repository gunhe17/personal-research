from __future__ import annotations

import contextlib
import json
import types
import uuid
from datetime import datetime, timedelta, timezone

from sqlalchemy import text

from personal_research.api.config import get_reaction_config
from personal_research.api.core.exception import DevelopError as CoreDevelopError
from personal_research.api.core.usecase import In as CoreIn

from personal_research.api.domain.account.account_event import AccountEvent
from personal_research.api.domain.account.account_repository import AccountRepository
from personal_research.api.domain.event.event_group_repository import EventGroupRepository
from personal_research.api.domain.event.reaction.status import Status

from personal_research.api.usecase import event_claim
from personal_research.api.usecase import event_dispatch
from personal_research.api.usecase import event_fail
from personal_research.api.usecase import event_group_open
from personal_research.api.usecase import event_notify
from personal_research.api.usecase import event_record
from personal_research.api.endpoint.internal import event as internal_event

from factories import make_account
from harness import app_db, committed


# #
# reaction stub

def make_reaction(name, *, calls, fail=False, retryable=True, write=None):
    module = types.ModuleType(f"tests.{name}")

    class Input(CoreIn):
        email: str | None = None

    async def run(*, session, input):
        calls.append(input.email)
        if write is not None:
            await write(session)
        if fail:
            raise CoreDevelopError(message=f"{name} failed", code=500, retryable=retryable)

    module.Input = Input
    module.run = run
    return module


@contextlib.contextmanager
def patched_reactions(event_name, reactions):
    event_dispatch.EVENT_REACTIONS[event_name] = reactions
    try:
        yield
    finally:
        del event_dispatch.EVENT_REACTIONS[event_name]


async def emit_dispatch_event(session, *, email="me@example.com"):
    account = await AccountRepository.add(session=session, entity=make_account(email=email))
    group = uuid.uuid4()
    await event_record.run(
        session=session,
        id=group,
        name="test_dispatch",
        sources=[AccountEvent.created(account=account)[0]],
    )
    return group


async def run_dispatch(session, *, now=None):
    stamp = now or datetime.now(timezone.utc)
    while True:
        reaction = await EventGroupRepository.claim_reaction(session=session, now=stamp, lease_sec=60)
        if reaction is None:
            return
        event_group = await EventGroupRepository.find_by_id(session=session, id=reaction.event_group_id)
        nested = await session.begin_nested()
        try:
            await event_dispatch.run(session=session, reaction=reaction, event_group=event_group)
            await nested.commit()
        except Exception as error:
            await nested.rollback()
            await event_fail.run(
                session=session,
                reaction=reaction,
                error=str(error),
                retryable=getattr(error, "retryable", False),
            )


async def load_reactions(session, event_group_id):
    rows = (
        await session.execute(
            text("SELECT name, status, attempts, next_attempt_at FROM reactions WHERE event_group_id = :id"),
            {"id": event_group_id},
        )
    ).all()
    return {row.name: row for row in rows}


async def load_reaction(event_group_id, name):
    async with committed() as check:
        return (
            await check.execute(
                text("SELECT status, attempts FROM reactions WHERE event_group_id = :id AND name = :name"),
                {"id": event_group_id, "name": name},
            )
        ).first()


async def seed_dispatch_event(*, email="me@example.com"):
    async with committed() as seed:
        return await emit_dispatch_event(seed, email=email)


def notification(event_group_id):
    return json.dumps({"id": str(event_group_id)})


# #
# emit

async def event_emit_stores_with_marker_id(session):
    account = await AccountRepository.add(session=session, entity=make_account())
    event, _ = AccountEvent.created(account=account)
    group = uuid.uuid4()
    actor = uuid.uuid4()
    stored = await EventGroupRepository.emit(session=session, id=group, name="test", sources=[event], actor_account_id=actor)
    assert len(stored) == 1
    assert stored[0].id == event.id()
    assert stored[0].entity_name.to_str() == "account"
    assert stored[0].act.to_str() == "created"
    assert stored[0].entity_id == account.id
    assert stored[0].sequence is not None
    assert stored[0].payload.to_dict() == {"email": "me@example.com", "role": "user"}
    found = await EventGroupRepository.find_by_id(session=session, id=group)
    assert found.name.to_str() == "test"
    assert found.actor_account_id == actor
    assert found.actor_type.to_str() == "person"


async def event_emit_multiple_shares_group(session):
    account = await AccountRepository.add(session=session, entity=make_account())
    group = uuid.uuid4()
    stored = await EventGroupRepository.emit(
        session=session,
        id=group,
        name="test",
        sources=[AccountEvent.updated(account=account)[0], AccountEvent.deleted(account=account)[0]],
    )
    assert {s.act.to_str() for s in stored} == {"updated", "deleted"}
    assert stored[0].event_group_id == stored[1].event_group_id == group


async def event_emit_skips_empty_sources(session):
    group = uuid.uuid4()
    assert await EventGroupRepository.emit(session=session, id=group, name="test", sources=[]) == []
    assert await EventGroupRepository.find_by_id(session=session, id=group) is None


# #
# dispatch

async def record_queues_only_events_with_reactions(session):
    account = await AccountRepository.add(session=session, entity=make_account())
    audit_only, queued = uuid.uuid4(), uuid.uuid4()
    await event_record.run(session=session, id=audit_only, name="auth_get", sources=[AccountEvent.read(account=account)[0]])
    with patched_reactions("test_dispatch", [("account.created", "record", make_reaction("record", calls=[]))]):
        await event_record.run(session=session, id=queued, name="test_dispatch", sources=[AccountEvent.created(account=account)[0]])
    assert await EventGroupRepository.has_reactions(session=session, event_group_id=audit_only) is False
    assert await EventGroupRepository.has_reactions(session=session, event_group_id=queued) is True


async def dispatch_runs_reaction_and_succeeds(session):
    calls = []
    with patched_reactions("test_dispatch", [("account.created", "record", make_reaction("record", calls=calls))]):
        group = await emit_dispatch_event(session)
        await run_dispatch(session)
    assert calls == ["me@example.com"]
    assert (await load_reactions(session, group))["record"].status == "succeeded"


async def dispatch_failed_reaction_rolls_back_and_backs_off(session):
    async def write(s):
        await AccountRepository.add(session=s, entity=make_account(email="side@example.com"))

    with patched_reactions("test_dispatch", [("account.created", "broken", make_reaction("broken", calls=[], fail=True, write=write))]):
        group = await emit_dispatch_event(session)
        await run_dispatch(session)
    reactions = await load_reactions(session, group)
    assert reactions["broken"].status == "pending"
    assert reactions["broken"].attempts == 1
    assert reactions["broken"].next_attempt_at is not None
    assert await AccountRepository.find_by_email(session=session, email=make_account(email="side@example.com").email) is None


async def dispatch_resumes_without_rerunning_succeeded(session):
    ok_calls, flaky_calls = [], []
    with patched_reactions("test_dispatch", [
        ("account.created", "ok", make_reaction("ok", calls=ok_calls)),
        ("account.created", "flaky", make_reaction("flaky", calls=flaky_calls, fail=True)),
    ]):
        group = await emit_dispatch_event(session)
        await run_dispatch(session)
    with patched_reactions("test_dispatch", [
        ("account.created", "ok", make_reaction("ok", calls=ok_calls)),
        ("account.created", "flaky", make_reaction("flaky", calls=flaky_calls)),
    ]):
        await run_dispatch(session, now=datetime.now(timezone.utc) + timedelta(days=1))
    assert len(ok_calls) == 1 and len(flaky_calls) == 2
    reactions = await load_reactions(session, group)
    assert reactions["ok"].status == reactions["flaky"].status == "succeeded"


async def reaction_claim_lease_and_claimable(session):
    with patched_reactions("test_dispatch", [("account.created", "record", make_reaction("record", calls=[]))]):
        group = await emit_dispatch_event(session)
    now = datetime.now(timezone.utc)
    claimable = await EventGroupRepository.search_claimable_reactions(session=session, now=now, lease_sec=60, limit=10)
    assert group in {reaction.event_group_id for reaction in claimable}
    assert await EventGroupRepository.claim_reaction(session=session, now=now, lease_sec=60) is not None
    assert await EventGroupRepository.claim_reaction(session=session, now=now, lease_sec=60) is None
    assert await EventGroupRepository.claim_reaction(session=session, now=now + timedelta(hours=1), lease_sec=60) is not None


async def reaction_fail_backs_off_then_terminates(session):
    with patched_reactions("test_dispatch", [("account.created", "record", make_reaction("record", calls=[]))]):
        await emit_dispatch_event(session)
    config = get_reaction_config()
    reaction = await EventGroupRepository.claim_reaction(session=session, now=datetime.now(timezone.utc), lease_sec=60)
    last = None
    for _ in range(config.MAX_ATTEMPTS):
        last = await EventGroupRepository.fail_reaction(
            session=session,
            id=reaction.id,
            at=datetime.now(timezone.utc),
            error="x",
            retryable=True,
            max_attempts=config.MAX_ATTEMPTS,
            backoff_base_sec=config.BACKOFF_BASE_SEC,
            backoff_cap_sec=config.BACKOFF_CAP_SEC,
        )
        if last.attempts.to_int() == 1:
            assert last.status == Status.pending()
    assert last.status == Status.failed()
    assert last.attempts.to_int() == config.MAX_ATTEMPTS


# #
# worker

async def worker_notify_dispatches_and_succeeds(session):
    calls = []
    with app_db(session), patched_reactions("test_dispatch", [("account.created", "record", make_reaction("record", calls=calls))]):
        group = await seed_dispatch_event()
        await internal_event.on_event_group(notification(group))
        await internal_event.on_event_group(notification(group))
        row = await load_reaction(group, "record")
    assert calls == ["me@example.com"]
    assert row.status == "succeeded"


async def worker_notify_scoped_to_event_group(session):
    calls = []
    with app_db(session), patched_reactions("test_dispatch", [("account.created", "record", make_reaction("record", calls=calls))]):
        first = await seed_dispatch_event()
        second = await seed_dispatch_event(email="b@example.com")
        await internal_event.on_event_group(notification(first))
        done = await load_reaction(first, "record")
        waiting = await load_reaction(second, "record")
    assert calls == ["me@example.com"]
    assert done.status == "succeeded" and waiting.status == "pending"


async def worker_unexpected_error_marks_fail(session):
    original = event_dispatch.run

    async def crash(*, session, reaction, event_group):
        raise RuntimeError("crash")

    event_dispatch.run = crash
    try:
        with app_db(session), patched_reactions("test_dispatch", [("account.created", "record", make_reaction("record", calls=[]))]):
            group = await seed_dispatch_event()
            await internal_event.on_event_group(notification(group))
            row = await load_reaction(group, "record")
    finally:
        event_dispatch.run = original
    assert row.status == "failed" and row.attempts == 1


async def worker_non_retryable_error_fails_at_once(session):
    with app_db(session), patched_reactions("test_dispatch", [
        ("account.created", "retryable", make_reaction("retryable", calls=[], fail=True)),
        ("account.created", "permanent", make_reaction("permanent", calls=[], fail=True, retryable=False)),
    ]):
        group = await seed_dispatch_event()
        await internal_event.on_event_group(notification(group))
        retried = await load_reaction(group, "retryable")
        permanent = await load_reaction(group, "permanent")
    assert retried.status == "pending" and retried.attempts == 1
    assert permanent.status == "failed" and permanent.attempts == 1


async def worker_drain_continues_after_failure(session):
    calls = []
    with app_db(session), patched_reactions("test_dispatch", [
        ("account.created", "broken", make_reaction("broken", calls=calls, fail=True, retryable=False)),
        ("account.created", "record", make_reaction("record", calls=calls)),
    ]):
        group = await seed_dispatch_event()
        await internal_event.on_event_group(notification(group))
        broken = await load_reaction(group, "broken")
        record = await load_reaction(group, "record")
    assert calls == ["me@example.com", "me@example.com"]
    assert broken.status == "failed" and record.status == "succeeded"


async def worker_sweep_drains_pending(session):
    calls = []
    with app_db(session), patched_reactions("test_dispatch", [("account.created", "record", make_reaction("record", calls=calls))]):
        first = await seed_dispatch_event()
        second = await seed_dispatch_event(email="b@example.com")
        await internal_event.on_sweep()
        rows = [await load_reaction(group, "record") for group in (first, second)]
    assert sorted(calls) == ["b@example.com", "me@example.com"]
    assert all(row.status == "succeeded" for row in rows)


# #
# behavior unit

async def event_group_open_returns_fresh_id(session):
    first = await event_group_open.run()
    second = await event_group_open.run()
    assert isinstance(first, uuid.UUID) and first != second


async def event_notify_only_when_queued(session):
    sent = []

    async def fake_notify(*, session, channel, payload):
        sent.append(json.loads(payload))

    original = event_notify.notification.notify
    event_notify.notification.notify = fake_notify
    try:
        with patched_reactions("test_dispatch", [("account.created", "record", make_reaction("record", calls=[]))]):
            group = await emit_dispatch_event(session)
        await event_notify.run(session=session, event_group_id=group)
        await event_notify.run(session=session, event_group_id=uuid.uuid4())
    finally:
        event_notify.notification.notify = original
    assert sent == [{"id": str(group)}]


async def event_claim_scoped_to_group_and_returns_origin(session):
    with patched_reactions("test_dispatch", [("account.created", "record", make_reaction("record", calls=[]))]):
        await emit_dispatch_event(session)
        target = await emit_dispatch_event(session, email="b@example.com")
    reaction, event_group = await event_claim.run(session=session, event_group_id=target)
    assert reaction.event_group_id == target and event_group.id == target
    assert await event_claim.run(session=session, event_group_id=target) is None
    assert await event_claim.run(session=session) is not None


async def event_fail_backs_off(session):
    with patched_reactions("test_dispatch", [("account.created", "record", make_reaction("record", calls=[]))]):
        group = await emit_dispatch_event(session)
    reaction, _ = await event_claim.run(session=session, event_group_id=group)
    await event_fail.run(session=session, reaction=reaction, error="x", retryable=True)
    assert await event_claim.run(session=session, event_group_id=group) is None


async def exception_retryable_class_default_and_instance_override(session):
    assert CoreDevelopError(message="x", code=500).retryable is False
    assert CoreDevelopError(message="x", code=500, retryable=True).retryable is True
    assert CoreDevelopError.retryable is False


TESTS = [
    event_emit_stores_with_marker_id,
    event_emit_multiple_shares_group,
    event_emit_skips_empty_sources,
    record_queues_only_events_with_reactions,
    dispatch_runs_reaction_and_succeeds,
    dispatch_failed_reaction_rolls_back_and_backs_off,
    dispatch_resumes_without_rerunning_succeeded,
    reaction_claim_lease_and_claimable,
    reaction_fail_backs_off_then_terminates,
    worker_notify_dispatches_and_succeeds,
    worker_notify_scoped_to_event_group,
    worker_unexpected_error_marks_fail,
    worker_non_retryable_error_fails_at_once,
    worker_drain_continues_after_failure,
    worker_sweep_drains_pending,
    event_group_open_returns_fresh_id,
    event_notify_only_when_queued,
    event_claim_scoped_to_group_and_returns_origin,
    event_fail_backs_off,
    exception_retryable_class_default_and_instance_override,
]
