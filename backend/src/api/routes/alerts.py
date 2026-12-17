from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from api.dependencies.auth_dependencies import get_current_user
from database import get_db

from models.price_alarm_model import PriceAlarm
from schemas.price_alert_schema import CreateAlertSchema, AlertResponseSchema
router = APIRouter(tags=["alerts"])

@router.post("/api/create-alert", response_model=AlertResponseSchema)
def create_alert(
    payload: CreateAlertSchema,
    db: Session = Depends(get_db),
    current_user_payload: dict = Depends(get_current_user)
):
    user_id = int(current_user_payload.get("sub"))

    new_alert = PriceAlarm(
        **payload.model_dump(),
        user_id=user_id
    )

    db.add(new_alert)
    db.commit()
    db.refresh(new_alert)

    return new_alert


@router.get("/api/alerts", response_model=list[AlertResponseSchema])
def get_user_alerts(db: Session = Depends(get_db),
                    current_user_payload: dict = Depends(get_current_user)):
    user_id = int(current_user_payload.get("sub"))

    user_alerts = db.query(PriceAlarm).filter(PriceAlarm.user_id == user_id).all()
    return user_alerts

@router.delete("/api/alerts/{alert_id}")
def delete_alert(
    alert_id: int,
    db: Session = Depends(get_db),
    current_user_payload: dict = Depends(get_current_user)
):
    user_id = int(current_user_payload.get("sub"))

    alert = db.query(PriceAlarm).filter(
        PriceAlarm.id == alert_id,
        PriceAlarm.user_id == user_id
    ).first()

    if not alert:
        from fastapi import HTTPException
        raise HTTPException(
            status_code=404,
            detail="Alarm nicht gefunden"
        )

    db.delete(alert)
    db.commit()

    return {"message": "Alarm erfolgreich gelöscht"}