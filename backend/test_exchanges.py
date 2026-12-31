"""Tests for exchange permissions, history, codes, duplicates, quantity checks, and notifications.

Uses a temporary SQLite database so backend/symbioloop.db is never modified.
Run: python test_exchanges.py
"""
from __future__ import annotations
import os
import re
import tempfile
from datetime import datetime
from pathlib import Path

from fastapi import HTTPException

_TMP_DIR = tempfile.TemporaryDirectory()
os.environ["DATABASE_URL"] = f"sqlite:///{Path(_TMP_DIR.name) / 'test_symbioloop.db'}"

import main  # noqa: E402  (must import after setting DATABASE_URL)


def _reset_db():
    main.Base.metadata.drop_all(bind=main.engine)
    main.Base.metadata.create_all(bind=main.engine)


def _seed_entities(db, waste_qty=100.0, req_qty=100.0):
    supplier = main.Industry(name="Rubber Supplier", email="supplier@test.local", password_hash="x")
    buyer = main.Industry(name="Rubber Buyer", email="buyer@test.local", password_hash="x")
    other = main.Industry(name="Other Corp", email="other@test.local", password_hash="x")
    db.add_all([supplier, buyer, other])
    db.commit()
    for obj in (supplier, buyer, other):
        db.refresh(obj)
    waste = main.WasteListing(
        owner_id=supplier.id, material_type="NBR Scrap", quantity_kg=waste_qty, quality_percent=85, status="Available"
    )
    req = main.MaterialRequirement(
        owner_id=buyer.id, material_type="NBR Rubber", quantity_kg=req_qty, min_quality_percent=60, status="Open"
    )
    db.add_all([waste, req])
    db.commit()
    db.refresh(waste)
    db.refresh(req)
    return supplier, buyer, other, waste, req


def _expect_http(status_code, fn, contains=None):
    try:
        fn()
    except HTTPException as exc:
        assert exc.status_code == status_code, f"Expected {status_code}, got {exc.status_code}: {exc.detail}"
        if contains:
            assert contains.lower() in str(exc.detail).lower(), f"Expected '{contains}' in '{exc.detail}'"
        return exc
    raise AssertionError(f"Expected HTTPException({status_code}) but no exception was raised")


def test_exchange_code_format():
    _reset_db()
    with main.SessionLocal() as db:
        supplier, buyer, _, waste, req = _seed_entities(db)
        ex = main.create_exchange(
            main.ExchangeIn(waste_id=waste.id, requirement_id=req.id, quantity_kg=40), db=db, user=buyer
        )
        year = ex["created_at"].year
        assert ex["exchange_code"] == f"EX-{year}-{ex['id']:04d}"
        assert re.match(r"^EX-\d{4}-\d{4}$", ex["exchange_code"])


