
import csv
import statistics
import time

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
MONGO_DB = "hospital_appointments_nosql"

REPETITIONS = 5
OUTPUT_FILE = "final_validation_results.csv"


# ==================================================
# MONGODB INTEGRITY CHECKS
# ==================================================

def check_mongo_references(db, source, foreign_id, target):
    pipeline = [
        {
            "$lookup": {
                "from": target,
                "localField": foreign_id,
                "foreignField": "_id",
                "as": "matched"
            }
        },
        {
            "$match": {
                "matched.0": {"$exists": False}
            }
        },
        {"$count": "invalid_count"}
    ]

    result = list(db[source].aggregate(pipeline))
    invalid = result[0]["invalid_count"] if result else 0

    status = "PASS" if invalid == 0 else "FAIL"

    print(
        f"{source}.{foreign_id} -> {target}: "
        f"{invalid} invalid references [{status}]"
    )

    return {
        "check": f"{source}.{foreign_id} -> {target}",
        "invalid_references": invalid,
        "status": status
    }


def validate_mongodb(db):
    print("\n" + "=" * 55)
    print("MONGODB REFERENTIAL INTEGRITY")
    print("=" * 55)

    checks = [
        ("doctors", "specialty_id", "specialties"),
        ("appointments", "patient_id", "patients"),
        ("appointments", "doctor_id", "doctors")
    ]

    results = []

    for source, field, target in checks:
        result = check_mongo_references(
            db, source, field, target
        )
        results.append(result)

    if all(r["status"] == "PASS" for r in results):
        print("\nAll MongoDB references are valid!")
    else:
        print("\nWARNING: Invalid references detected!")

    return results


# ==================================================
# POSTGRESQL CONSTRAINTS AND INDEXES
# ==================================================

def validate_postgres(conn):
    print("\n" + "=" * 55)
    print("POSTGRESQL VALIDATION")
    print("=" * 55)

    with conn.cursor() as cursor:
        for table in ["patients", "appointments"]:
            cursor.execute(
                f"SELECT COUNT(*) FROM {table}"
            )
            count = cursor.fetchone()[0]
            print(f"{table}: {count:,} rows")

        cursor.execute("""
            SELECT
                conname,
                conrelid::regclass::text,
                convalidated
            FROM pg_constraint
            WHERE contype = 'f'
              AND connamespace = 'public'::regnamespace
            ORDER BY conname;
        """)

        print("\nForeign key constraints:")

        for name, table, validated in cursor.fetchall():
            print(
                f"{table}: {name} "
                f"(validated={validated})"
            )

        cursor.execute("""
            SELECT
                tablename,
                indexname
            FROM pg_indexes
            WHERE schemaname = 'public'
            ORDER BY tablename, indexname;
        """)

        print("\nExisting indexes:")

        for table, index in cursor.fetchall():
            print(f"{table}: {index}")


# ==================================================
# POSTGRESQL QUERIES
# ==================================================

QUERIES = {
    "Q1_Specialty_Date": """
        SELECT
            p.name AS patient_name,
            d.name AS doctor_name,
            s.name AS specialty,
            a.appointment_date,
            a.status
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
        ORDER BY a.appointment_date DESC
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
            a.status
        FROM appointments a
        JOIN patients p
            ON a.patient_id = p.patient_id
        JOIN doctors d
            ON a.doctor_id = d.doctor_id
        JOIN specialties s
            ON d.specialty_id = s.specialty_id
        WHERE p.patient_id = 100
        ORDER BY a.appointment_date DESC;
    """
}


# ==================================================
# POSTGRESQL BENCHMARK
# ==================================================

def benchmark_query(conn, name, query):
    times = []

    with conn.cursor() as cursor:
        # Warm-up, excluded from measurement
        cursor.execute(query)
        cursor.fetchall()

        for run in range(1, REPETITIONS + 1):
            start = time.perf_counter()

            cursor.execute(query)
            rows = cursor.fetchall()

            elapsed = (
                time.perf_counter() - start
            ) * 1000

            times.append(elapsed)

            print(
                f"Run {run}: {elapsed:.3f} ms "
                f"({len(rows)} rows)"
            )

    result = {
        "query": name,
        "database": "PostgreSQL",
        "runs": REPETITIONS,
        "avg_ms": round(statistics.mean(times), 3),
        "median_ms": round(statistics.median(times), 3),
        "min_ms": round(min(times), 3),
        "max_ms": round(max(times), 3)
    }

    print(f"Average: {result['avg_ms']:.3f} ms")
    print(f"Median: {result['median_ms']:.3f} ms")

    return result


def benchmark_postgres(conn):
    print("\n" + "=" * 55)
    print("POSTGRESQL QUERY BENCHMARK")
    print("=" * 55)

    results = []

    for name, query in QUERIES.items():
        print(f"\n{name}")

        result = benchmark_query(
            conn, name, query
        )

        results.append(result)

    return results


# ==================================================
# EXPORT RESULTS
# ==================================================

def export_results(results):
    with open(
        OUTPUT_FILE,
        "w",
        newline="",
        encoding="utf-8"
    ) as file:
        writer = csv.DictWriter(
            file,
            fieldnames=[
                "query",
                "database",
                "runs",
                "avg_ms",
                "median_ms",
                "min_ms",
                "max_ms"
            ]
        )

        writer.writeheader()
        writer.writerows(results)

    print(f"\nResults exported to {OUTPUT_FILE}")


# ==================================================
# MAIN
# ==================================================

def main():
    # Input is used because getpass does not
    # work correctly in your PyCharm Run console.
    password = input("Introdu parola PostgreSQL: ")

    config = {
        **POSTGRES_CONFIG,
        "password": password
    }

    with psycopg.connect(**config) as pg_conn:
        with MongoClient(
            MONGO_URI,
            serverSelectionTimeoutMS=5000
        ) as mongo_client:

            mongo_client.admin.command("ping")
            mongo_db = mongo_client[MONGO_DB]

            print("\nConnected to both databases!")

            mongo_checks = validate_mongodb(mongo_db)
            validate_postgres(pg_conn)

            results = benchmark_postgres(pg_conn)
            export_results(results)

            print("\n" + "=" * 55)
            print("FINAL VALIDATION COMPLETED")
            print("=" * 55)

            if all(
                check["status"] == "PASS"
                for check in mongo_checks
            ):
                print("MongoDB integrity: PASS")
            else:
                print("MongoDB integrity: FAIL")

            print("PostgreSQL benchmarks: COMPLETED")


if __name__ == "__main__":
    main()
