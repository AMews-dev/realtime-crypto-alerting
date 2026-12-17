
from fastapi import APIRouter, Depends

from sqlalchemy.orm import Session

from database import get_db
from security import get_current_user

from models.notification_preference_model import NotificationPreference
from schemas.notification_schema import (
    NotificationPreferenceUpdate,
    NotificationPreferenceResponse,
)

router = APIRouter(
    prefix="/api/notifications",
    tags=["notifications"],
)


@router.get(
    "/preferences",
    response_model=NotificationPreferenceResponse,
)
def get_notification_preferences(
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user),
):
    user_id = int(current_user["sub"])

    preference = db.query(NotificationPreference).filter(
        NotificationPreference.user_id == user_id
    ).first()

    if preference is None:
        preference = NotificationPreference(user_id=user_id)
        db.add(preference)
        db.commit()
        db.refresh(preference)

    return preference


@router.put(
    "/preferences",
    response_model=NotificationPreferenceResponse,
)
def update_notification_preferences(
    payload: NotificationPreferenceUpdate,
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user),
):
    user_id = int(current_user["sub"])

    preference = db.query(NotificationPreference).filter(
        NotificationPreference.user_id == user_id
    ).first()

    if preference is None:
        preference = NotificationPreference(user_id=user_id)
        db.add(preference)

    data = payload.model_dump(exclude_unset=True)

    # Nur Einstellungen ändern, niemals Verifizierung freischalten.
    for key, value in data.items():
        setattr(preference, key, value)

    db.commit()
    db.refresh(preference)

    return preference
