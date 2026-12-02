# AWS Data Lake Portfolio

A learning project that demonstrates a simple AWS data-lake workflow using Amazon S3, AWS Glue, PySpark, the Glue Data Catalog, and Amazon Athena. It includes a synthetic CSV data generator, a reusable transformation function, Terraform infrastructure definitions, and a local PySpark test.

> **Status:** The local sample-data and transformation workflow is provided for experimentation. AWS deployment is not yet verified; see [Current limitations](#current-limitations) before attempting to deploy.

## Architecture

![Conceptual AWS data lake architecture](docs/AWS%20Data%20Lake%20Portfolio%20Architecture.png)

The diagram is conceptual. The implemented example focuses on generated CSV data and the S3 raw-to-curated transformation path. Other sources shown in the diagram are potential extensions, not implemented integrations.

```text
Synthetic CSV
    |
    v
Amazon S3 (raw/)
    |
    v
AWS Glue job (PySpark)
    |  Validate required fields, parse timestamps,
    |  cast amounts, derive a date partition,
    |  and remove duplicate IDs
    v
Amazon S3 (curated/, Parquet partitioned by dt)
    |
    v
AWS Glue Data Catalog -> Amazon Athena
```

The Terraform files describe an S3 bucket, Glue catalog databases and crawlers, a Glue job and IAM role, and an Athena workgroup.

## Repository structure

```text
.
├── docs/                 # Conceptual architecture diagram
├── glue_jobs/            # AWS Glue PySpark job
├── scripts/              # Synthetic sample-data generator
├── terraform/            # AWS infrastructure definitions
├── tests/                # Local transformation tests
├── data/                 # Generated sample data (not committed)
├── Makefile
└── requirements.txt
```

## Run the local example

### Requirements

- Python
- Java runtime supported by the installed PySpark version
- `pip`

Create and activate a virtual environment:

```bash
python -m venv .venv
```

```bash
# macOS/Linux
source .venv/bin/activate

# Windows PowerShell
.\.venv\Scripts\Activate.ps1
```

Install the project dependencies, generate sample data, and run the transformation tests:

```bash
python -m pip install -r requirements.txt
python scripts/generate_sample_data.py
python -m pytest tests/ -v
```

The generator writes 1,000 synthetic records to `data/sample.csv`. The test runs the shared `clean_data` function locally; it does not deploy infrastructure or run an AWS Glue job.

## AWS deployment

Deployment is not currently ready to run end to end. The Terraform configuration and Glue script upload workflow need the fixes listed below before applying infrastructure. AWS resources may incur charges; review all planned changes and clean up resources when finished.

## Current limitations

- The AWS provider source in `terraform/main.tf` is misspelled (`hashicrop/aws`); it should be `hashicorp/aws`.
- `terraform/s3.tf` contains an unterminated string for the `raw/` S3 object key, preventing Terraform from parsing the file.
- The Glue job expects `scripts/raw_to_curated.py` in S3, but the repository does not currently define a deployment step or Terraform resource to upload it.
- The Makefile recipes use spaces instead of required tab indentation, and its upload recipe is not valid as written. Do not rely on its targets until they are corrected.
- The Glue job comment says duplicate IDs keep the latest event, but `dropDuplicates(["id"])` does not guarantee which record is kept.
- Malformed timestamps or amounts are not explicitly rejected after casting; add validation and tests if this is part of the intended data contract.

Before presenting this as a deployable portfolio, fix these gaps and verify Terraform formatting, initialization, validation, and planning, then test the full Glue-to-Athena workflow in an AWS account.

## Useful next improvements

1. Make duplicate handling deterministic and test latest-event selection and malformed input.
2. Correct Terraform and Makefile issues, and add a reliable Glue script upload/deployment step.
3. Add CI checks for Python tests and Terraform formatting/validation.
4. Document how to upload data, run crawlers and Glue jobs, and query results in Athena.
5. Add cost guidance, least-privilege IAM policies, S3 public-access protections, and verified cleanup instructions.
