import sqlite3
from typing import Literal, Optional
from fastapi import FastAPI, Depends, Query, HTTPException, status
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field
from app.database import get_db

app = FastAPI(
    title="Mini Ops Registry API",
    description="API จำลองสำหรับวิเคราะห์ภาระงานและจุดเสี่ยงของระบบ Ops",
    version="0.1.0"
)

# ============================================================================
# Pydantic Schemas สำหรับตรวจสอบข้อมูล Request Body (POST / PATCH / DELETE)
# ============================================================================
class ResponsibilityCreate(BaseModel):
    app_id: int = Field(..., gt=0, description="รหัสระบบจากตาราง apps_catalog")
    staff_id: int = Field(..., gt=0, description="รหัสพนักงานผู้รับผิดชอบ")
    owner_level: Literal["Primary", "Backup", "Reviewer"] = Field(
        ..., description="ระดับความรับผิดชอบ"
    )
    workload_weight: int = Field(
        ..., ge=1, le=5, description="คะแนนภาระงาน (1-5)"
    )
    changed_by: int = Field(
        ..., gt=0, description="รหัสพนักงานผู้ทำรายการมอบหมายงาน"
    )


class ResponsibilityUpdate(BaseModel):
    owner_level: Optional[Literal["Primary", "Backup", "Reviewer"]] = Field(
        default=None, description="ระดับความรับผิดชอบใหม่ (ถ้าไม่แก้ไม่ต้องส่ง)"
    )
    workload_weight: Optional[int] = Field(
        default=None, ge=1, le=5, description="คะแนนภาระงานใหม่ 1-5 (ถ้าไม่แก้ไม่ต้องส่ง)"
    )
    changed_by: int = Field(..., gt=0, description="รหัสพนักงานผู้ทำรายการแก้ไข")


class ResponsibilityDelete(BaseModel):
    changed_by: int = Field(..., gt=0, description="รหัสพนักงานผู้ทำรายการถอนงาน")

class HandoverRequest(BaseModel):
    to_staff_id: int = Field(..., gt=0, description="รหัสพนักงานผู้รับมอบงานต่อ")
    changed_by: int = Field(..., gt=0, description="รหัสผู้ทำรายการ")
    deactivate_source: bool = Field(default=False, description="ตั้งสถานะผู้โอนเป็นไม่ใช้งาน (Offboard)")

class HandoverRequest(BaseModel):
    to_staff_id: int = Field(..., gt=0, description="รหัสพนักงานผู้รับมอบงานต่อ")
    changed_by: int = Field(..., gt=0, description="รหัสผู้ทำรายการ")
    deactivate_source: bool = Field(default=False, description="ตั้งสถานะผู้โอนเป็นไม่ใช้งาน (Offboard)")
    resp_ids: Optional[list[int]] = Field(default=None, description="รายการ resp_id ที่ต้องการโอน (ถ้าว่างจะโอนทั้งหมด)")


class AppMAUpdate(BaseModel):
    ma_status: Literal["ACTIVE", "EXPIRED", "PENDING"]
    ma_expire_date: Optional[str] = Field(default=None, pattern=r"^\d{4}-\d{2}-\d{2}$")
    changed_by: int = Field(..., gt=0)


class StaffCreate(BaseModel):
    full_name: str = Field(..., min_length=1, max_length=100)
    role: str = Field(..., min_length=1, max_length=50)
    department: str = Field(..., min_length=1, max_length=50)
    changed_by: int = Field(..., gt=0)


class AppCreate(BaseModel):
    app_code: str = Field(..., min_length=1, max_length=20)
    app_name: str = Field(..., min_length=1, max_length=100)
    env: Literal["PROD", "UAT", "DEV"]
    ma_status: Literal["ACTIVE", "EXPIRED", "PENDING"]
    ma_expire_date: Optional[str] = Field(default=None, pattern=r"^\d{4}-\d{2}-\d{2}$")
    changed_by: int = Field(..., gt=0)


# ============================================================================
# Health Check & Analytics Endpoints (GET)
# ============================================================================
@app.get("/", tags=["Health Check"])
def read_root():
    return {"status": "ok", "message": "Mini Ops Registry API is running"}


