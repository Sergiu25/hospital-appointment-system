
import os
import csv
import getpass
import statistics
import time
from datetime import datetime, date

import psycopg
from pymongo import MongoClient


# ==================================================
# CONFIGURATION
# ==================================================

POSTGRES_CONFIG = {
    "host": "localhost",
    "port": 5432,
    "dbname": "hospital_appointments",
    "user": "postgres"
}

MONGO_URI = "mongodb://localhost:27017/"
MONGO_DATABASE = "hospital_appointments_nosql"

PATIENT_ID = 100
SPECIALTY_ID = 1

START_DATE = date(2026, 1, 1)
END_DATE = date(2027, 1, 1)

# Compare identical subsets of both databases
DATA_LIMIT = 10_000
RESULT_LIMIT = 100

REPETITIONS = 5
OUTPUT_FILE = "database_comparison.csv"


# ==================================================
# POSTGRESQL QUERIES
# ==================================================

SQL_QUERIES = {
    "Q1_Specialty": """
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
        WHERE s.specialty_id = %(specialty)s
          AND a.appointment_date >= %(start)s
          AND a.appointment_date < %(end)s
          AND a.appointment_id <= %(limit)s
        ORDER BY
            a.appointment_date DESC,
            a.appointment_id DESC
        LIMIT 100;
    """,

    "Q2_Patient": """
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
        WHERE p.patient_id = %(patient)s
          AND a.appointment_id <= %(limit)s
        ORDER BY
            a.appointment_date DESC,
            a.appointment_id DESC;
    """,

    "Q3_Specialty_Count": """
        SELECT
            s.name AS specialty,
            COUNT(*) AS appointment_count
        FROM appointments a
        JOIN doctors d
            ON a.doctor_id = d.doctor_id
        JOIN specialties s
            ON d.specialty_id = s.specialty_id
        WHERE a.appointment_date >= %(start)s
          AND a.appointment_date < %(end)s
          AND a.appointment_id <= %(limit)s
        GROUP BY s.specialty_id, s.name
        ORDER BY
            appointment_count DESC,
            s.name ASC;
    """,

    "Q4_Top_Doctors": """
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
          AND a.appointment_id <= %(limit)s
        GROUP BY d.doctor_id, d.name, s.name
        ORDER BY
            completed_appointments DESC,
            d.doctor_id ASC
        LIMIT 10;
    """
}


# ==================================================
# MONGODB QUERIES
# ==================================================

