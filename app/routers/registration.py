"""Public registration and email confirmation endpoints."""

from fastapi import APIRouter, BackgroundTasks, Request, status

from app.config import settings
from app.dependencies import DbSession
from app.rate_limit import limiter
from app.schemas.auth import EmailConfirmationRequest, PasswordResetRequest, RegistrationRequest
from app.services.email_verification import GENERIC_RESPONSE, ServiceEmailVerification

registration = APIRouter(prefix="/registration", tags=["Registration"])


@registration.post("", status_code=status.HTTP_202_ACCEPTED)
@limiter.limit(settings.rate_limit_email_confirmation)
def register(
    request: Request,
    payload: RegistrationRequest,
    background_tasks: BackgroundTasks,
    db: DbSession,
) -> dict[str, str]:
    service = ServiceEmailVerification(db)
    email_data = service.register(payload)
    db.commit()
    background_tasks.add_task(service.send_email, *email_data)
    return {"message": GENERIC_RESPONSE}


@registration.post("/confirmation/request", status_code=status.HTTP_202_ACCEPTED)
@limiter.limit(settings.rate_limit_email_confirmation)
def request_confirmation(
    request: Request,
    payload: PasswordResetRequest,
    background_tasks: BackgroundTasks,
    db: DbSession,
) -> dict[str, str]:
    service = ServiceEmailVerification(db)
    email_data = service.request_confirmation(str(payload.email))
    if email_data is not None:
        db.commit()
        background_tasks.add_task(service.send_email, *email_data)
    return {"message": GENERIC_RESPONSE}


@registration.post("/confirmation/confirm", status_code=status.HTTP_204_NO_CONTENT)
@limiter.limit(settings.rate_limit_email_confirmation)
def confirm_email(request: Request, payload: EmailConfirmationRequest, db: DbSession) -> None:
    ServiceEmailVerification(db).confirm(payload.token)
