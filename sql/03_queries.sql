-- ============================================================================
-- 1. เช็กภาระงานรายบุคคล (Workload Summary)
-- แนวคิด: ใช้ LEFT JOIN จากตาราง staff เป็นตัวตั้ง เพื่อไม่ให้รายชื่อคนที่ยังไม่มีงานตกหล่น
-- และใช้ COALESCE แปลงค่า NULL ให้เป็น 0
-- ============================================================================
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


-- ============================================================================
-- 2. หาจุดเสี่ยงของระบบ (Single Point of Failure - SPOF)
-- แนวคิด: ใช้ CASE WHEN นับแยกจำนวนคนที่เป็น Primary และ Backup ของแต่ละระบบ
-- แล้วใช้ HAVING กรองเฉพาะระบบที่มี Primary <= 1 และยังไม่มี Backup (= 0)
-- ============================================================================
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


-- ============================================================================
-- 3. จัดอันดับคนแบกงานหนักสุดในแต่ละแผนก (Department Workload Ranking)
-- แนวคิด: ใช้ CTE (WITH) รวมคะแนนภาระงานของแต่ละคนก่อน แล้วค่อยใช้ Window Function
-- RANK() OVER (PARTITION BY department...) เพื่อจัดอันดับแยกตามแผนก
-- ============================================================================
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


-- ============================================================================
-- 4. ติดตามประวัติการสลับคนดูแลงานย้อนหลัง 7 วัน (Recent Audit Logs)
-- แนวคิด: JOIN ตาราง audit_logs เข้ากับ staff เพื่อแปลงรหัส changed_by เป็นชื่อคนทำรายการ
-- หมายเหตุ: ฟังก์ชัน datetime('now', '-7 days') เป็น Syntax ของ SQLite
-- (หากย้ายไปใช้ PostgreSQL ให้เปลี่ยนเป็น NOW() - INTERVAL '7 days')
-- ============================================================================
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
WHERE l.created_at >= datetime('now', '-7 days')
ORDER BY l.created_at DESC;