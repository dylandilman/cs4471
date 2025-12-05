import os
import threading
import time
from datetime import datetime
from typing import List, Optional

import requests
from fastapi import FastAPI
from pydantic import BaseModel

app = FastAPI(title="Revenue Service")

REGISTRY_URL = os.getenv("REGISTRY_URL", "http://127.0.0.1:8000")
SERVICE_NAME = os.getenv("SERVICE_NAME", "revenue-service")
# Default SERVICE_URL is 8005; override via env in IBM Cloud if needed
SERVICE_URL = os.getenv("SERVICE_URL", "http://127.0.0.1:8005")

INSTANCE_ID: Optional[str] = None
_running = True  # controls heartbeat loop


class RevenueEvent(BaseModel):
    amount: float
    source: str


_revenue_events: List[dict] = []


def register_with_registry() -> None:
    """
    Register this service instance with the registry.
    """
    global INSTANCE_ID
    payload = {
        "name": SERVICE_NAME,
        "url": SERVICE_URL,
        "tags": ["analytics", "revenue"],
    }
    try:
        resp = requests.post(f"{REGISTRY_URL}/register", json=payload, timeout=3)
        resp.raise_for_status()
        data = resp.json()
        INSTANCE_ID = data["instance_id"]
        print(f"[REGISTER] Registered {SERVICE_NAME} with instance_id={INSTANCE_ID}")
    except Exception as e:
        print(f"[REGISTER] Failed to register {SERVICE_NAME}: {e}")


def deregister_from_registry() -> None:
    """
    Best-effort deregistration on shutdown.
    """
    global INSTANCE_ID
    if INSTANCE_ID is None:
        return

    payload = {"name": SERVICE_NAME, "instance_id": INSTANCE_ID}
    try:
        resp = requests.post(f"{REGISTRY_URL}/deregister", json=payload, timeout=3)
        if resp.status_code == 200:
            print(f"[DEREGISTER] Deregistered {SERVICE_NAME}/{INSTANCE_ID}")
        else:
            print(
                f"[DEREGISTER] Non-200 response for {SERVICE_NAME}/{INSTANCE_ID}: "
                f"{resp.status_code} {resp.text}"
            )
    except Exception as e:
        print(f"[DEREGISTER] Failed for {SERVICE_NAME}/{INSTANCE_ID}: {e}")
    finally:
        INSTANCE_ID = None


def heartbeat_loop() -> None:
    """
    Periodically send heartbeats while _running is True.
    TTL is enforced on the registry side via SERVICE_TTL_SECONDS.
    """
    global _running
    while _running:
        if INSTANCE_ID is None:
            time.sleep(5)
            continue

        try:
            hb_payload = {"name": SERVICE_NAME, "instance_id": INSTANCE_ID}
            resp = requests.post(
                f"{REGISTRY_URL}/heartbeat", json=hb_payload, timeout=3
            )
            if resp.status_code != 200:
                print(
                    f"[HEARTBEAT] Non-200 response for {SERVICE_NAME}/{INSTANCE_ID}: "
                    f"{resp.status_code} {resp.text}"
                )
            else:
                print(f"[HEARTBEAT] OK for {SERVICE_NAME}/{INSTANCE_ID}")
        except Exception as e:
            print(f"[HEARTBEAT] Failed for {SERVICE_NAME}: {e}")

        time.sleep(10)


@app.on_event("startup")
def on_startup() -> None:
    register_with_registry()
    threading.Thread(target=heartbeat_loop, daemon=True).start()


@app.on_event("shutdown")
def on_shutdown() -> None:
    """
    Stop heartbeat loop and deregister from the registry.
    """
    global _running
    _running = False
    deregister_from_registry()


@app.get("/health")
def health():
    return {"service": SERVICE_NAME, "status": "ok"}


@app.post("/revenue")
def add_revenue(event: RevenueEvent):
    record = {
        "amount": event.amount,
        "source": event.source,
        "timestamp": datetime.utcnow().isoformat() + "Z",
    }
    _revenue_events.append(record)
    return record


@app.get("/revenue/total")
def get_revenue_total():
    total = sum(e["amount"] for e in _revenue_events)
    return {"total": total, "currency": "CAD", "events": len(_revenue_events)}


@app.get("/revenue/events")
def list_revenue_events():
    return _revenue_events