def test_buyer_initiated_permissions():
    _reset_db()
    with main.SessionLocal() as db:
        supplier, buyer, other, waste, req = _seed_entities(db, waste_qty=100, req_qty=100)
        ex = main.create_exchange(
            main.ExchangeIn(waste_id=waste.id, requirement_id=req.id, quantity_kg=40), db=db, user=buyer
        )
        assert ex["requested_by_id"] == buyer.id
        assert ex["allowed_actions"] == ["Cancelled"]

        # Sender (buyer) cannot accept or reject
        _expect_http(403, lambda: main.update_exchange(ex["id"], main.ExchangeStatusIn(status="Accepted"), db=db, user=buyer))
        _expect_http(403, lambda: main.update_exchange(ex["id"], main.ExchangeStatusIn(status="Rejected"), db=db, user=buyer))
        # Non-sender (supplier) cannot cancel while Requested
        _expect_http(403, lambda: main.update_exchange(ex["id"], main.ExchangeStatusIn(status="Cancelled"), db=db, user=supplier))
        # Unrelated industry blocked
        _expect_http(403, lambda: main.update_exchange(ex["id"], main.ExchangeStatusIn(status="Accepted"), db=db, user=other))

        # Supplier sees Accept/Reject; buyer can cancel their own Requested exchange
        sup_view = main.list_exchanges(db=db, user=supplier)[0]
        assert set(sup_view["allowed_actions"]) == {"Accepted", "Rejected"}
        cancelled = main.update_exchange(ex["id"], main.ExchangeStatusIn(status="Cancelled"), db=db, user=buyer)
        assert cancelled["status"] == "Cancelled"
        assert cancelled["allowed_actions"] == []

        # Create a new one and walk through Accepted -> Completed
        ex2 = main.create_exchange(
            main.ExchangeIn(waste_id=waste.id, requirement_id=req.id, quantity_kg=40), db=db, user=buyer
        )
        accepted = main.update_exchange(ex2["id"], main.ExchangeStatusIn(status="Accepted"), db=db, user=supplier)
        assert accepted["status"] == "Accepted"
        assert accepted["allowed_actions"] == ["Cancelled"]  # supplier cannot complete

        buyer_view = main.list_exchanges(db=db, user=buyer)[0]
        assert set(buyer_view["allowed_actions"]) == {"Completed", "Cancelled"}

        # Supplier cannot complete
        _expect_http(403, lambda: main.update_exchange(ex2["id"], main.ExchangeStatusIn(status="Completed"), db=db, user=supplier))

        # Buyer completes -> quantities deducted
        done = main.update_exchange(ex2["id"], main.ExchangeStatusIn(status="Completed"), db=db, user=buyer)
        assert done["status"] == "Completed"
        db.refresh(waste)
        db.refresh(req)
        assert waste.quantity_kg == 60
        assert req.quantity_kg == 60


def test_supplier_initiated_permissions_and_cancel_after_accept():
    _reset_db()
    with main.SessionLocal() as db:
        supplier, buyer, _, waste, req = _seed_entities(db)
        ex = main.create_exchange(
            main.ExchangeIn(waste_id=waste.id, requirement_id=req.id, quantity_kg=30), db=db, user=supplier
        )
        assert ex["requested_by_id"] == supplier.id
        assert ex["allowed_actions"] == ["Cancelled"]

        # Supplier sent it -> cannot accept/reject
        _expect_http(403, lambda: main.update_exchange(ex["id"], main.ExchangeStatusIn(status="Accepted"), db=db, user=supplier))
        _expect_http(403, lambda: main.update_exchange(ex["id"], main.ExchangeStatusIn(status="Rejected"), db=db, user=supplier))
        # Buyer did not send it -> cannot cancel while Requested
        _expect_http(403, lambda: main.update_exchange(ex["id"], main.ExchangeStatusIn(status="Cancelled"), db=db, user=buyer))

        # Buyer accepts, then either side (here supplier) can cancel
        main.update_exchange(ex["id"], main.ExchangeStatusIn(status="Accepted"), db=db, user=buyer)
        sup_view = main.list_exchanges(db=db, user=supplier)[0]
        assert sup_view["allowed_actions"] == ["Cancelled"]
        cancelled = main.update_exchange(ex["id"], main.ExchangeStatusIn(status="Cancelled"), db=db, user=supplier)
        assert cancelled["status"] == "Cancelled"

        # New request rejected by buyer
        ex2 = main.create_exchange(
            main.ExchangeIn(waste_id=waste.id, requirement_id=req.id, quantity_kg=30), db=db, user=supplier
        )
        rejected = main.update_exchange(ex2["id"], main.ExchangeStatusIn(status="Rejected"), db=db, user=buyer)
        assert rejected["status"] == "Rejected"
        assert rejected["allowed_actions"] == []