# 0. ข้อมูลอ้างอิงสำหรับ Dropdown และ Data Grid Detail
@app.get("/api/staff", tags=["Catalog"])
def list_staff(db: sqlite3.Connection = Depends(get_db)):
    rows = db.execute(
        "SELECT staff_id, full_name, role, department, is_active FROM staff WHERE is_active = 1 ORDER BY staff_id ASC;"
    ).fetchall()
    return {"data": [dict(row) for row in rows]}


@app.get("/api/apps", tags=["Catalog"])
def list_apps(db: sqlite3.Connection = Depends(get_db)):
    rows = db.execute(
        "SELECT app_id, app_code, app_name, env, ma_status, ma_expire_date FROM apps_catalog ORDER BY app_id ASC;"
    ).fetchall()
    return {"data": [dict(row) for row in rows]}


@app.get("/api/apps/detail", tags=["Catalog"])
def get_apps_detail(db: sqlite3.Connection = Depends(get_db)):
    apps = db.execute(
        """
        SELECT
            app_id,
            app_code,
            app_name,
            env,
            ma_status,
            ma_expire_date,
            CASE
                WHEN ma_expire_date IS NOT NULL
                THEN CAST(julianday(ma_expire_date) - julianday(date('now')) AS INTEGER)
                ELSE NULL
            END AS days_until_expiry
        FROM apps_catalog
        ORDER BY
            CASE WHEN ma_expire_date IS NULL THEN 1 ELSE 0 END ASC,
            ma_expire_date ASC,
            app_id ASC;
        """
    ).fetchall()

    owners = db.execute(
        """
        SELECT
            r.resp_id,
            r.app_id,
            r.staff_id,
            s.full_name,
            s.role,
            r.owner_level,
            r.workload_weight
        FROM responsibilities r
        INNER JOIN staff s ON r.staff_id = s.staff_id
        WHERE s.is_active = 1
        ORDER BY r.app_id ASC, r.owner_level ASC, s.full_name ASC;
        """
    ).fetchall()

    grouped = {}
    for o in owners:
        item = dict(o)
        app_id = item["app_id"]
        if app_id not in grouped:
            grouped[app_id] = {"Primary": [], "Backup": [], "Reviewer": []}
        grouped[app_id][item["owner_level"]].append(item)

    result = []
    for a in apps:
        app_dict = dict(a)
        days = app_dict["days_until_expiry"]
        if days is None:
            app_dict["ma_expiry_flag"] = "NONE"
        elif days < 0:
            app_dict["ma_expiry_flag"] = "EXPIRED"
        elif days <= 30:
            app_dict["ma_expiry_flag"] = "EXPIRING_SOON"
        else:
            app_dict["ma_expiry_flag"] = "OK"

        roles = grouped.get(app_dict["app_id"], {"Primary": [], "Backup": [], "Reviewer": []})
        app_dict["primary"] = roles["Primary"]
        app_dict["backup"] = roles["Backup"]
        app_dict["reviewer"] = roles["Reviewer"]
        result.append(app_dict)

    return {"data": result}


@app.get("/api/responsibilities", tags=["Responsibilities"])
def list_responsibilities(db: sqlite3.Connection = Depends(get_db)):
    query = """
        SELECT 
            r.resp_id,
            r.app_id,
            a.app_code,
            a.app_name,
            a.env,
            a.ma_status,
            r.staff_id,
            s.full_name,
            r.owner_level,
            r.workload_weight,
            r.assigned_at
        FROM responsibilities r
        INNER JOIN apps_catalog a ON r.app_id = a.app_id
        INNER JOIN staff s ON r.staff_id = s.staff_id
        ORDER BY r.staff_id ASC, r.workload_weight DESC, a.app_code ASC;
    """
    rows = db.execute(query).fetchall()
    return {"data": [dict(row) for row in rows]}


