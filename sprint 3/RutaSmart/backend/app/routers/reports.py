import csv
import io
from datetime import date, timedelta

from fastapi import APIRouter, Depends, HTTPException, Response, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database import get_db
from app.deps import staff
from app.models import Driver, Route, RoutePlan, RouteStop, StopStatus, User
from app.schemas import KpiDayOut, KpiReportOut

router = APIRouter(prefix="/api/reports", tags=["Reportes operativos"])


def _report(start_date: date, end_date: date, driver_id: int | None, db: Session):
    if end_date < start_date:
        raise HTTPException(
            status.HTTP_422_UNPROCESSABLE_ENTITY, "La fecha final precede a la inicial"
        )
    if (end_date - start_date).days > 366:
        raise HTTPException(
            status.HTTP_422_UNPROCESSABLE_ENTITY, "El rango máximo del informe es un año"
        )
    if driver_id is not None and db.get(Driver, driver_id) is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Conductor no encontrado")

    query = (
        select(RouteStop, RoutePlan.plan_date, Route.driver_id)
        .join(Route, RouteStop.route_id == Route.id)
        .join(RoutePlan, Route.plan_id == RoutePlan.id)
        .where(
            RoutePlan.plan_date >= start_date,
            RoutePlan.plan_date <= end_date,
            RouteStop.status.in_([StopStatus.delivered, StopStatus.failed]),
        )
        .order_by(RoutePlan.plan_date, RouteStop.completed_at)
    )
    if driver_id is not None:
        query = query.where(Route.driver_id == driver_id)
    stops = db.execute(query).all()

    grouped: dict[date, list[RouteStop]] = {}
    for stop, plan_date, _ in stops:
        grouped.setdefault(plan_date, []).append(stop)

    def summarize(items: list[RouteStop], on_date: date) -> KpiDayOut:
        delivered = sum(item.status == StopStatus.delivered for item in items)
        failed = sum(item.status == StopStatus.failed for item in items)
        durations = [
            (item.completed_at - item.arrived_at).total_seconds() / 60
            for item in items
            if item.completed_at is not None and item.arrived_at is not None
        ]
        total = delivered + failed
        return KpiDayOut(
            date=on_date,
            delivered=delivered,
            failed=failed,
            total=total,
            avg_minutes=round(sum(durations) / len(durations), 1) if durations else None,
            success_rate_pct=round(delivered * 100 / total, 1) if total else None,
        )

    daily = [
        summarize(
            grouped.get(start_date + timedelta(days=offset), []),
            start_date + timedelta(days=offset),
        )
        for offset in range((end_date - start_date).days + 1)
    ]
    delivered = sum(day.delivered for day in daily)
    failed = sum(day.failed for day in daily)
    total = delivered + failed
    all_durations = [
        (stop.completed_at - stop.arrived_at).total_seconds() / 60
        for stop, _, _ in stops
        if stop.completed_at is not None and stop.arrived_at is not None
    ]
    return KpiReportOut(
        start_date=start_date,
        end_date=end_date,
        driver_id=driver_id,
        delivered=delivered,
        failed=failed,
        total=total,
        avg_minutes=round(sum(all_durations) / len(all_durations), 1) if all_durations else None,
        success_rate_pct=round(delivered * 100 / total, 1) if total else None,
        days=daily,
    )


@router.get("/kpis", response_model=KpiReportOut)
def kpis(
    start_date: date,
    end_date: date,
    driver_id: int | None = None,
    db: Session = Depends(get_db),
    _: User = Depends(staff),
):
    return _report(start_date, end_date, driver_id, db)


@router.get("/kpis/export.csv")
def export_kpis(
    start_date: date,
    end_date: date,
    driver_id: int | None = None,
    db: Session = Depends(get_db),
    _: User = Depends(staff),
):
    report = _report(start_date, end_date, driver_id, db)
    output = io.StringIO(newline="")
    writer = csv.writer(output)
    writer.writerow(
        ["fecha", "entregadas", "fallidas", "total", "promedio_minutos", "tasa_exito_pct"]
    )
    for day in report.days:
        writer.writerow(
            [
                day.date.isoformat(),
                day.delivered,
                day.failed,
                day.total,
                day.avg_minutes if day.avg_minutes is not None else "",
                day.success_rate_pct if day.success_rate_pct is not None else "",
            ]
        )
    return Response(
        content="\ufeff" + output.getvalue(),
        media_type="text/csv; charset=utf-8",
        headers={"Content-Disposition": 'attachment; filename="rutasmart-kpis.csv"'},
    )
