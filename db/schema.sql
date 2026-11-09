DROP TABLE IF EXISTS employee_room CASCADE;
DROP TABLE IF EXISTS employee CASCADE;
DROP TABLE IF EXISTS department CASCADE;
DROP TABLE IF EXISTS room CASCADE;
DROP TABLE IF EXISTS employee_type CASCADE;
DROP TABLE IF EXISTS department_type CASCADE;

CREATE TABLE department_type (
    id SERIAL PRIMARY KEY,
    name VARCHAR(100) NOT NULL UNIQUE
);

CREATE TABLE employee_type (
    id SERIAL PRIMARY KEY,
    name VARCHAR(100) NOT NULL UNIQUE
);

CREATE TABLE room (
    id SERIAL PRIMARY KEY,
    number VARCHAR(50) NOT NULL UNIQUE,
    name VARCHAR(200) NOT NULL,
    floor INTEGER,
    description TEXT
);

CREATE TABLE department (
    id SERIAL PRIMARY KEY,
    department_type_id INTEGER REFERENCES department_type(id) ON DELETE SET NULL,
    head_id INTEGER,
    parent_id INTEGER REFERENCES department(id) ON DELETE SET NULL,
    name VARCHAR(200) NOT NULL,
    description TEXT
);

CREATE TABLE employee (
    id SERIAL PRIMARY KEY,
    employee_type_id INTEGER REFERENCES employee_type(id) ON DELETE SET NULL,
    department_id INTEGER REFERENCES department(id) ON DELETE SET NULL,
    work_room_id INTEGER REFERENCES room(id) ON DELETE SET NULL,
    manager_id INTEGER REFERENCES employee(id) ON DELETE SET NULL,
    last_name VARCHAR(100) NOT NULL,
    first_name VARCHAR(100) NOT NULL,
    middle_name VARCHAR(100),
    position VARCHAR(200),
    email VARCHAR(200),
    phone VARCHAR(50)
);

ALTER TABLE department
    ADD CONSTRAINT fk_department_head
    FOREIGN KEY (head_id) REFERENCES employee(id) ON DELETE SET NULL;

CREATE TABLE employee_room (
    employee_id INTEGER NOT NULL REFERENCES employee(id) ON DELETE CASCADE,
    room_id INTEGER NOT NULL REFERENCES room(id) ON DELETE CASCADE,
    PRIMARY KEY (employee_id, room_id)
);

CREATE INDEX idx_employee_department ON employee(department_id);
CREATE INDEX idx_employee_manager ON employee(manager_id);
CREATE INDEX idx_employee_room ON employee(work_room_id);
CREATE INDEX idx_department_parent ON department(parent_id);
CREATE INDEX idx_department_head ON department(head_id);

CREATE TABLE IF NOT EXISTS work_time (
    id SERIAL PRIMARY KEY,
    employee_id INTEGER NOT NULL
        REFERENCES employee(id) ON DELETE CASCADE,
    work_date DATE NOT NULL,
    started_at TIME NOT NULL,
    ended_at TIME NOT NULL,
    break_minutes INTEGER NOT NULL DEFAULT 0
        CHECK (break_minutes >= 0),
    CHECK (ended_at > started_at),
    UNIQUE (employee_id, work_date)
);