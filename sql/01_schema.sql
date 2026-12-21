-- เปิดใช้งาน Foreign Key Constraints (จำเป็นสำหรับ SQLite)
PRAGMA foreign_keys = ON;

-- ลบตารางเดิมหากมีอยู่ (เรียงจากตารางลูกไปตารางแม่เพื่อไม่ให้ติด FK)
DROP TABLE IF EXISTS audit_logs;
DROP TABLE IF EXISTS responsibilities;
DROP TABLE IF EXISTS apps_catalog;
DROP TABLE IF EXISTS staff;

-- 1. ตารางข้อมูลทีมงาน (Staff)
CREATE TABLE staff (
    staff_id INTEGER PRIMARY KEY AUTOINCREMENT,
    full_name VARCHAR(100) NOT NULL,
    role VARCHAR(50) NOT NULL,          -- เช่น Backend Dev, Frontend Dev, DevOps, System Analyst
    department VARCHAR(50) NOT NULL,    -- เช่น Engineering, Infrastructure, Product
    is_active BOOLEAN DEFAULT 1,        -- 1 = ทำงานอยู่, 0 = ลาออก/พักงาน
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- 2. ตารางรายการระบบ/โปรเจกต์ที่ดูแล (Apps Catalog)
CREATE TABLE apps_catalog (
    app_id INTEGER PRIMARY KEY AUTOINCREMENT,
    app_code VARCHAR(20) UNIQUE NOT NULL, -- รหัสย่อระบบ เช่น MYHR, OPS-CORE
    app_name VARCHAR(100) NOT NULL,
    env VARCHAR(10) NOT NULL CHECK (env IN ('PROD', 'UAT', 'DEV')),
    ma_status VARCHAR(20) NOT NULL CHECK (ma_status IN ('ACTIVE', 'EXPIRED', 'PENDING')),
    ma_expire_date DATE,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- 3. ตารางเชื่อมคนกับงาน (Responsibilities - Many-to-Many)
CREATE TABLE responsibilities (
    resp_id INTEGER PRIMARY KEY AUTOINCREMENT,
    app_id INTEGER NOT NULL,
    staff_id INTEGER NOT NULL,
    owner_level VARCHAR(20) NOT NULL CHECK (owner_level IN ('Primary', 'Backup', 'Reviewer')),
    workload_weight INTEGER NOT NULL CHECK (workload_weight BETWEEN 1 AND 5),
    assigned_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (app_id) REFERENCES apps_catalog(app_id) ON DELETE CASCADE,
    FOREIGN KEY (staff_id) REFERENCES staff(staff_id) ON DELETE CASCADE,
    UNIQUE (app_id, staff_id, owner_level) -- ป้องกันการมอบหมายระดับเดิมซ้ำในระบบเดียวกัน
);

-- 4. ตารางประวัติการเปลี่ยนแปลง (Audit Logs)
CREATE TABLE audit_logs (
    log_id INTEGER PRIMARY KEY AUTOINCREMENT,
    target_table VARCHAR(50) NOT NULL,
    action_type VARCHAR(20) NOT NULL CHECK (action_type IN ('ASSIGN', 'REVOKE', 'UPDATE')),
    detail TEXT,
    changed_by INTEGER NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (changed_by) REFERENCES staff(staff_id)
);

-- สร้าง Index เพื่อเพิ่มความเร็วในการค้นหาและ Join ตาราง
CREATE INDEX idx_resp_staff ON responsibilities(staff_id);
CREATE INDEX idx_resp_app ON responsibilities(app_id);
CREATE INDEX idx_audit_created ON audit_logs(created_at);