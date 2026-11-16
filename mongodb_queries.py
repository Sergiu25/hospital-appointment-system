
from datetime import datetime
from pprint import pprint
from time import perf_counter

from pymongo import ASCENDING, DESCENDING, MongoClient

# ==================================================
# CONFIGURATION
# ==================================================

MONGO_URI = "mongodb://localhost:27017/"
DATABASE_NAME = "hospital_appointments_nosql"

SPECIALTY_ID = 1
PATIENT_ID = 100

START_DATE = datetime(2026, 1, 1)
END_DATE = datetime(2027, 1, 1)

RESULT_LIMIT = 100


# ==================================================
# DATABASE CONNECTION
# ==================================================

client = MongoClient(
    MONGO_URI,
    serverSelectionTimeoutMS=5000
)

db = client[DATABASE_NAME]

client.admin.command("ping")

print("Connected to MongoDB successfully!")


# ==================================================
# INDEX CREATION
# ==================================================

def create_indexes():
    print("\nCreating indexes...")

    # Appointments
    db.appointments.create_index(
        [("patient_id", ASCENDING)],
        name="idx_appointments_patient"
    )

    db.appointments.create_index(
        [
            ("doctor_id", ASCENDING),
            ("appointment_date", DESCENDING)
        ],
        name="idx_appointments_doctor_date"
    )

    db.appointments.create_index(
        [
            ("appointment_date", DESCENDING),
            ("doctor_id", ASCENDING)
        ],
        name="idx_appointments_date_doctor"
    )

    # Doctors
    db.doctors.create_index(
        [("doctor_id", ASCENDING)],
        name="idx_doctors_id"
    )

    db.doctors.create_index(
        [("specialty_id", ASCENDING)],
        name="idx_doctors_specialty"
    )

    # Patients
    db.patients.create_index(
        [("patient_id", ASCENDING)],
        name="idx_patients_id"
    )

    # Specialties
    db.specialties.create_index(
        [("specialty_id", ASCENDING)],
        name="idx_specialties_id"
    )

    print("Indexes created successfully!")


# ==================================================
# QUERY 1
# Appointments for a selected specialty,
# filtered by appointment date range.
#
# Collections:
# appointments, doctors, patients, specialties
# ==================================================

def query_1():
    print("\n" + "=" * 55)
    print("QUERY 1: APPOINTMENTS BY SPECIALTY")
    print("=" * 55)

    pipeline = [
        {
            "$match": {
                "appointment_date": {
                    "$gte": START_DATE,
                    "$lt": END_DATE
                }
            }
        },
        {
            "$lookup": {
                "from": "doctors",
                "localField": "doctor_id",
                "foreignField": "doctor_id",
                "as": "doctor"
            }
        },
        {"$unwind": "$doctor"},
        {
            "$match": {
                "doctor.specialty_id": SPECIALTY_ID
            }
        },
        {
            "$sort": {
                "appointment_date": DESCENDING
            }
        },
        {"$limit": RESULT_LIMIT},
        {
            "$lookup": {
                "from": "patients",
                "localField": "patient_id",
                "foreignField": "patient_id",
                "as": "patient"
            }
        },
        {"$unwind": "$patient"},
        {
            "$lookup": {
                "from": "specialties",
                "localField": "doctor.specialty_id",
                "foreignField": "specialty_id",
                "as": "specialty"
            }
        },
        {"$unwind": "$specialty"},
        {
            "$project": {
                "_id": 0,
                "patient_name": "$patient.name",
                "doctor_name": "$doctor.name",
                "specialty": "$specialty.name",
                "appointment_date": 1,
                "appointment_status": "$status"
            }
        }
    ]

    start = perf_counter()

    results = list(
        db.appointments.aggregate(
            pipeline,
            allowDiskUse=True
        )
    )

    elapsed = (perf_counter() - start) * 1000

    for result in results[:5]:
        pprint(result)

    print(f"\nReturned documents: {len(results)}")
    print(f"Execution time: {elapsed:.3f} ms")

    return pipeline


# ==================================================
# QUERY 2
# All appointments for a selected patient.
#
# Collections:
# appointments, patients, doctors, specialties
# ==================================================