def test_old_record_without_history_defaults_to_buyer_as_sender():
    _reset_db()
    with main.SessionLocal() as db:
        supplier, buyer, _, waste, req = _seed_entities(db)
        old = main.Exchange(
            waste_id=waste.id,
            requirement_id=req.id,
            supplier_id=supplier.id,
            buyer_id=buyer.id,
            quantity_kg=25,
            status="Requested",
            created_at=datetime(2025, 11, 10, 9, 0, 0),
        )
        db.add(old)
        db.commit()
        db.refresh(old)

        buyer_view = main.list_exchanges(db=db, user=buyer)[0]
        assert buyer_view["exchange_code"] == f"EX-2025-{old.id:04d}"
        assert buyer_view["requested_by_id"] == buyer.id
        assert buyer_view["allowed_actions"] == ["Cancelled"]
        assert buyer_view["history"] == []

        _expect_http(403, lambda: main.update_exchange(old.id, main.ExchangeStatusIn(status="Accepted"), db=db, user=buyer))
        _expect_http(403, lambda: main.update_exchange(old.id, main.ExchangeStatusIn(status="Rejected"), db=db, user=buyer))
        _expect_http(403, lambda: main.update_exchange(old.id, main.ExchangeStatusIn(status="Cancelled"), db=db, user=supplier))

        sup_view = main.list_exchanges(db=db, user=supplier)[0]
        assert set(sup_view["allowed_actions"]) == {"Accepted", "Rejected"}
        accepted = main.update_exchange(old.id, main.ExchangeStatusIn(status="Accepted"), db=db, user=supplier)
        assert accepted["status"] == "Accepted"


def test_duplicate_active_exchange_blocked():
    _reset_db()
    with main.SessionLocal() as db:
        supplier, buyer, _, waste, req = _seed_entities(db, waste_qty=100, req_qty=100)
        first = main.create_exchange(
            main.ExchangeIn(waste_id=waste.id, requirement_id=req.id, quantity_kg=20), db=db, user=buyer
        )
        # Blocked while Requested
        _expect_http(
            409,
            lambda: main.create_exchange(
                main.ExchangeIn(waste_id=waste.id, requirement_id=req.id, quantity_kg=10), db=db, user=supplier
            ),
            contains="active exchange",
        )
        # Blocked while Accepted
        main.update_exchange(first["id"], main.ExchangeStatusIn(status="Accepted"), db=db, user=supplier)
        _expect_http(
            409,
            lambda: main.create_exchange(
                main.ExchangeIn(waste_id=waste.id, requirement_id=req.id, quantity_kg=10), db=db, user=buyer
            ),
            contains="active exchange",
        )
        # Allowed again after Rejected/Cancelled/Completed
        main.update_exchange(first["id"], main.ExchangeStatusIn(status="Cancelled"), db=db, user=buyer)
        second = main.create_exchange(
            main.ExchangeIn(waste_id=waste.id, requirement_id=req.id, quantity_kg=20), db=db, user=buyer
        )
        assert second["id"] != first["id"]
        main.update_exchange(second["id"], main.ExchangeStatusIn(status="Rejected"), db=db, user=supplier)
        third = main.create_exchange(
            main.ExchangeIn(waste_id=waste.id, requirement_id=req.id, quantity_kg=20), db=db, user=buyer
        )
        assert third["status"] == "Requested"


def test_insufficient_quantity_on_accept_and_complete():
    _reset_db()
    with main.SessionLocal() as db:
        supplier, buyer, _, waste, req = _seed_entities(db, waste_qty=100, req_qty=100)
        ex = main.create_exchange(
            main.ExchangeIn(waste_id=waste.id, requirement_id=req.id, quantity_kg=60), db=db, user=buyer
        )
        # Reduce available waste before accept
        waste.quantity_kg = 50
        db.commit()
        _expect_http(
            400,
            lambda: main.update_exchange(ex["id"], main.ExchangeStatusIn(status="Accepted"), db=db, user=supplier),
            contains="not enough waste quantity left",
        )
        db.refresh(db.get(main.Exchange, ex["id"]))
        assert db.get(main.Exchange, ex["id"]).status == "Requested"

        # Restore waste, accept, then reduce requirement before complete
        waste.quantity_kg = 100
        db.commit()
        main.update_exchange(ex["id"], main.ExchangeStatusIn(status="Accepted"), db=db, user=supplier)
        req.quantity_kg = 40
        db.commit()
        _expect_http(
            400,
            lambda: main.update_exchange(ex["id"], main.ExchangeStatusIn(status="Completed"), db=db, user=buyer),
            contains="not enough requirement quantity left",
        )
        assert db.get(main.Exchange, ex["id"]).status == "Accepted"
        # Ensure failed complete did not add a Completed history row
        statuses = [h.status for h in db.query(main.ExchangeHistory).filter_by(exchange_id=ex["id"]).all()]
        assert statuses == ["Requested", "Accepted"]


