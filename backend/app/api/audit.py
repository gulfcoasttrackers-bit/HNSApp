from fastapi import APIRouter
from app.services import security_auditor

router = APIRouter(prefix="/audit", tags=["audit"])


@router.get("")
async def get_audit():
    """Run security audit and return findings."""
    return await security_auditor.run_audit()