# 1. เช็กภาระงานรายบุคคล (Workload Summary)
@app.get("/api/analytics/workload", tags=["Analytics"])
def get_staff_workload(db: sqlite3.Connection = Depends(get_db)):
    query = """
        SELECT 
            s.staff_id,
            s.full_name,
            s.role,
            s.department,
            COUNT(r.resp_id) AS total_apps,
            COALESCE(SUM(r.workload_weight), 0) AS total_workload_score
        FROM staff s
        LEFT JOIN responsibilities r ON s.staff_id = r.staff_id
        WHERE s.is_active = 1
        GROUP BY s.staff_id, s.full_name, s.role, s.department
        ORDER BY total_workload_score DESC, total_apps DESC;
    """
    rows = db.execute(query).fetchall()
    return {"data": [dict(row) for row in rows]}


# 2. หาจุดเสี่ยงของระบบ (Single Point of Failure - SPOF)
@app.get("/api/analytics/spof", tags=["Analytics"])
def get_spof_apps(db: sqlite3.Connection = Depends(get_db)):
    query = """
        SELECT 
            a.app_code,
            a.app_name,
            a.env,
            a.ma_status,
            COUNT(CASE WHEN r.owner_level = 'Primary' THEN 1 END) AS primary_count,
            COUNT(CASE WHEN r.owner_level = 'Backup' THEN 1 END) AS backup_count
        FROM apps_catalog a
        LEFT JOIN responsibilities r ON a.app_id = r.app_id
        GROUP BY a.app_id, a.app_code, a.app_name, a.env, a.ma_status
        HAVING primary_count <= 1 AND backup_count = 0
        ORDER BY a.env ASC;
    """
    rows = db.execute(query).fetchall()
    return {"risk_count": len(rows), "data": [dict(row) for row in rows]}


# 3. จัดอันดับคนแบกงานหนักสุดในแต่ละแผนก (Department Workload Ranking)
@app.get("/api/analytics/department-ranking", tags=["Analytics"])
def get_department_ranking(db: sqlite3.Connection = Depends(get_db)):
    query = """
        WITH StaffWorkload AS (
            SELECT 
                s.staff_id,
                s.full_name,
                s.department,
                COALESCE(SUM(r.workload_weight), 0) AS total_score
            FROM staff s
            LEFT JOIN responsibilities r ON s.staff_id = r.staff_id
            WHERE s.is_active = 1
            GROUP BY s.staff_id, s.full_name, s.department
        )
        SELECT 
            department,
            full_name,
            total_score,
            RANK() OVER (
                PARTITION BY department 
                ORDER BY total_score DESC
            ) AS dept_rank
        FROM StaffWorkload
        ORDER BY department, dept_rank;
    """
    rows = db.execute(query).fetchall()
    return {"data": [dict(row) for row in rows]}


# 4. ติดตามประวัติการสลับคนดูแลงานย้อนหลัง (Recent Audit Logs)
@app.get("/api/audit-logs", tags=["Audit Logs"])
def get_recent_audit_logs(
    days: int = Query(default=7, ge=1, le=90, description="จำนวนวันย้อนหลังที่ต้องการดูประวัติ"),
    db: sqlite3.Connection = Depends(get_db)
):
    query = """
        SELECT 
            l.log_id,
            l.target_table,
            l.action_type,
            l.detail,
            s.full_name AS actor_name,
            s.role AS actor_role,
            l.created_at
        FROM audit_logs l
        INNER JOIN staff s ON l.changed_by = s.staff_id
        WHERE l.created_at >= datetime('now', '-' || ? || ' days')
        ORDER BY l.created_at DESC;
    """
    rows = db.execute(query, (days,)).fetchall()
    return {"days_filter": days, "data": [dict(row) for row in rows]}


