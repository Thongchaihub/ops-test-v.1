-- 1. เพิ่มข้อมูลทีมงาน 5 คน
INSERT INTO staff (full_name, role, department, is_active) VALUES
('กิตติภพ ใจดี', 'Senior Backend Dev', 'Engineering', 1),
('ณัฐธิดา รักเรียน', 'Frontend Dev', 'Engineering', 1),
('ธนากร มั่นคง', 'DevOps Engineer', 'Infrastructure', 1),
('ปิยะพงษ์ เก่งกล้า', 'Fullstack Dev', 'Engineering', 1),
('ศิริพร มาใหม่', 'Junior Developer', 'Engineering', 1); -- คนนี้ยังไม่มีงาน (เอาไว้เทสต์ LEFT JOIN)

-- 2. เพิ่มข้อมูลระบบ 6 ระบบ
INSERT INTO apps_catalog (app_code, app_name, env, ma_status) VALUES
('MYHR-CORE', 'ระบบบริหารทรัพยากรบุคคลกลาง', 'PROD', 'ACTIVE'),
('OPS-REG', 'ระบบทะเบียนปฏิบัติการ (Ops Registry)', 'PROD', 'ACTIVE'),
('PAY-GATE', 'ระบบเชื่อมต่อการชำระเงิน', 'PROD', 'EXPIRED'),
('PORTAL-V2', 'ระบบพอร์ทัลพนักงานเวอร์ชัน 2', 'UAT', 'PENDING'),
('AUTH-SSO', 'ระบบยืนยันตัวตนกลาง (Single Sign-On)', 'PROD', 'ACTIVE'),
('RPT-BI', 'ระบบออกรายงานวิเคราะห์ผู้บริหาร', 'DEV', 'ACTIVE');

-- 3. เพิ่มการมอบหมายงาน (Responsibilities)
INSERT INTO responsibilities (app_id, staff_id, owner_level, workload_weight) VALUES
-- MYHR-CORE (มีครบทั้ง Primary และ Backup)
(1, 1, 'Primary', 5),
(1, 4, 'Backup', 3),
-- OPS-REG (มีครบทั้ง Primary, Backup, Reviewer)
(2, 4, 'Primary', 4),
(2, 2, 'Primary', 4),
(2, 1, 'Reviewer', 2),
-- PAY-GATE (จุดเสี่ยง: มี Primary แค่คนเดียว ไม่มี Backup)
(3, 1, 'Primary', 5),
-- PORTAL-V2 (จุดเสี่ยง: มี Primary แค่คนเดียว ไม่มี Backup)
(4, 2, 'Primary', 3),
-- AUTH-SSO (ดูแลโดยทีม Infra)
(5, 3, 'Primary', 5),
(5, 1, 'Backup', 2),
-- RPT-BI
(6, 3, 'Primary', 3),
(6, 4, 'Backup', 2);

-- 4. เพิ่มประวัติการเปลี่ยนแปลง (Audit Logs)
INSERT INTO audit_logs (target_table, action_type, detail, changed_by, created_at) VALUES
('responsibilities', 'ASSIGN', 'มอบหมาย กิตติภพ เป็น Primary ระบบ MYHR-CORE', 3, datetime('now', '-6 days')),
('responsibilities', 'ASSIGN', 'มอบหมาย ปิยะพงษ์ เป็น Primary ระบบ OPS-REG', 1, datetime('now', '-4 days')),
('apps_catalog', 'UPDATE', 'อัปเดตสถานะ MA ของ PAY-GATE เป็น EXPIRED', 3, datetime('now', '-2 days')),
('responsibilities', 'ASSIGN', 'เพิ่ม ณัฐธิดา เข้าดูแล PORTAL-V2 (UAT)', 1, datetime('now', '-1 days'));