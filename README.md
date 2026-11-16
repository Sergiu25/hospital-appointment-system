# Hospital Appointment System

Database Systems Project, Situation 3

## 1. Project Overview

This project implements a hospital appointment management system using two database technologies:

- **PostgreSQL 18**, for relational data storage, bulk ingestion and performance benchmarking.
- **MongoDB**, for document-oriented storage, aggregation pipelines and multi-collection queries.

Python 3.13 is used for synthetic data generation, database loading, integrity validation and performance measurements.

The project manages four entities: patients, doctors, medical specialties and appointments.

## 2. Database Design

The database contains four tables or collections.

| Entity | Main attributes |
|---|---|
| Patients | Patient ID, Name, Date of Birth, Phone, City |
| Doctors | Doctor ID, Name, Specialty ID, Years of Experience |
| Specialties | Specialty ID, Name, Description |
| Appointments | Appointment ID, Patient ID, Doctor ID, Date, Time, Reason, Status |

### Relational constraints

PostgreSQL enforces three foreign key relationships:

- `doctors.specialty_id` references `specialties.specialty_id`.
- `appointments.patient_id` references `patients.patient_id`.
- `appointments.doctor_id` references `doctors.doctor_id`.

MongoDB represents equivalent logical relationships using identifiers and `$lookup` operations. Referential integrity is checked by the Python validation script.

## 3. Data Volume

The PostgreSQL implementation contains:

| Table | Rows |
|---|---:|
| specialties | 30 |
| doctors | 1,000 |
| patients | 5,000,000 |
| appointments | 5,000,000 |
| **Total** | **10,001,030** |

The MongoDB demonstration dataset contains 21,030 documents, including 10,000 patients and 10,000 appointments.

Synthetic data is generated deterministically using fixed random seeds. The data contains no real patient information.

## 4. Requirements

The project was developed using:

- Windows, 64-bit
- Python 3.13
- PostgreSQL 18
- MongoDB Server
- PyCharm
- pgAdmin 4
- MongoDB Compass

Required Python libraries:

- Psycopg 3
- PyMongo

Install dependencies:

```bash
python -m pip install -r requirements.txt
```

PostgreSQL must be accessible at `localhost:5432`.

MongoDB must be accessible at `localhost:27017`.

The PostgreSQL database is named `hospital_appointments`, and the MongoDB database is named `hospital_appointments_nosql`.

## 5. Project Files

| File | Purpose |
|---|---|
| `generate_data.py` | Generates reproducible synthetic data |
| `load_postgres.py` | Loads PostgreSQL using COPY and measures insertion throughput |
| `load_mongodb.py` | Loads MongoDB using batch inserts |
| `mongodb_queries.py` | Executes four MongoDB aggregation queries |
| `mongodb_optimization.py` | Benchmarks an optimized specialty query |
| `benchmark_generation.py` | Measures Python-only data generation speed |
| `compare_databases.py` | Compares query results and latency |
| `final_validation.py` | Validates database integrity and benchmarks PostgreSQL |
| `schema.sql` | Creates the relational schema |
| `indexes.sql` | Creates additional PostgreSQL indexes |
| `queries.sql` | Contains SQL queries and validation statements |
| `database_comparison.csv` | Contains comparative query benchmark results |
| `final_validation_results.csv` | Contains full-volume PostgreSQL query benchmark results |

## 6. PostgreSQL Setup

Create an empty PostgreSQL database named `hospital_appointments`, using pgAdmin or another PostgreSQL client.

Run `schema.sql` against this database to create the four tables and their constraints.

Then configure `load_postgres.py`:

```python
PATIENT_COUNT = 5_000_000
APPOINTMENT_COUNT = 5_000_000
DOCTOR_COUNT = 1_000
```

Run:

```bash
python load_postgres.py
```

The script requests the PostgreSQL password, recreates the synthetic table contents and measures ingestion performance.

**Warning:** The loader truncates the four project tables before loading. Do not run it against a database containing data that must be retained.

After loading, execute `indexes.sql` to create the query-specific indexes and refresh planner statistics.

### PostgreSQL configuration

The initial experiments used the default `max_wal_size` of 1 GB.

A subsequent benchmark was performed with:

```sql
ALTER SYSTEM SET max_wal_size = '4GB';
```

After changing the setting, the PostgreSQL configuration was reloaded.

The benchmark used `synchronous_commit = on`, and foreign key constraints remained active.

## 7. MongoDB Setup

Start MongoDB Server and ensure that `mongodb://localhost:27017/` is accessible.

Run:

```bash
python load_mongodb.py
```

The loader populates the following MongoDB collections:

- `specialties`
- `doctors`
- `patients`
- `appointments`

**Warning:** The loader drops and recreates these four project collections.

Next, run:

```bash
python mongodb_queries.py
```

This creates the MongoDB query indexes and executes the aggregation pipelines.

## 8. Queries

The project implements four SQL and MongoDB queries.

### Query 1: Appointments by Specialty

Returns appointments for a selected medical specialty, including patient name, doctor name, specialty, appointment date and status.

The benchmark version includes filtering by appointment date and limits the displayed results to 100.

### Query 2: Appointments by Patient

Returns all appointments for a selected patient, including doctor name, specialty, date, reason for visit and status.

### Query 3: Appointment Count by Specialty

Counts the appointments associated with each medical specialty during a selected date range.

### Query 4: Top Doctors