# ============================================================================
# จัดการความรับผิดชอบ + บันทึก Audit Log (POST / PATCH / DELETE)
# ============================================================================
# 5. มอบหมายงานใหม่ (POST)
@app.post(
    "/api/responsibilities",
    status_code=status.HTTP_201_CREATED,
    tags=["Responsibilities"]
)
def assign_responsibility(
    payload: ResponsibilityCreate,
    db: sqlite3.Connection = Depends(get_db)
):
    staff = db.execute(
        "SELECT full_name, is_active FROM staff WHERE staff_id = ?",
        (payload.staff_id,)
    ).fetchone()
    if not staff:
        raise HTTPException(status_code=404, detail="ไม่พบข้อมูลพนักงานที่ระบุ")
    if not staff["is_active"]:
        raise HTTPException(status_code=400, detail="ไม่สามารถมอบหมายงานให้พนักงานที่พ้นสภาพแล้วได้")

    app_info = db.execute(
        "SELECT app_code FROM apps_catalog WHERE app_id = ?",
        (payload.app_id,)
    ).fetchone()
    if not app_info:
        raise HTTPException(status_code=404, detail="ไม่พบข้อมูลระบบ (app_id) ที่ระบุ")

    actor = db.execute(
        "SELECT staff_id FROM staff WHERE staff_id = ?",
        (payload.changed_by,)
    ).fetchone()
    if not actor:
        raise HTTPException(status_code=404, detail="ไม่พบข้อมูลผู้ทำรายการ (changed_by)")

    try:
        with db:
            cursor = db.execute(
                """
                INSERT INTO responsibilities (app_id, staff_id, owner_level, workload_weight)
                VALUES (?, ?, ?, ?)
                """,
                (
                    payload.app_id,
                    payload.staff_id,
                    payload.owner_level,
                    payload.workload_weight,
                ),
            )
            new_resp_id = cursor.lastrowid

            log_detail = (
                f"มอบหมาย {staff['full_name']} เป็น {payload.owner_level} "
                f"ระบบ {app_info['app_code']} (น้ำหนักงาน {payload.workload_weight}/5)"
            )
            db.execute(
                """
                INSERT INTO audit_logs (target_table, action_type, detail, changed_by)
                VALUES (?, ?, ?, ?)
                """,
                ("responsibilities", "ASSIGN", log_detail, payload.changed_by),
            )

    except sqlite3.IntegrityError:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="พนักงานคนนี้ได้รับมอบหมายในระดับความรับผิดชอบนี้ของระบบดังกล่าวแล้ว"
        )

    return {
        "message": "มอบหมายงานและบันทึกประวัติเรียบร้อยแล้ว",
        "resp_id": new_resp_id,
        "audit_detail": log_detail
    }


# 6. อัปเดตระดับความรับผิดชอบ / คะแนนภาระงาน (PATCH)
@app.patch(
    "/api/responsibilities/{resp_id}",
    tags=["Responsibilities"]
)
def update_responsibility(
    resp_id: int,
    payload: ResponsibilityUpdate,
    db: sqlite3.Connection = Depends(get_db)
):
    if payload.owner_level is None and payload.workload_weight is None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="กรุณาระบุ owner_level หรือ workload_weight อย่างน้อย 1 ค่าเพื่อแก้ไข"
        )

    existing = db.execute(
        """
        SELECT r.resp_id, r.owner_level, r.workload_weight, s.full_name, a.app_code
        FROM responsibilities r
        INNER JOIN staff s ON r.staff_id = s.staff_id
        INNER JOIN apps_catalog a ON r.app_id = a.app_id
        WHERE r.resp_id = ?
        """,
        (resp_id,)
    ).fetchone()

    if not existing:
        raise HTTPException(status_code=404, detail="ไม่พบรายการมอบหมายงาน (resp_id) ที่ระบุ")

    actor = db.execute(
        "SELECT staff_id FROM staff WHERE staff_id = ?",
        (payload.changed_by,)
    ).fetchone()
    if not actor:
        raise HTTPException(status_code=404, detail="ไม่พบข้อมูลผู้ทำรายการ (changed_by)")

    new_level = payload.owner_level if payload.owner_level is not None else existing["owner_level"]
    new_weight = payload.workload_weight if payload.workload_weight is not None else existing["workload_weight"]

    changes = []
    if new_level != existing["owner_level"]:
        changes.append(f"ระดับ: {existing['owner_level']} -> {new_level}")
    if new_weight != existing["workload_weight"]:
        changes.append(f"น้ำหนักงาน: {existing['workload_weight']} -> {new_weight}")

    if not changes:
        return {"message": "ไม่มีการเปลี่ยนแปลงข้อมูลเนื่องจากค่าตรงกับข้อมูลเดิม", "resp_id": resp_id}

    log_detail = (
        f"แก้ไขงานของ {existing['full_name']} ในระบบ {existing['app_code']} "
        f"({', '.join(changes)})"
    )

    try:
        with db:
            db.execute(
                """
                UPDATE responsibilities
                SET owner_level = ?, workload_weight = ?
                WHERE resp_id = ?
                """,
                (new_level, new_weight, resp_id),
            )
            db.execute(
                """
                INSERT INTO audit_logs (target_table, action_type, detail, changed_by)
                VALUES (?, ?, ?, ?)
                """,
                ("responsibilities", "UPDATE", log_detail, payload.changed_by),
            )
    except sqlite3.IntegrityError:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="ไม่สามารถเปลี่ยนระดับได้ เนื่องจากพนักงานมีระดับความรับผิดชอบนี้ในระบบดังกล่าวอยู่แล้ว"
        )

    return {
        "message": "อัปเดตข้อมูลและบันทึกประวัติเรียบร้อยแล้ว",
        "resp_id": resp_id,
        "audit_detail": log_detail
    }


