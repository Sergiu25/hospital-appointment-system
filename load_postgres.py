
import os
import getpass
import time
import psycopg
import csv
import io

from generate_data import (
    generate_specialties,
    generate_doctors,
    generate_patients,
    generate_appointments
)

# CONFIGURARE
PATIENT_COUNT = 5_000_000
APPOINTMENT_COUNT = 5_000_000
DOCTOR_COUNT = 1_000

DB_CONFIG = {
    "host": "localhost",
    "port": 5432,
    "dbname": "hospital_appointments",
    "user": "postgres"
}



def copy_data(cursor, table, columns, generator):
    column_names = ", ".join(columns)

    sql = f"""
        COPY {table} ({column_names})
        FROM STDIN
    """

    with cursor.copy(sql) as copy:
        for row in generator:
            copy.write_row(row)

def main():
    password = input("Introdu parola PostgreSQL: ")

    config = {**DB_CONFIG, "password": password}

    print("Conectare la PostgreSQL...")

    with psycopg.connect(**config) as conn:
        print("Conexiune realizata!")

        # ATENTIE: sterge datele de test existente
        # din cele patru tabele.
        with conn.cursor() as cursor:
            cursor.execute("""
                TRUNCATE TABLE
                    appointments,
                    patients,
                    doctors,
                    specialties;
            """)
        conn.commit()

        print("\nIncepem incarcarea datelor...\n")
        start_total = time.perf_counter()

        with conn.cursor() as cursor:
            print("Inserting specialties...")
            copy_data(
                cursor,
                "specialties",
                ["specialty_id", "name", "description"],
                generate_specialties()
            )

            print("Inserting doctors...")
            copy_data(
                cursor,
                "doctors",
                [
                    "doctor_id",
                    "name",
                    "specialty_id",
                    "years_of_experience"
                ],
                generate_doctors(DOCTOR_COUNT)
            )

            print("Inserting patients...")
            start_patients = time.perf_counter()

            copy_data(
                cursor,
                "patients",
                [
                    "patient_id",
                    "name",
                    "date_of_birth",
                    "phone",
                    "city"
                ],
                generate_patients(PATIENT_COUNT)
            )

            patients_time = time.perf_counter() - start_patients

            print("Inserting appointments...")
            start_appointments = time.perf_counter()

            copy_data(
                cursor,
                "appointments",
                [
                    "appointment_id",
                    "patient_id",
                    "doctor_id",
                    "appointment_date",
                    "appointment_time",
                    "reason_for_visit",
                    "status"
                ],
                generate_appointments(
                    count=APPOINTMENT_COUNT,
                    patient_count=PATIENT_COUNT,
                    doctor_count=DOCTOR_COUNT
                )
            )

            appointments_time = (
                time.perf_counter() - start_appointments
            )

        # Include commit-ul in timpul total.
        conn.commit()
        total_time = time.perf_counter() - start_total

        total_rows = (
            PATIENT_COUNT + APPOINTMENT_COUNT
            + DOCTOR_COUNT + 30
        )

        print("\n========== BENCHMARK ==========")
        print(
            f"Patients: {PATIENT_COUNT:,} "
            f"in {patients_time:.3f} seconds"
        )
        print(
            f"Appointments: {APPOINTMENT_COUNT:,} "
            f"in {appointments_time:.3f} seconds"
        )
        print(f"Total time: {total_time:.3f} seconds")
        print(
            f"Total insertion rate: "
            f"{total_rows / total_time:,.2f} rows/sec"
        )
        print("================================")

        print("\nVerificarea datelor:")
        with conn.cursor() as cursor:
            for table in [
                "specialties",
                "doctors",
                "patients",
                "appointments"
            ]:
                cursor.execute(
                    f"SELECT COUNT(*) FROM {table}"
                )
                count = cursor.fetchone()[0]
                print(f"{table}: {count:,} rows")


if __name__ == "__main__":
    main()