Returns the ten doctors with the highest numbers of completed appointments.

The first two queries join all four entities in both PostgreSQL and MongoDB.

## 9. Bulk Ingestion Strategy

PostgreSQL data loading is implemented using Psycopg 3 and `COPY FROM STDIN`.

Python generators produce records incrementally, avoiding the need to keep millions of records in RAM.

The loader inserts data in referential order:

1. Specialties
2. Doctors
3. Patients
4. Appointments

The total measured load time includes data generation, database transmission and the final transaction commit.

The password input and subsequent row-count verification are excluded from the measured ingestion interval.

### PostgreSQL insertion benchmarks

| Dataset | Total time | Insertion rate |
|---|---:|---:|
| 10K patients + 10K appointments | 0.199 s | 105,465 rows/s |
| 1M patients + 1M appointments | 18.406 s | 108,717 rows/s |
| 5M + 5M, WAL limit 1 GB | 176.577 s | 56,638 rows/s |
| 5M + 5M, WAL limit 4 GB | 152.335 s | 65,651 rows/s |

The full-volume benchmark exceeded the alternative target of 50,000 rows/second, but did not reach the primary target of 100,000 rows/second.

The additional query-specific indexes were created after the bulk loading experiments. Therefore, these results should not be interpreted as indexed-table ingestion throughput.

### Generation benchmark

Generating 5 million patients and 5 million appointments without database insertion required 25.582 seconds.

### MongoDB insertion benchmark

MongoDB loaded 21,030 documents in 0.389 seconds, corresponding to approximately 54,124 documents/second.

This result is not directly comparable with the PostgreSQL full-volume ingestion result due to differences in dataset size and loading mechanisms.

## 10. Query Performance

PostgreSQL query latency was measured through Python using five runs after a warm-up execution.

Results for the full PostgreSQL database:

| Query | Average | Median |
|---|---:|---:|
| Query 1, specialty and date | 3.372 ms | 3.148 ms |
| Query 2, patient | 0.410 ms | 0.391 ms |

The specialty query was also analyzed using `EXPLAIN (ANALYZE, BUFFERS)`.

A date-oriented index was associated with a reduction in measured execution time from 235.855 ms to 29.049 ms in the tested execution plans.

MongoDB query optimization changed the driving collection from `appointments` to `doctors` for the specialty query.

Five post-warm-up executions of the optimized MongoDB query produced a median of 26.885 ms on the 10,000-appointment dataset.

These results have different measurement conditions and should not be treated as a direct cross-database comparison.

## 11. Comparative Benchmark

Run:

```bash
python compare_databases.py
```

The program executes four equivalent queries against a logical subset of 10,000 appointments.

It performs five measured executions after a warm-up and validates the result sets.

| Query | PostgreSQL median | MongoDB median |
|---|---:|---:|
| Specialty | 2.064 ms | 12.521 ms |
| Patient | 0.479 ms | 0.796 ms |
| Specialty count | 2.577 ms | 130.287 ms |
| Top doctors | 3.084 ms | 6.715 ms |

All four result sets matched.

The measurements are client-side latencies. PostgreSQL stores 10 million records across the two main tables, while MongoDB contains 20,000 records across the equivalent collections. The benchmark restricts both query workloads to the same logical appointment IDs, but their physical database sizes differ.

Consequently, the results demonstrate this implementation's measured behavior, rather than general superiority of one database system.

## 12. Integrity Validation

Run:

```bash
python final_validation.py
```

The program verifies MongoDB relationships and lists the PostgreSQL foreign keys and indexes.

The recorded MongoDB validation results were:

- Doctors to specialties: 0 invalid references
- Appointments to patients: 0 invalid references
- Appointments to doctors: 0 invalid references

The three PostgreSQL foreign key constraints were validated successfully.

The program also benchmarks the two mandatory PostgreSQL queries and exports the measurements to `final_validation_results.csv`.

## 13. Design Decisions

The relational database uses `BIGINT` primary keys to support large identifier ranges.

Foreign keys provide database-enforced referential integrity.

Bulk loading is performed before creating secondary query indexes to reduce the cost of maintaining additional index structures during the initial ingestion.

Indexes on patient identifiers, doctor identifiers and appointment dates support common lookup patterns.

The project uses ordinary, non-partitioned PostgreSQL tables. At the tested data volume, the combination of `COPY`, indexing and query optimization was sufficient to meet the alternative ingestion target and achieve low measured query latency.

Partitioning remains a possible future experiment, but no partitioning performance benefit was measured in this project.

## 14. Limitations

The project uses deterministic synthetic data rather than real clinical records.

Each patient has one appointment in the full-volume generated dataset.

The Python loaders recreate data when executed, and the benchmark results depend on local hardware, disk conditions, database settings and caching.

The ingestion experiments were not repeated enough times to establish statistical confidence in the observed improvement from increasing `max_wal_size`.

The cross-database comparison uses identical logical subsets but different physical database sizes.

## 15. Conclusion

The project demonstrates a reproducible approach to generating, loading, indexing and querying a large relational medical appointment dataset, together with an equivalent MongoDB query implementation.

PostgreSQL successfully stored over 10 million records with validated foreign keys and achieved 65,651 inserted records per second in the best recorded full-volume experiment.

Both mandatory queries were implemented in PostgreSQL and MongoDB, with additional aggregation queries, integrity checks and performance measurements.