# 7. ถอนงานออกจากพนักงาน (DELETE)
@app.delete(
    "/api/responsibilities/{resp_id}",
    tags=["Responsibilities"]
)
def revoke_responsibility(
    resp_id: int,
    payload: ResponsibilityDelete,
    db: sqlite3.Connection = Depends(get_db)
):
    existing = db.execute(
        """
        SELECT r.resp_id, r.owner_level, r.workload_weight, s.full_name, a.app_code
        FROM responsibilities r
        INNER JOIN staff s ON r.staff_id = s.staff_id
        INNER JOIN apps_catalog a ON r.app_id = a.app_id
        WHERE r.resp_id = ?
        """,
        (resp_id,)
    ).fetchone()

    if not existing:
        raise HTTPException(status_code=404, detail="ไม่พบรายการมอบหมายงาน (resp_id) ที่ระบุ")

    actor = db.execute(
        "SELECT staff_id FROM staff WHERE staff_id = ?",
        (payload.changed_by,)
    ).fetchone()
    if not actor:
        raise HTTPException(status_code=404, detail="ไม่พบข้อมูลผู้ทำรายการ (changed_by)")

    log_detail = (
        f"ถอนสิทธิ์ {existing['full_name']} ออกจากตำแหน่ง {existing['owner_level']} "
        f"ของระบบ {existing['app_code']} (ลดภาระงาน {existing['workload_weight']} คะแนน)"
    )

    with db:
        db.execute("DELETE FROM responsibilities WHERE resp_id = ?", (resp_id,))
        db.execute(
            """
            INSERT INTO audit_logs (target_table, action_type, detail, changed_by)
            VALUES (?, ?, ?, ?)
            """,
            ("responsibilities", "REVOKE", log_detail, payload.changed_by),
        )

    return {
        "message": "ถอนงานและบันทึกประวัติเรียบร้อยแล้ว",
        "revoked_resp_id": resp_id,
        "audit_detail": log_detail
    }
