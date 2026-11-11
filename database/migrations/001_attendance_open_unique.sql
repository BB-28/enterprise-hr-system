-- Add database-level protection against concurrent duplicate open shifts.
-- Inspect existing duplicates first; this migration intentionally refuses to
-- delete or merge attendance data automatically.
DO $$
BEGIN
    IF EXISTS (
        SELECT employee_id
        FROM attendance_record
        WHERE ended_at IS NULL
        GROUP BY employee_id
        HAVING count(*) > 1
    ) THEN
        RAISE EXCEPTION 'Multiple open attendance records exist for an employee; resolve them before migration.';
    END IF;
END $$;

CREATE UNIQUE INDEX IF NOT EXISTS uq_attendance_one_open_per_employee
    ON attendance_record(employee_id)
    WHERE ended_at IS NULL;
