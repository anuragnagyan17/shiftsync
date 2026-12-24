from apps.models import Employee, Membership, Notification
from collections import defaultdict
from django.db import transaction
from threading import Lock
import asyncio


listeners = defaultdict(set)


lock = Lock()


def wake(ids):
    with lock:
        targets = [pair for pk in ids for pair in listeners.get(pk, ())]
    for loop, event in targets:
        try:
            loop.call_soon_threadsafe(event.set)
        except RuntimeError:
            pass  # A disconnected tab can close its loop before delivery.


def publish(org, kind, text, *, employees=None, reviewers=False):
    recipients = Membership.objects.filter(organization_id=org, active=True, user__is_active=True)
    if reviewers:
        recipients = recipients.filter(access__in=["owner", "admin", "manager", "hr"])
    else:
        users = Employee.objects.filter(organization_id=org, pk__in=employees or ()).values("user_id")
        recipients = recipients.filter(user_id__in=users)
    ids = list(recipients.values_list("pk", flat=True))
    if ids:
        Notification.objects.bulk_create([Notification(recipient_id=i, kind=kind, text=text[:320]) for i in ids])
        transaction.on_commit(lambda: wake(ids))


async def events(member_id):
    event = asyncio.Event()
    pair = (asyncio.get_running_loop(), event)
    with lock:
        listeners[member_id].add(pair)
    try:
        yield b"retry: 2000\ndata: refresh\n\n"
        for _ in range(20):
            try:
                await asyncio.wait_for(event.wait(), timeout=15)
                event.clear()
                yield b"data: refresh\n\n"
            except asyncio.TimeoutError:
                yield b": keepalive\n\n"
    finally:
        with lock:
            listeners[member_id].discard(pair)
            if not listeners[member_id]:
                del listeners[member_id]
