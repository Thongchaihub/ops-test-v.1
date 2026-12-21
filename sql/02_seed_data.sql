-- 1. เพิ่มข้อมูลทีมงาน 10 คน (สุ่ม Role อยู่ในขอบเขตที่มีอยู่)
INSERT INTO staff (full_name, role, department, is_active) VALUES
('กิตติภพ ใจดี', 'Senior Backend Dev', 'Engineering', 1),
('ณัฐธิดา รักเรียน', 'Frontend Dev', 'Engineering', 1),
('ธนากร มั่นคง', 'DevOps Engineer', 'Infrastructure', 1),
('ปิยะพงษ์ เก่งกล้า', 'Fullstack Dev', 'Engineering', 1),
('ศิริพร มาใหม่', 'Junior Developer', 'Engineering', 1),
('วรพล ศรีสุข', 'Senior Backend Dev', 'Engineering', 1),
('พิมพ์ชนก วัฒนา', 'Senior Backend Dev', 'Engineering', 1),
('อนุชา พงษ์ไพศาล', 'DevOps Engineer', 'Infrastructure', 1),
('ชญานิศ บุญเรือง', 'Frontend Dev', 'Engineering', 1),
('ณัฐพล เตชะไพบูลย์', 'Frontend Dev', 'Engineering', 1),
('สมชาย นำทีม', 'Team Lead', 'Engineering', 1);

-- 2. เพิ่มข้อมูลระบบ 6 ระบบ
INSERT INTO apps_catalog (app_code, app_name, env, ma_status, ma_expire_date) VALUES
('MYHR-CORE', 'ระบบบริหารทรัพยากรบุคคลกลาง', 'PROD', 'ACTIVE', date('now', '+18 days')),
('OPS-REG', 'ระบบทะเบียนปฏิบัติการ (Ops Registry)', 'PROD', 'ACTIVE', date('now', '+120 days')),
('PAY-GATE', 'ระบบเชื่อมต่อการชำระเงิน', 'PROD', 'EXPIRED', date('now', '-10 days')),
('PORTAL-V2', 'ระบบพอร์ทัลพนักงานเวอร์ชัน 2', 'UAT', 'PENDING', date('now', '+25 days')),
('AUTH-SSO', 'ระบบยืนยันตัวตนกลาง (Single Sign-On)', 'PROD', 'ACTIVE', date('now', '+7 days')),
('RPT-BI', 'ระบบออกรายงานวิเคราะห์ผู้บริหาร', 'DEV', 'ACTIVE', date('now', '+90 days'));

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
(6, 4, 'Backup', 2),
-- การมอบหมายงานเพิ่มเติม (สุ่มครอบคลุมครบทั้ง 10 คน)
(3, 5, 'Backup', 3),
(1, 2, 'Reviewer', 5),
(1, 2, 'Primary', 2),
(1, 3, 'Reviewer', 2),
(4, 3, 'Reviewer', 3),
(4, 4, 'Backup', 3),
(1, 5, 'Primary', 4),
(3, 5, 'Reviewer', 3),
(5, 6, 'Primary', 4),
(3, 6, 'Reviewer', 5),
(2, 6, 'Reviewer', 1),
(3, 7, 'Primary', 2),
(3, 7, 'Backup', 3),
(2, 8, 'Reviewer', 3),
(6, 8, 'Primary', 5),
(4, 8, 'Backup', 3),
(1, 9, 'Primary', 1),
(3, 9, 'Primary', 2),
(6, 9, 'Backup', 4),
(2, 10, 'Primary', 5),
(5, 10, 'Backup', 5),
(1, 10, 'Primary', 1);

-- 4. เพิ่มประวัติการเปลี่ยนแปลง (Audit Logs)
INSERT INTO audit_logs (target_table, action_type, detail, changed_by, created_at) VALUES
('responsibilities', 'ASSIGN', 'มอบหมาย กิตติภพ เป็น Primary ระบบ MYHR-CORE', 3, datetime('now', '-6 days')),
('responsibilities', 'ASSIGN', 'มอบหมาย ปิยะพงษ์ เป็น Primary ระบบ OPS-REG', 1, datetime('now', '-4 days')),
('apps_catalog', 'UPDATE', 'อัปเดตสถานะ MA ของ PAY-GATE เป็น EXPIRED', 3, datetime('now', '-2 days')),
('responsibilities', 'ASSIGN', 'เพิ่ม ณัฐธิดา เข้าดูแล PORTAL-V2 (UAT)', 1, datetime('now', '-1 days'));