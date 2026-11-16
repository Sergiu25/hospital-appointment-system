
import time
from datetime import datetime, time as dt_time
from itertools import islice

from pymongo import MongoClient

from generate_data import (
    generate_specialties,
    generate_doctors,
    generate_patients,
    generate_appointments
)

MONGO_URI = "mongodb://localhost:27017/"
DB_NAME = "hospital_appointments_nosql"

PATIENT_COUNT = 10_000
APPOINTMENT_COUNT = 10_000
DOCTOR_COUNT = 1_000
BATCH_SIZE = 10_000


def mongo_date(value):
    return datetime.combine(value, dt_time.min)


def specialty_document(row):
    return {
        "_id": row[0],
        "specialty_id": row[0],
        "name": row[1],
        "description": row[2]
    }


def doctor_document(row):
    return {
        "_id": row[0],
        "doctor_id": row[0],
        "name": row[1],
        "specialty_id": row[2],
        "years_of_experience": row[3]
    }


def patient_document(row):
    return {
        "_id": row[0],
        "patient_id": row[0],
        "name": row[1],
        "date_of_birth": mongo_date(row[2]),
        "phone": row[3],
        "city": row[4]
    }


def appointment_document(row):
    return {
        "_id": row[0],
        "appointment_id": row[0],
        "patient_id": row[1],
        "doctor_id": row[2],
        "appointment_date": mongo_date(row[3]),
        "appointment_time": row[4],
        "reason_for_visit": row[5],
        "status": row[6]
    }


def insert_batches(collection, generator, converter):
    inserted = 0

    while True:
        rows = list(islice(generator, BATCH_SIZE))

        if not rows:
            break

        documents = [converter(row) for row in rows]

        result = collection.insert_many(
            documents,
            ordered=False
        )

        inserted += len(result.inserted_ids)

    return inserted


def load_collection(db, name, generator, converter):
    start = time.perf_counter()

    count = insert_batches(
        db[name],
        generator,
        converter
    )

    elapsed = time.perf_counter() - start

    print(
        f"{name}: {count:,} documents "
        f"in {elapsed:.3f} seconds"
    )

    return count, elapsed


def main():
    with MongoClient(
        MONGO_URI,
        serverSelectionTimeoutMS=5000
    ) as client:

        client.admin.command("ping")
        print("MongoDB connection successful!")

        db = client[DB_NAME]

        # Sterge numai colectiile acestui proiect.
        for name in [
            "appointments",
            "patients",
            "doctors",
            "specialties"
        ]:
            db[name].drop()

        print("\nStarting MongoDB data loading...\n")

        start_total = time.perf_counter()

        results = []

        results.append(load_collection(
            db,
            "specialties",
            generate_specialties(),
            specialty_document
        ))

        results.append(load_collection(
            db,
            "doctors",
            generate_doctors(DOCTOR_COUNT),
            doctor_document
        ))

        results.append(load_collection(
            db,
            "patients",
            generate_patients(PATIENT_COUNT),
            patient_document
        ))

        results.append(load_collection(
            db,
            "appointments",
            generate_appointments(
                count=APPOINTMENT_COUNT,
                patient_count=PATIENT_COUNT,
                doctor_count=DOCTOR_COUNT
            ),
            appointment_document
        ))

        total_time = time.perf_counter() - start_total
        total_rows = sum(count for count, _ in results)

        print("\n========== MONGODB BENCHMARK ==========")
        print(f"Total documents: {total_rows:,}")
        print(f"Total time: {total_time:.3f} seconds")
        print(
            f"Insertion rate: "
            f"{total_rows / total_time:,.2f} docs/sec"
        )
        print("=======================================")

        print("\nVerifying collections:")

        for name in [
            "specialties",
            "doctors",
            "patients",
            "appointments"
        ]:
            count = db[name].count_documents({})
            print(f"{name}: {count:,} documents")


if __name__ == "__main__":
    main()
