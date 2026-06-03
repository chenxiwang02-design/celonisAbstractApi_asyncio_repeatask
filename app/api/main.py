from api.routes import ocr
from fastapi import APIRouter

router = APIRouter()
router.include_router(ocr.router, tags=["ocr"], prefix="/abstract")