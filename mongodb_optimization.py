
from datetime import datetime
from statistics import median
from time import perf_counter

from pymongo import MongoClient

MONGO_URI = "mongodb://localhost:27017/"
DATABASE_NAME = "hospital_appointments_nosql"

SPECIALTY_ID = 1
START_DATE = datetime(2026, 1, 1)
END_DATE = datetime(2027, 1, 1)
REPETITIONS = 5

pipeline = [
    {"$match": {"specialty_id": SPECIALTY_ID}},
    {
        "$lookup": {
            "from": "appointments",
            "localField": "doctor_id",
            "foreignField": "doctor_id",
            "pipeline": [
                {
                    "$match": {
                        "appointment_date": {
                            "$gte": START_DATE,
                            "$lt": END_DATE
                        }
                    }
                }
            ],
            "as": "appointments"
        }
    },
    {"$unwind": "$appointments"},
    {
        "$sort": {
            "appointments.appointment_date": -1
        }
    },
    {"$limit": 100},
    {
        "$lookup": {
            "from": "patients",
            "localField": "appointments.patient_id",
            "foreignField": "_id",
            "as": "patient"
        }
    },
    {"$unwind": "$patient"},
    {
        "$lookup": {
            "from": "specialties",
            "localField": "specialty_id",
            "foreignField": "_id",
            "as": "specialty"
        }
    },
    {"$unwind": "$specialty"},
    {
        "$project": {
            "_id": 0,
            "patient_name": "$patient.name",
            "doctor_name": "$name",
            "specialty": "$specialty.name",
            "appointment_date":
                "$appointments.appointment_date",
            "appointment_status":
                "$appointments.status"
        }
    }
]


def main():
    with MongoClient(MONGO_URI) as client:
        db = client[DATABASE_NAME]
        client.admin.command("ping")

        print("MongoDB connection successful!")

        # Warm-up, excluded from benchmark
        list(db.doctors.aggregate(pipeline))

        execution_times = []
        results = []

        for i in range(REPETITIONS):
            start = perf_counter()

            results = list(
                db.doctors.aggregate(pipeline)
            )

            elapsed = (
                perf_counter() - start
            ) * 1000

            execution_times.append(elapsed)

            print(
                f"Run {i + 1}: "
                f"{elapsed:.3f} ms"
            )

        print("\n========== RESULTS ==========")
        print(f"Documents: {len(results)}")
        print(
            f"Average: "
            f"{sum(execution_times) / REPETITIONS:.3f} ms"
        )
        print(
            f"Median: "
            f"{median(execution_times):.3f} ms"
        )
        print(
            f"Minimum: "
            f"{min(execution_times):.3f} ms"
        )
        print(
            f"Maximum: "
            f"{max(execution_times):.3f} ms"
        )
        print("=============================")

        print("\nFirst 3 results:")
        for result in results[:3]:
            print(result)


if __name__ == "__main__":
    main()
