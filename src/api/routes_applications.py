from fastapi import APIRouter, Depends
from pydantic import BaseModel
from sqlalchemy.orm import Session

from infra.db.session import get_session

router = APIRouter(prefix="/applications", tags=["applications"])


class ApproveRequest(BaseModel):
    draft_id: str


@router.post("/approve")
def approve_application_endpoint(
    request: ApproveRequest,
    db: Session = Depends(get_session),  # noqa: B008
):
    return {"status": "approved"}
