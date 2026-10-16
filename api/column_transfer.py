"""API aditiva de verificaciones locales; ingeniería exclusivamente en engine."""
from fastapi import APIRouter
from fastapi.responses import HTMLResponse
from engine.domain.column_transfer import ColumnTransferRequest, ColumnTransferResult
from engine.foundation.column_transfer import check_column_transfer
from engine.reports.column_transfer_report import render_column_transfer_report

router = APIRouter(prefix="/api", tags=["Transmisión columna–zapata"])


@router.post("/column-transfer/check", response_model=ColumnTransferResult)
def column_transfer_check(request: ColumnTransferRequest):
    return check_column_transfer(request)


@router.post("/column-transfer/report", response_class=HTMLResponse)
def column_transfer_report(request: ColumnTransferRequest):
    return render_column_transfer_report(check_column_transfer(request))


from engine.reinforcement.beam_layout import BeamLayoutRequest, BeamLayoutResult, check_beam_layout


@router.post("/beam-layout/check", response_model=BeamLayoutResult)
def beam_layout_check(request: BeamLayoutRequest):
    return check_beam_layout(request)

from engine.reports.beam_layout_report import render_beam_layout_report


@router.post("/beam-layout/report", response_class=HTMLResponse)
def beam_layout_report(request: BeamLayoutRequest):
    return render_beam_layout_report(check_beam_layout(request))


from api.column_transfer_association import router as association_router
router.include_router(association_router)
