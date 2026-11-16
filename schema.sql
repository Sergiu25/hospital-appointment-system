CREATE TABLE specialties (
    specialty_id BIGINT PRIMARY KEY,
    name VARCHAR(100) NOT NULL UNIQUE,
    description TEXT
);

CREATE TABLE doctors (
    doctor_id BIGINT PRIMARY KEY,
    name VARCHAR(150) NOT NULL,
    specialty_id BIGINT NOT NULL,
    years_of_experience INTEGER NOT NULL
        CHECK (years_of_experience >= 0),

    CONSTRAINT fk_doctor_specialty
        FOREIGN KEY (specialty_id)
        REFERENCES specialties(specialty_id)
);

CREATE TABLE patients (
    patient_id BIGINT PRIMARY KEY,
    name VARCHAR(150) NOT NULL,
    date_of_birth DATE NOT NULL,
    phone VARCHAR(20),
    city VARCHAR(100)
);

CREATE TABLE appointments (
    appointment_id BIGINT PRIMARY KEY,
    patient_id BIGINT NOT NULL,
    doctor_id BIGINT NOT NULL,
    appointment_date DATE NOT NULL,
    appointment_time TIME NOT NULL,
    reason_for_visit TEXT,
    status VARCHAR(20) NOT NULL
        CHECK (
            status IN (
                'Scheduled',
                'Completed',
                'Cancelled',
                'No-show'
            )
        ),

    CONSTRAINT fk_appointment_patient
        FOREIGN KEY (patient_id)
        REFERENCES patients(patient_id),

    CONSTRAINT fk_appointment_doctor
        FOREIGN KEY (doctor_id)
        REFERENCES doctors(doctor_id)
);
