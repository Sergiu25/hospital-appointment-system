
import random
from datetime import date, timedelta

SPECIALTY_NAMES = [
    "Cardiology",
    "Dermatology",
    "Neurology",
    "Orthopedics",
    "Pediatrics",
    "Ophthalmology",
    "Psychiatry",
    "Endocrinology",
    "Gastroenterology",
    "Pulmonology",
    "Urology",
    "Gynecology",
    "Oncology",
    "Rheumatology",
    "Nephrology",
    "Hematology",
    "Allergology",
    "Immunology",
    "Radiology",
    "General Surgery",
    "Internal Medicine",
    "Family Medicine",
    "ENT",
    "Infectious Diseases",
    "Diabetology",
    "Geriatrics",
    "Anesthesiology",
    "Neurosurgery",
    "Cardiac Surgery",
    "Plastic Surgery"
]

FIRST_NAMES = [
    "Andrei", "Maria", "Alexandru", "Elena",
    "Mihai", "Ioana", "David", "Ana",
    "Vlad", "Cristina"
]

LAST_NAMES = [
    "Popescu", "Ionescu", "Popa", "Dumitrescu",
    "Stan", "Stoica", "Marin", "Radu",
    "Dobre", "Munteanu"
]

CITIES = [
    "Cluj-Napoca", "Bucuresti", "Timisoara",
    "Iasi", "Brasov", "Oradea",
    "Sibiu", "Constanta", "Craiova", "Arad"
]

REASONS = [
    "Routine checkup",
    "Headache",
    "Back pain",
    "Annual examination",
    "Follow-up consultation",
    "Skin irritation",
    "Blood pressure check",
    "Medical evaluation"
]

STATUSES = [
    "Scheduled",
    "Completed",
    "Cancelled",
    "No-show"
]


def generate_specialties():
    for specialty_id, name in enumerate(
        SPECIALTY_NAMES, start=1
    ):
        yield (
            specialty_id,
            name,
            f"Medical specialty: {name}"
        )


def generate_doctors(count=1000):
    rng = random.Random(42)

    for doctor_id in range(1, count + 1):
        name = (
            f"{rng.choice(FIRST_NAMES)} "
            f"{rng.choice(LAST_NAMES)}"
        )

        specialty_id = rng.randint(
            1, len(SPECIALTY_NAMES)
        )

        experience = rng.randint(1, 40)

        yield (
            doctor_id,
            name,
            specialty_id,
            experience
        )


def generate_patients(count=5_000_000):
    rng = random.Random(43)
    base_date = date(1940, 1, 1)

    for patient_id in range(1, count + 1):
        name = (
            f"{rng.choice(FIRST_NAMES)} "
            f"{rng.choice(LAST_NAMES)}"
        )

        birth_date = base_date + timedelta(
            days=rng.randint(0, 30000)
        )

        phone = f"07{patient_id % 100_000_000:08d}"
        city = rng.choice(CITIES)

        yield (
            patient_id,
            name,
            birth_date,
            phone,
            city
        )


def generate_appointments(
    count=5_000_000,
    patient_count=5_000_000,
    doctor_count=1000
):
    if patient_count < 1 or doctor_count < 1:
        raise ValueError("Counts must be positive")

    rng = random.Random(44)
    base_date = date(2024, 1, 1)

    for appointment_id in range(1, count + 1):
        patient_id = (
            (appointment_id - 1) % patient_count
        ) + 1

        doctor_id = rng.randint(1, doctor_count)

        appointment_date = base_date + timedelta(
            days=rng.randint(0, 1095)
        )

        hour = rng.randint(8, 17)
        minute = rng.choice([0, 15, 30, 45])

        appointment_time = (
            f"{hour:02d}:{minute:02d}:00"
        )

        reason = rng.choice(REASONS)
        status = rng.choice(STATUSES)

        yield (
            appointment_id,
            patient_id,
            doctor_id,
            appointment_date,
            appointment_time,
            reason,
            status
        )


if __name__ == "__main__":
    from itertools import islice

    print("SPECIALTIES:")
    print(list(islice(generate_specialties(), 3)))

    print("\nDOCTORS:")
    print(list(islice(generate_doctors(), 3)))

    print("\nPATIENTS:")
    print(list(islice(generate_patients(), 3)))

    print("\nAPPOINTMENTS:")
    print(list(islice(
        generate_appointments(
            count=3,
            patient_count=3
        ), 3
    )))
