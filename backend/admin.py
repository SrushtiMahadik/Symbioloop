"""Admin panel API. The admin account comes from ADMIN_EMAIL and ADMIN_PASSWORD in backend/.env."""
import os, secrets
from datetime import datetime, timedelta, timezone
from fastapi import APIRouter, Depends, HTTPException
from fastapi.security import HTTPBearer
from jose import jwt, JWTError
from pydantic import BaseModel
from sqlalchemy import String, Integer, DateTime, Text
from sqlalchemy.orm import Mapped, mapped_column

class AdminLogin(BaseModel): email: str; password: str
class ActiveIn(BaseModel): is_active: bool

def build_router(m):
    """m is the main module, which owns the database models."""
    class AdminLog(m.Base):
        __tablename__ = "admin_activity_logs"
        id: Mapped[int] = mapped_column(Integer, primary_key=True)
        action: Mapped[str] = mapped_column(String(80))
        detail: Mapped[str] = mapped_column(Text, default="")
        created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    AdminLog.__table__.create(bind=m.engine, checkfirst=True)

    router = APIRouter(prefix="/api/admin", tags=["admin"])
    bearer = HTTPBearer(auto_error=False)

    def admin(credentials=Depends(bearer)):
        try:
            payload = jwt.decode(credentials.credentials, m.JWT_SECRET, algorithms=[m.JWT_ALGORITHM]) if credentials else {}
        except JWTError:
            payload = {}
        if payload.get("role") != "admin":
            raise HTTPException(401, "Admin login required")

    def log(db, action, detail):
        db.add(AdminLog(action=action, detail=detail))

    @router.post("/login")
    def login(data: AdminLogin, db=Depends(m.get_db)):
        email, password = os.getenv("ADMIN_EMAIL", ""), os.getenv("ADMIN_PASSWORD", "")
        if not email or len(password) < 8:
            raise HTTPException(503, "Admin is not set up. Add ADMIN_EMAIL and ADMIN_PASSWORD (8+ characters) to backend/.env")
        ok_email = secrets.compare_digest(data.email.strip().lower().encode(), email.strip().lower().encode())
        ok_password = secrets.compare_digest(data.password.encode(), password.encode())
        if not (ok_email and ok_password):
            log(db, "Failed login", data.email[:200]); db.commit()
            raise HTTPException(401, "Incorrect admin email or password")
        log(db, "Login", "Admin signed in"); db.commit()
        expires = datetime.now(timezone.utc) + timedelta(hours=2)
        return {"access_token": jwt.encode({"sub": "admin", "role": "admin", "exp": expires}, m.JWT_SECRET, algorithm=m.JWT_ALGORITHM)}

    @router.get("/overview", dependencies=[Depends(admin)])
    def overview(db=Depends(m.get_db)):
        names = {u.id: u.name for u in db.query(m.Industry).all()}
        wastes = db.query(m.WasteListing).all()
        reqs = db.query(m.MaterialRequirement).all()
        exchanges = db.query(m.Exchange).order_by(m.Exchange.created_at.desc()).all()
        users = [{"id": u.id, "name": u.name, "email": u.email, "industry_type": u.industry_type, "location": u.location,
                  "is_active": u.is_active, "listings": sum(w.owner_id == u.id for w in wastes),
                  "requirements": sum(r.owner_id == u.id for r in reqs)} for u in db.query(m.Industry).order_by(m.Industry.name).all()]
        by_status = {s: sum(e.status == s for e in exchanges) for s in ["Requested", "Accepted", "Completed", "Rejected", "Cancelled"]}
        return {
            "stats": {"users": len(users), "suppliers": sum(u["listings"] > 0 for u in users), "buyers": sum(u["requirements"] > 0 for u in users),
                      "listings": len(wastes), "requirements": len(reqs), "exchanges": len(exchanges),
                      "reused_kg": round(sum(e.quantity_kg for e in exchanges if e.status == "Completed"), 2)},
            "exchanges_by_status": by_status,
            "users": users,
            "exchanges": [{"id": e.id, "code": m.exchange_code(e), "supplier": names.get(e.supplier_id), "buyer": names.get(e.buyer_id),
                           "quantity_kg": e.quantity_kg, "status": e.status, "created_at": e.created_at} for e in exchanges],
            "logs": [{"id": x.id, "action": x.action, "detail": x.detail, "created_at": x.created_at.isoformat() + "Z"}
                     for x in db.query(AdminLog).order_by(AdminLog.id.desc()).limit(100).all()],
        }

    @router.patch("/users/{user_id}", dependencies=[Depends(admin)])
    def set_active(user_id: int, data: ActiveIn, db=Depends(m.get_db)):
        user = db.get(m.Industry, user_id)
        if not user: raise HTTPException(404, "User not found")
        user.is_active = data.is_active
        log(db, "User activated" if data.is_active else "User deactivated", f"{user.name} ({user.email})"); db.commit()
        return {"id": user.id, "is_active": user.is_active}

    @router.post("/exchanges/{exchange_id}/cancel", dependencies=[Depends(admin)])
    def cancel(exchange_id: int, db=Depends(m.get_db)):
        ex = db.get(m.Exchange, exchange_id)
        if not ex: raise HTTPException(404, "Exchange not found")
        if ex.status not in ("Requested", "Accepted"): raise HTTPException(400, f"A {ex.status} exchange cannot be cancelled")
        ex.status = "Cancelled"
        for company in (ex.supplier_id, ex.buyer_id):
            db.add(m.Notification(recipient_id=company, exchange_id=ex.id, title="Exchange cancelled by admin",
                                  message=f"{m.exchange_code(ex)} was cancelled by the platform admin."))
        log(db, "Exchange cancelled", m.exchange_code(ex)); db.commit()
        return {"id": ex.id, "status": ex.status}

    return router
