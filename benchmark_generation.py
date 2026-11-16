
import time

from generate_data import (
    generate_patients,
    generate_appointments
)

PATIENT_COUNT = 5_000_000
APPOINTMENT_COUNT = 5_000_000

def benchmark(name, generator):
    start = time.perf_counter()
    count = 0

    for _ in generator:
        count += 1

    elapsed = time.perf_counter() - start

    print(f"\n{name}")
    print(f"Rows: {count:,}")
    print(f"Time: {elapsed:.3f} seconds")
    print(f"Rate: {count / elapsed:,.2f} rows/sec")

    return elapsed


if __name__ == "__main__":
    total_start = time.perf_counter()

    benchmark(
        "PATIENT GENERATION",
        generate_patients(PATIENT_COUNT)
    )

    benchmark(
        "APPOINTMENT GENERATION",
        generate_appointments(
            count=APPOINTMENT_COUNT,
            patient_count=PATIENT_COUNT,
            doctor_count=1_000
        )
    )

    total_time = time.perf_counter() - total_start

    print("\n========== TOTAL ==========")
    print(f"Generation time: {total_time:.3f} seconds")
    print("===========================")
