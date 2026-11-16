-- QUERY 1
-- Appointments for a selected specialty.
-- Includes patient, doctor, specialty,
-- appointment date and status.
-- Uses 4 tables and a date range.


SELECT
    p.name AS patient_name,
    d.name AS doctor_name,
    s.name AS specialty,
    a.appointment_date,
    a.status AS appointment_status
FROM appointments a
JOIN patients p
    ON a.patient_id = p.patient_id
JOIN doctors d
    ON a.doctor_id = d.doctor_id
JOIN specialties s
    ON d.specialty_id = s.specialty_id
WHERE s.specialty_id = 1
  AND a.appointment_date >= DATE '2026-01-01'
  AND a.appointment_date < DATE '2027-01-01'
ORDER BY
    a.appointment_date DESC,
    a.appointment_id DESC
LIMIT 100;


-- QUERY 2
-- All appointments for a selected patient.
-- Includes doctor, specialty, date,
-- reason for visit and status.
-- Uses 4 tables.


SELECT
    p.patient_id,
    p.name AS patient_name,
    d.name AS doctor_name,
    s.name AS specialty,
    a.appointment_date,
    a.reason_for_visit,
    a.status AS appointment_status
FROM appointments a
JOIN patients p
    ON a.patient_id = p.patient_id
JOIN doctors d
    ON a.doctor_id = d.doctor_id
JOIN specialties s
    ON d.specialty_id = s.specialty_id
WHERE p.patient_id = 100
ORDER BY
    a.appointment_date DESC,
    a.appointment_id DESC;



-- QUERY 3
-- Number of appointments per specialty
-- during the selected date range.

SELECT
    s.name AS specialty,
    COUNT(*) AS appointment_count
FROM appointments a
JOIN doctors d
    ON a.doctor_id = d.doctor_id
JOIN specialties s
    ON d.specialty_id = s.specialty_id
WHERE a.appointment_date >= DATE '2026-01-01'
  AND a.appointment_date < DATE '2027-01-01'
GROUP BY
    s.specialty_id,
    s.name
ORDER BY
    appointment_count DESC,
    s.name ASC;



-- QUERY 4
-- Top 10 doctors by completed appointments.


SELECT
    d.doctor_id,
    d.name AS doctor_name,
    s.name AS specialty,
    COUNT(*) AS completed_appointments
FROM appointments a
JOIN doctors d
    ON a.doctor_id = d.doctor_id
JOIN specialties s
    ON d.specialty_id = s.specialty_id
WHERE a.status = 'Completed'
GROUP BY
    d.doctor_id,
    d.name,
    s.name
ORDER BY
    completed_appointments DESC,
    d.doctor_id ASC
LIMIT 10;


-- DATA VOLUME VALIDATION


SELECT 'patients' AS table_name, COUNT(*) AS rows
FROM patients
UNION ALL
SELECT 'appointments', COUNT(*)
FROM appointments;


-- REFERENTIAL INTEGRITY VALIDATION


SELECT
    conname AS constraint_name,
    conrelid::regclass AS table_name,
    convalidated AS is_validated
FROM pg_constraint
WHERE contype = 'f'
  AND connamespace = 'public'::regnamespace
ORDER BY conname;
