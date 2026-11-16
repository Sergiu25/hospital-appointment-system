CREATE INDEX IF NOT EXISTS idx_appointments_patient
ON appointments(patient_id);


CREATE INDEX IF NOT EXISTS idx_appointments_doctor_date
ON appointments(doctor_id, appointment_date);


CREATE INDEX IF NOT EXISTS idx_doctors_specialty
ON doctors(specialty_id);

CREATE INDEX IF NOT EXISTS idx_appointments_date_doctor
ON appointments(appointment_date, doctor_id);


ANALYZE specialties;
ANALYZE doctors;
ANALYZE patients;
ANALYZE appointments;