@app.post("/api/staff/{staff_id}/handover", tags=["Staff"])
def handover_responsibilities(
    staff_id: int,
    payload: HandoverRequest,
    db: sqlite3.Connection = Depends(get_db)
):
    if staff_id == payload.to_staff_id:
        raise HTTPException(status_code=400, detail="ไม่สามารถโอนงานให้พนักงานคนเดียวกันได้")

    src = db.execute("SELECT full_name, is_active FROM staff WHERE staff_id = ?", (staff_id,)).fetchone()
    dst = db.execute("SELECT full_name, is_active FROM staff WHERE staff_id = ?", (payload.to_staff_id,)).fetchone()
    actor = db.execute("SELECT staff_id FROM staff WHERE staff_id = ?", (payload.changed_by,)).fetchone()

    if not src:
        raise HTTPException(status_code=404, detail="ไม่พบพนักงานผู้โอนงาน")
    if not dst or not dst["is_active"]:
        raise HTTPException(status_code=400, detail="ไม่พบพนักงานผู้รับงาน หรือพนักงานผู้รับพ้นสภาพแล้ว")
    if not actor:
        raise HTTPException(status_code=404, detail="ไม่พบข้อมูลผู้ทำรายการ (changed_by)")

    if payload.resp_ids:
        placeholders = ",".join("?" for _ in payload.resp_ids)
        src_tasks = db.execute(
            f"""
            SELECT resp_id, app_id, owner_level, workload_weight
            FROM responsibilities
            WHERE staff_id = ? AND resp_id IN ({placeholders})
            """,
            (staff_id, *payload.resp_ids)
        ).fetchall()
    else:
        src_tasks = db.execute(
            "SELECT resp_id, app_id, owner_level, workload_weight FROM responsibilities WHERE staff_id = ?",
            (staff_id,)
        ).fetchall()

    if not src_tasks:
        raise HTTPException(status_code=400, detail="พนักงานคนนี้ไม่มีงานที่ต้องโอน")

    moved_count = 0
    skipped_duplicates = 0

    with db:
        for task in src_tasks:
            dup = db.execute(
                """
                SELECT resp_id FROM responsibilities
                WHERE app_id = ? AND staff_id = ? AND owner_level = ?
                """,
                (task["app_id"], payload.to_staff_id, task["owner_level"])
            ).fetchone()

            if dup:
                # ถ้าคนรับมีตำแหน่งเดียวกันในระบบนั้นอยู่แล้ว ให้ลบรายการซ้ำของผู้โอนออก
                db.execute("DELETE FROM responsibilities WHERE resp_id = ?", (task["resp_id"],))
                skipped_duplicates += 1
            else:
                db.execute(
                    "UPDATE responsibilities SET staff_id = ? WHERE resp_id = ?",
                    (payload.to_staff_id, task["resp_id"])
                )
                moved_count += 1

        if payload.deactivate_source:
            db.execute("UPDATE staff SET is_active = 0 WHERE staff_id = ?", (staff_id,))

        status_note = " และปิดสถานะพนักงาน" if payload.deactivate_source else ""
        log_detail = (
            f"โอนงานจาก {src['full_name']} ให้ {dst['full_name']} "
            f"(ย้ายสำเร็จ {moved_count} งาน, ข้ามงานซ้ำ {skipped_duplicates} งาน{status_note})"
        )
        db.execute(
            """
            INSERT INTO audit_logs (target_table, action_type, detail, changed_by)
            VALUES (?, ?, ?, ?)
            """,
            ("responsibilities", "UPDATE", log_detail, payload.changed_by)
        )

    return {
        "message": "โอนงานและบันทึกประวัติเรียบร้อยแล้ว",
        "moved_count": moved_count,
        "skipped_duplicates": skipped_duplicates,
        "deactivated": payload.deactivate_source,
        "audit_detail": log_detail
    }


@app.patch("/api/apps/{app_id}/ma", tags=["Catalog"])
def update_app_ma(
    app_id: int,
    payload: AppMAUpdate,
    db: sqlite3.Connection = Depends(get_db)
):
    existing = db.execute(
        "SELECT app_id, app_code, ma_status, ma_expire_date FROM apps_catalog WHERE app_id = ?",
        (app_id,)
    ).fetchone()
    if not existing:
        raise HTTPException(status_code=404, detail="ไม่พบข้อมูลระบบ (app_id) ที่ระบุ")

    actor = db.execute(
        "SELECT staff_id FROM staff WHERE staff_id = ?",
        (payload.changed_by,)
    ).fetchone()
    if not actor:
        raise HTTPException(status_code=404, detail="ไม่พบข้อมูลผู้ทำรายการ (changed_by)")

    log_detail = (
        f"ต่ออายุ/อัปเดต MA ระบบ {existing['app_code']} "
        f"(สถานะ: {existing['ma_status']} -> {payload.ma_status}, "
        f"วันหมดอายุ: {existing['ma_expire_date'] or '-'} -> {payload.ma_expire_date or '-'})"
    )
    with db:
        db.execute(
            "UPDATE apps_catalog SET ma_status = ?, ma_expire_date = ? WHERE app_id = ?",
            (payload.ma_status, payload.ma_expire_date, app_id),
        )
        db.execute(
            """
            INSERT INTO audit_logs (target_table, action_type, detail, changed_by)
            VALUES (?, ?, ?, ?)
            """,
            ("apps_catalog", "UPDATE", log_detail, payload.changed_by),
        )

    return {
        "message": "อัปเดตข้อมูล MA เรียบร้อยแล้ว",
        "app_id": app_id,
        "audit_detail": log_detail
    }