def mongo_pipelines():
    start = datetime.combine(
        START_DATE, datetime.min.time()
    )
    end = datetime.combine(
        END_DATE, datetime.min.time()
    )

    date_filter = {
        "$gte": start,
        "$lt": end
    }

    query1 = [
        {"$match": {"specialty_id": SPECIALTY_ID}},
        {
            "$lookup": {
                "from": "appointments",
                "localField": "_id",
                "foreignField": "doctor_id",
                "pipeline": [
                    {
                        "$match": {
                            "appointment_date": date_filter,
                            "appointment_id": {
                                "$lte": DATA_LIMIT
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
                "appointments.appointment_date": -1,
                "appointments.appointment_id": -1
            }
        },
        {"$limit": RESULT_LIMIT},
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

    query2 = [
        {
            "$match": {
                "patient_id": PATIENT_ID,
                "appointment_id": {"$lte": DATA_LIMIT}
            }
        },
        {
            "$lookup": {
                "from": "patients",
                "localField": "patient_id",
                "foreignField": "_id",
                "as": "patient"
            }
        },
        {"$unwind": "$patient"},
        {
            "$lookup": {
                "from": "doctors",
                "localField": "doctor_id",
                "foreignField": "_id",
                "as": "doctor"
            }
        },
        {"$unwind": "$doctor"},
        {
            "$lookup": {
                "from": "specialties",
                "localField": "doctor.specialty_id",
                "foreignField": "_id",
                "as": "specialty"
            }
        },
        {"$unwind": "$specialty"},
        {
            "$sort": {
                "appointment_date": -1,
                "appointment_id": -1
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

    query3 = [
        {
            "$match": {
                "appointment_id": {"$lte": DATA_LIMIT},
                "appointment_date": date_filter
            }
        },
        {
            "$lookup": {
                "from": "doctors",
                "localField": "doctor_id",
                "foreignField": "_id",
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
                "foreignField": "_id",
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
                "appointment_count": -1,
                "specialty": 1
            }
        }
    ]

    query4 = [
        {
            "$match": {
                "appointment_id": {"$lte": DATA_LIMIT},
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
                "completed_appointments": -1,
                "_id": 1
            }
        },
        {"$limit": 10},
        {
            "$lookup": {
                "from": "doctors",
                "localField": "_id",
                "foreignField": "_id",
                "as": "doctor"
            }
        },
        {"$unwind": "$doctor"},
        {
            "$lookup": {
                "from": "specialties",
                "localField": "doctor.specialty_id",
                "foreignField": "_id",
                "as": "specialty"
            }
        },
        {"$unwind": "$specialty"},
        {
            "$project": {
                "_id": 0,
                "doctor_id": "$_id",
                "doctor_name": "$doctor.name",
                "specialty": "$specialty.name",
                "completed_appointments": 1
            }
        }
    ]

    return {
        "Q1_Specialty": (db.doctors, query1),
        "Q2_Patient": (db.appointments, query2),
        "Q3_Specialty_Count": (db.appointments, query3),
        "Q4_Top_Doctors": (db.appointments, query4)
    }


# ==================================================
# NORMALIZE RESULTS FOR VALIDATION
# ==================================================

COLUMNS = {
    "Q1_Specialty": [
        "patient_name", "doctor_name", "specialty",
        "appointment_date", "appointment_status"
    ],
    "Q2_Patient": [
        "patient_id", "patient_name", "doctor_name",
        "specialty", "appointment_date",
        "reason_for_visit", "appointment_status"
    ],
    "Q3_Specialty_Count": [
        "specialty", "appointment_count"
    ],
    "Q4_Top_Doctors": [
        "doctor_id", "doctor_name", "specialty",
        "completed_appointments"
    ]
}


def normalize_value(value):
    if isinstance(value, datetime):
        return value.date().isoformat()
    if isinstance(value, date):
        return value.isoformat()
    return value


def normalize_sql(rows):
    return [
        tuple(normalize_value(v) for v in row)
        for row in rows
    ]


def normalize_mongo(name, documents):
    return [
        tuple(
            normalize_value(doc.get(column))
            for column in COLUMNS[name]
        )
        for doc in documents
    ]


# ==================================================
# BENCHMARK FUNCTIONS
# ==================================================

def benchmark_postgres(conn, name, params):
    query = SQL_QUERIES[name]
    times = []

    with conn.cursor() as cursor:
        # Warm-up
        cursor.execute(query, params)
        expected = normalize_sql(cursor.fetchall())

        for _ in range(REPETITIONS):
            start = time.perf_counter()

            cursor.execute(query, params)
            rows = cursor.fetchall()

            elapsed = (
                time.perf_counter() - start
            ) * 1000

            times.append(elapsed)

        return times, expected


def benchmark_mongo(name, collection, pipeline):
    times = []

    # Warm-up
    expected = normalize_mongo(
        name,
        list(collection.aggregate(pipeline))
    )

    for _ in range(REPETITIONS):
        start = time.perf_counter()

        documents = list(
            collection.aggregate(pipeline)
        )

        elapsed = (
            time.perf_counter() - start
        ) * 1000

        times.append(elapsed)

    return times, expected


def print_statistics(database, name, times):
    print(f"\n{database} - {name}")

    for i, value in enumerate(times, start=1):
        print(f"Run {i}: {value:.3f} ms")

    print(f"Average: {statistics.mean(times):.3f} ms")
    print(f"Median: {statistics.median(times):.3f} ms")
    print(f"Minimum: {min(times):.3f} ms")
    print(f"Maximum: {max(times):.3f} ms")


# ==================================================
# VALIDATE DATA VOLUME
# ==================================================

def validate_data(pg_conn, mongo_db):
    with pg_conn.cursor() as cursor:
        cursor.execute("""
            SELECT
                (SELECT COUNT(*) FROM patients),
                (SELECT COUNT(*) FROM appointments)
        """)
        pg_patients, pg_appointments = cursor.fetchone()

    mongo_patients = mongo_db.patients.count_documents({})
    mongo_appointments = mongo_db.appointments.count_documents({})

    print("\nDATABASE VOLUMES")
    print(f"PostgreSQL patients: {pg_patients:,}")
    print(f"PostgreSQL appointments: {pg_appointments:,}")
    print(f"MongoDB patients: {mongo_patients:,}")
    print(f"MongoDB appointments: {mongo_appointments:,}")

    if min(
        pg_patients,
        pg_appointments,
        mongo_patients,
        mongo_appointments
    ) < DATA_LIMIT:
        raise ValueError(
            "Not enough records for the selected comparison."
        )

    # The generated datasets use sequential IDs.
    # Validate the exact comparison subset.
    with pg_conn.cursor() as cursor:
        cursor.execute("""
            SELECT COUNT(*)
            FROM appointments
            WHERE appointment_id BETWEEN 1 AND %s
        """, (DATA_LIMIT,))
        pg_subset = cursor.fetchone()[0]

    mongo_subset = mongo_db.appointments.count_documents({
        "appointment_id": {
            "$gte": 1,
            "$lte": DATA_LIMIT
        }
    })

    if pg_subset != DATA_LIMIT or mongo_subset != DATA_LIMIT:
        raise ValueError(
            "Comparison subsets do not contain "
            "the expected number of appointments."
        )


# ==================================================
# MAIN
# ==================================================

def main():
    password = input("Introdu parola PostgreSQL: ")
    config = {
        **POSTGRES_CONFIG,
        "password": password
    }

    params = {
        "specialty": SPECIALTY_ID,
        "patient": PATIENT_ID,
        "start": START_DATE,
        "end": END_DATE,
        "limit": DATA_LIMIT
    }

    results_csv = []

    with psycopg.connect(**config) as pg_conn:
        with MongoClient(MONGO_URI) as mongo_client:
            mongo_client.admin.command("ping")

            global db
            db = mongo_client[MONGO_DATABASE]

            print("Connected to both databases!")

            validate_data(pg_conn, db)

            pipelines = mongo_pipelines()

            for name in SQL_QUERIES:
                print("\n" + "=" * 55)
                print(name)
                print("=" * 55)

                pg_times, pg_results = benchmark_postgres(
                    pg_conn, name, params
                )

                collection, pipeline = pipelines[name]

                mongo_times, mongo_results = benchmark_mongo(
                    name, collection, pipeline
                )

                print_statistics(
                    "PostgreSQL", name, pg_times
                )
                print_statistics(
                    "MongoDB", name, mongo_times
                )

                # Compare complete result sets, not just counts.
                matches = pg_results == mongo_results

                print(f"\nPostgreSQL rows: {len(pg_results)}")
                print(f"MongoDB documents: {len(mongo_results)}")
                print(f"Results identical: {matches}")

                if not matches:
                    print("WARNING: Results differ!")
                    print("PostgreSQL sample:", pg_results[:2])
                    print("MongoDB sample:", mongo_results[:2])

                for database, times in [
                    ("PostgreSQL", pg_times),
                    ("MongoDB", mongo_times)
                ]:
                    results_csv.append({
                        "query": name,
                        "database": database,
                        "data_limit": DATA_LIMIT,
                        "runs": REPETITIONS,
                        "avg_ms": round(
                            statistics.mean(times), 3
                        ),
                        "median_ms": round(
                            statistics.median(times), 3
                        ),
                        "min_ms": round(min(times), 3),
                        "max_ms": round(max(times), 3),
                        "result_count": (
                            len(pg_results)
                            if database == "PostgreSQL"
                            else len(mongo_results)
                        ),
                        "results_identical": matches
                    })

    # Save benchmark results
    with open(
        OUTPUT_FILE,
        "w",
        newline="",
        encoding="utf-8"
    ) as file:
        writer = csv.DictWriter(
            file,
            fieldnames=[
                "query", "database", "data_limit",
                "runs", "avg_ms", "median_ms",
                "min_ms", "max_ms",
                "result_count", "results_identical"
            ]
        )

        writer.writeheader()
        writer.writerows(results_csv)

    print("\n" + "=" * 55)
    print("BENCHMARK COMPLETED")
    print(f"Results saved to: {OUTPUT_FILE}")
    print("=" * 55)


if __name__ == "__main__":
    main()