def query_2():
    print("\n" + "=" * 55)
    print("QUERY 2: APPOINTMENTS BY PATIENT")
    print("=" * 55)

    pipeline = [
        {
            "$match": {
                "patient_id": PATIENT_ID
            }
        },
        {
            "$lookup": {
                "from": "patients",
                "localField": "patient_id",
                "foreignField": "patient_id",
                "as": "patient"
            }
        },
        {"$unwind": "$patient"},
        {
            "$lookup": {
                "from": "doctors",
                "localField": "doctor_id",
                "foreignField": "doctor_id",
                "as": "doctor"
            }
        },
        {"$unwind": "$doctor"},
        {
            "$lookup": {
                "from": "specialties",
                "localField": "doctor.specialty_id",
                "foreignField": "specialty_id",
                "as": "specialty"
            }
        },
        {"$unwind": "$specialty"},
        {
            "$sort": {
                "appointment_date": DESCENDING
            }
        },
        {
            "$project": {
                "_id": 0,
                "patient_id": 1,
                "patient_name": "$patient.name",
                "doctor_name": "$doctor.name",
                "specialty": "$specialty.name",
                "appointment_date": 1,
                "reason_for_visit": 1,
                "appointment_status": "$status"
            }
        }
    ]

    start = perf_counter()

    results = list(
        db.appointments.aggregate(pipeline)
    )

    elapsed = (perf_counter() - start) * 1000

    for result in results:
        pprint(result)

    print(f"\nReturned documents: {len(results)}")
    print(f"Execution time: {elapsed:.3f} ms")

    return pipeline


# ==================================================
# QUERY 3
# Number of appointments per specialty
# within a selected date range.
# ==================================================

def query_3():
    print("\n" + "=" * 55)
    print("QUERY 3: APPOINTMENTS COUNT BY SPECIALTY")
    print("=" * 55)

    pipeline = [
        {
            "$match": {
                "appointment_date": {
                    "$gte": START_DATE,
                    "$lt": END_DATE
                }
            }
        },
        {
            "$lookup": {
                "from": "doctors",
                "localField": "doctor_id",
                "foreignField": "doctor_id",
                "as": "doctor"
            }
        },
        {"$unwind": "$doctor"},
        {
            "$group": {
                "_id": "$doctor.specialty_id",
                "appointment_count": {"$sum": 1}
            }
        },
        {
            "$lookup": {
                "from": "specialties",
                "localField": "_id",
                "foreignField": "specialty_id",
                "as": "specialty"
            }
        },
        {"$unwind": "$specialty"},
        {
            "$project": {
                "_id": 0,
                "specialty": "$specialty.name",
                "appointment_count": 1
            }
        },
        {
            "$sort": {
                "appointment_count": DESCENDING
            }
        }
    ]

    start = perf_counter()

    results = list(
        db.appointments.aggregate(
            pipeline,
            allowDiskUse=True
        )
    )

    elapsed = (perf_counter() - start) * 1000

    for result in results:
        pprint(result)

    print(f"\nReturned documents: {len(results)}")
    print(f"Execution time: {elapsed:.3f} ms")

    return pipeline


# ==================================================
# QUERY 4
# Top 10 doctors by completed appointments.
# ==================================================

def query_4():
    print("\n" + "=" * 55)
    print("QUERY 4: TOP 10 DOCTORS")
    print("=" * 55)

    pipeline = [
        {
            "$match": {
                "status": "Completed"
            }
        },
        {
            "$group": {
                "_id": "$doctor_id",
                "completed_appointments": {"$sum": 1}
            }
        },
        {
            "$sort": {
                "completed_appointments": DESCENDING
            }
        },
        {"$limit": 10},
        {
            "$lookup": {
                "from": "doctors",
                "localField": "_id",
                "foreignField": "doctor_id",
                "as": "doctor"
            }
        },
        {"$unwind": "$doctor"},
        {
            "$lookup": {
                "from": "specialties",
                "localField": "doctor.specialty_id",
                "foreignField": "specialty_id",
                "as": "specialty"
            }
        },
        {"$unwind": "$specialty"},
        {
            "$project": {
                "_id": 0,
                "doctor_name": "$doctor.name",
                "specialty": "$specialty.name",
                "completed_appointments": 1
            }
        }
    ]

    start = perf_counter()

    results = list(
        db.appointments.aggregate(pipeline)
    )

    elapsed = (perf_counter() - start) * 1000

    for result in results:
        pprint(result)

    print(f"\nReturned documents: {len(results)}")
    print(f"Execution time: {elapsed:.3f} ms")

    return pipeline


# ==================================================
# MAIN
# ==================================================

def main():
    create_indexes()

    query_1()
    query_2()
    query_3()
    query_4()

    print("\nAll MongoDB queries executed successfully!")


if __name__ == "__main__":
    try:
        main()
    finally:
        client.close()