def test_history_and_notifications():
    _reset_db()
    with main.SessionLocal() as db:
        supplier, buyer, other, waste, req = _seed_entities(db)
        ex = main.create_exchange(
            main.ExchangeIn(waste_id=waste.id, requirement_id=req.id, quantity_kg=25), db=db, user=buyer
        )
        # Supplier notified, buyer not notified
        sup_notifs = main.list_notifications(db=db, user=supplier, limit=30)
        buy_notifs = main.list_notifications(db=db, user=buyer, limit=30)
        assert sup_notifs["unread_count"] == 1
        assert buy_notifs["unread_count"] == 0
        assert ex["exchange_code"] in sup_notifs["items"][0]["message"]

        # Accept -> buyer notified
        main.update_exchange(ex["id"], main.ExchangeStatusIn(status="Accepted"), db=db, user=supplier)
        assert main.list_notifications(db=db, user=buyer, limit=30)["unread_count"] == 1

        # Complete -> supplier notified, history has all 3 steps in order
        done = main.update_exchange(ex["id"], main.ExchangeStatusIn(status="Completed"), db=db, user=buyer)
        assert [h["status"] for h in done["history"]] == ["Requested", "Accepted", "Completed"]
        assert [h["changed_by_id"] for h in done["history"]] == [buyer.id, supplier.id, buyer.id]
        sup_notifs = main.list_notifications(db=db, user=supplier, limit=30)
        assert sup_notifs["unread_count"] == 2

        # Other user cannot mark supplier's notification read
        notif_id = sup_notifs["items"][0]["id"]
        _expect_http(403, lambda: main.mark_notification_read(notif_id, db=db, user=other))

        # Supplier marks one read, then marks all read
        main.mark_notification_read(notif_id, db=db, user=supplier)
        assert main.list_notifications(db=db, user=supplier, limit=30)["unread_count"] == 1
        res = main.mark_all_notifications_read(db=db, user=supplier)
        assert res["marked_read"] == 1
        assert main.list_notifications(db=db, user=supplier, limit=30)["unread_count"] == 0


def test_material_match_handles_generic_rubber_scrap():
    assert main.material_match("NBR Moulding flash", "Rubber scrap") is True
    assert main.material_match("Mixed / unknown Mixed scrap", "Rubber scrap") is True
    assert main.material_match("NBR Moulding flash", "NBR Rubber scrap") is True
    assert main.material_match("NBR Moulding flash", "EPDM Rubber scrap") is False


def test_invalid_transitions_and_terminal_states():
    _reset_db()
    with main.SessionLocal() as db:
        supplier, buyer, _, waste, req = _seed_entities(db)
        ex = main.create_exchange(
            main.ExchangeIn(waste_id=waste.id, requirement_id=req.id, quantity_kg=25), db=db, user=buyer
        )
        # Cannot jump straight from Requested to Completed
        _expect_http(400, lambda: main.update_exchange(ex["id"], main.ExchangeStatusIn(status="Completed"), db=db, user=buyer))
        # Reject is terminal
        main.update_exchange(ex["id"], main.ExchangeStatusIn(status="Rejected"), db=db, user=supplier)
        _expect_http(400, lambda: main.update_exchange(ex["id"], main.ExchangeStatusIn(status="Accepted"), db=db, user=supplier))
        _expect_http(400, lambda: main.update_exchange(ex["id"], main.ExchangeStatusIn(status="Cancelled"), db=db, user=buyer))


if __name__ == "__main__":
    try:
        for name, fn in list(globals().items()):
            if name.startswith("test_"):
                fn()
                print("ok", name)
    finally:
        main.engine.dispose()
        _TMP_DIR.cleanup()
