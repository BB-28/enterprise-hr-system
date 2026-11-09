INSERT INTO department_type (name) VALUES
('Административное'), ('Производственное'), ('Техническое'), ('Финансовое')
ON CONFLICT (name) DO NOTHING;

INSERT INTO employee_type (name) VALUES
('Руководитель'), ('Специалист'), ('Рабочий'), ('Административный сотрудник')
ON CONFLICT (name) DO NOTHING;

INSERT INTO room (number, name, floor, description) VALUES
('101','Кабинет директора',1,'Рабочий кабинет руководителя'),
('102','Отдел кадров',1,'Кабинет отдела кадров'),
('201','Бухгалтерия',2,'Кабинет бухгалтерии'),
('301','Технический отдел',3,'Кабинет технических специалистов')
ON CONFLICT (number) DO NOTHING;

INSERT INTO department (department_type_id,name,description)
SELECT id,'Дирекция','Руководство предприятия' FROM department_type WHERE name='Административное'
AND NOT EXISTS (SELECT 1 FROM department WHERE name='Дирекция');

INSERT INTO department (department_type_id,name,description)
SELECT id,'Отдел кадров','Кадровое обеспечение предприятия' FROM department_type WHERE name='Административное'
AND NOT EXISTS (SELECT 1 FROM department WHERE name='Отдел кадров');

INSERT INTO department (department_type_id,name,description)
SELECT id,'Бухгалтерия','Финансовый учет' FROM department_type WHERE name='Финансовое'
AND NOT EXISTS (SELECT 1 FROM department WHERE name='Бухгалтерия');

INSERT INTO department (department_type_id,name,description)
SELECT id,'Технический отдел','Техническое сопровождение' FROM department_type WHERE name='Техническое'
AND NOT EXISTS (SELECT 1 FROM department WHERE name='Технический отдел');

INSERT INTO employee (employee_type_id,department_id,work_room_id,last_name,first_name,middle_name,position,email,phone)
SELECT et.id,d.id,r.id,'Иванов','Иван','Иванович','Генеральный директор','ivanov@example.local','+7 900 000-00-01'
FROM employee_type et,department d,room r
WHERE et.name='Руководитель' AND d.name='Дирекция' AND r.number='101'
AND NOT EXISTS (SELECT 1 FROM employee WHERE email='ivanov@example.local');

INSERT INTO employee (employee_type_id,department_id,work_room_id,last_name,first_name,middle_name,position,email,phone)
SELECT et.id,d.id,r.id,'Петрова','Анна','Сергеевна','Начальник отдела кадров','petrova@example.local','+7 900 000-00-02'
FROM employee_type et,department d,room r
WHERE et.name='Руководитель' AND d.name='Отдел кадров' AND r.number='102'
AND NOT EXISTS (SELECT 1 FROM employee WHERE email='petrova@example.local');

INSERT INTO employee (employee_type_id,department_id,work_room_id,last_name,first_name,middle_name,position,email,phone)
SELECT et.id,d.id,r.id,'Сидоров','Павел','Алексеевич','Бухгалтер','sidorov@example.local','+7 900 000-00-03'
FROM employee_type et,department d,room r
WHERE et.name='Специалист' AND d.name='Бухгалтерия' AND r.number='201'
AND NOT EXISTS (SELECT 1 FROM employee WHERE email='sidorov@example.local');

INSERT INTO employee (employee_type_id,department_id,work_room_id,last_name,first_name,middle_name,position,email,phone)
SELECT et.id,d.id,r.id,'Кузнецов','Олег','Викторович','Инженер','kuznetsov@example.local','+7 900 000-00-04'
FROM employee_type et,department d,room r
WHERE et.name='Специалист' AND d.name='Технический отдел' AND r.number='301'
AND NOT EXISTS (SELECT 1 FROM employee WHERE email='kuznetsov@example.local');

UPDATE department SET head_id=(SELECT id FROM employee WHERE email='ivanov@example.local') WHERE name='Дирекция';
UPDATE department SET head_id=(SELECT id FROM employee WHERE email='petrova@example.local') WHERE name='Отдел кадров';
UPDATE department SET parent_id=(SELECT id FROM department WHERE name='Дирекция')
WHERE name IN ('Отдел кадров','Бухгалтерия','Технический отдел');

INSERT INTO employee_room(employee_id,room_id)
SELECT e.id,r.id FROM employee e,room r WHERE e.email='ivanov@example.local' AND r.number='101' ON CONFLICT DO NOTHING;
INSERT INTO employee_room(employee_id,room_id)
SELECT e.id,r.id FROM employee e,room r WHERE e.email='petrova@example.local' AND r.number='102' ON CONFLICT DO NOTHING;
INSERT INTO employee_room(employee_id,room_id)
SELECT e.id,r.id FROM employee e,room r WHERE e.email='sidorov@example.local' AND r.number='201' ON CONFLICT DO NOTHING;
INSERT INTO employee_room(employee_id,room_id)
SELECT e.id,r.id FROM employee e,room r WHERE e.email='kuznetsov@example.local' AND r.number='301' ON CONFLICT DO NOTHING;
INSERT INTO work_time
    (employee_id, work_date, started_at, ended_at, break_minutes)
VALUES
    (1, '2026-11-09', '09:00', '18:00', 60);