@app.post("/api/staff", status_code=status.HTTP_201_CREATED, tags=["Catalog"])
def create_staff(
    payload: StaffCreate,
    db: sqlite3.Connection = Depends(get_db)
):
    actor = db.execute(
        "SELECT staff_id FROM staff WHERE staff_id = ?",
        (payload.changed_by,)
    ).fetchone()
    if not actor:
        raise HTTPException(status_code=404, detail="ไม่พบข้อมูลผู้ทำรายการ (changed_by)")

    full_name = payload.full_name.strip()
    role = payload.role.strip()
    department = payload.department.strip()
    if not full_name or not role or not department:
        raise HTTPException(status_code=400, detail="กรุณากรอกข้อมูลพนักงานให้ครบถ้วน")

    log_detail = f"เพิ่มพนักงานใหม่: {full_name} ({role}, แผนก {department})"
    with db:
        cursor = db.execute(
            "INSERT INTO staff (full_name, role, department) VALUES (?, ?, ?)",
            (full_name, role, department),
        )
        new_staff_id = cursor.lastrowid
        db.execute(
            """
            INSERT INTO audit_logs (target_table, action_type, detail, changed_by)
            VALUES (?, ?, ?, ?)
            """,
            ("staff", "ASSIGN", log_detail, payload.changed_by),
        )

    return {
        "message": "เพิ่มพนักงานใหม่เรียบร้อยแล้ว",
        "staff_id": new_staff_id,
        "audit_detail": log_detail
    }


@app.post("/api/apps", status_code=status.HTTP_201_CREATED, tags=["Catalog"])
def create_app(
    payload: AppCreate,
    db: sqlite3.Connection = Depends(get_db)
):
    actor = db.execute(
        "SELECT staff_id FROM staff WHERE staff_id = ?",
        (payload.changed_by,)
    ).fetchone()
    if not actor:
        raise HTTPException(status_code=404, detail="ไม่พบข้อมูลผู้ทำรายการ (changed_by)")

    app_code = payload.app_code.strip().upper()
    app_name = payload.app_name.strip()
    if not app_code or not app_name:
        raise HTTPException(status_code=400, detail="กรุณากรอกรหัสและชื่อระบบให้ครบถ้วน")

    log_detail = (
        f"เพิ่มระบบใหม่: {app_code} — {app_name} "
        f"({payload.env}, MA: {payload.ma_status}, หมดอายุ: {payload.ma_expire_date or '-'})"
    )
    try:
        with db:
            cursor = db.execute(
                """
                INSERT INTO apps_catalog (app_code, app_name, env, ma_status, ma_expire_date)
                VALUES (?, ?, ?, ?, ?)
                """,
                (app_code, app_name, payload.env, payload.ma_status, payload.ma_expire_date),
            )
            new_app_id = cursor.lastrowid
            db.execute(
                """
                INSERT INTO audit_logs (target_table, action_type, detail, changed_by)
                VALUES (?, ?, ?, ?)
                """,
                ("apps_catalog", "ASSIGN", log_detail, payload.changed_by),
            )
    except sqlite3.IntegrityError:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"รหัสระบบ {app_code} มีอยู่ในระบบแล้ว"
        )

    return {
        "message": "เพิ่มระบบใหม่เรียบร้อยแล้ว",
        "app_id": new_app_id,
        "audit_detail": log_detail
    }


app.mount("/ui", StaticFiles(directory="static", html=True), name="ui")