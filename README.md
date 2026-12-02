# AWS Data Lake Portfolio

A hands-on data engineering project that demonstrates an S3 data lake with AWS Glue, PySpark, the Glue Data Catalog, and Amazon Athena. It includes a synthetic CSV generator, a reusable transformation function, Terraform infrastructure definitions, and a local PySpark test.

> **Deployment status:** The Terraform configuration and local workflow have been corrected, but an end-to-end deployment has not been verified in an AWS account. Validate the plan and review AWS costs before applying it.

## Architecture

![Conceptual AWS data lake architecture](docs/AWS%20Data%20Lake%20Portfolio%20Architecture.png)

The diagram is conceptual. This repository implements the generated-CSV-to-S3-to-Glue-to-Parquet path. Other data sources shown are potential extensions, not implemented integrations.

Terraform provisions the S3 bucket with versioning, server-side encryption, and public-access blocking, along with Glue databases, crawlers, a Glue job and role, and an Athena workgroup.

```text
Generate sample CSV
        |
        v
Amazon S3: raw/
        |
        v
AWS Glue PySpark job
  - Drop rows missing required fields
  - Parse timestamps and cast amounts
  - Derive dt date partition
  - Keep the latest event for each ID
        |
        v
Amazon S3: curated/ (Parquet, partitioned by dt)
        |
        v
Glue crawler -> Glue Data Catalog -> Amazon Athena
```

## Project contents

```text
.
├── docs/                 # Architecture diagram
├── glue_jobs/            # Glue PySpark transformation job
├── scripts/              # Synthetic sample-data generator
├── terraform/            # AWS infrastructure definitions
├── tests/                # Local transformation tests
├── data/                 # Generated sample CSV (not committed)
├── Makefile
└── requirements.txt
```

## Prerequisites

For the local workflow:

- Python and `pip`
- A Java runtime supported by the installed PySpark version

For the AWS workflow:

- An AWS account and AWS CLI
- Terraform 1.5 or later
- AWS credentials configured locally, for example with `aws configure`
- Permission to create S3, AWS Glue, IAM, and Athena resources

Check that the AWS CLI is using the intended account before creating resources:

```powershell
aws sts get-caller-identity
```

AWS resources can incur charges. Use a development account, review the Terraform plan, and destroy resources when finished.

## Run locally

From the repository root, create and activate a virtual environment:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

Install dependencies, generate the sample CSV, and run tests:

```powershell
python -m pip install -r requirements.txt
python .\scripts\generate_sample_data.py
python -m pytest .\tests\ -v
```

The generator writes 1,000 synthetic rows to `data/sample.csv`. The tests exercise `clean_data` locally; they do not deploy infrastructure or run an AWS Glue job. If GNU Make is installed, `make test` runs the same test suite.

## Validate and provision the infrastructure

Run these commands from the repository root in PowerShell. Formatting, initialization, validation, and planning happen before apply so you can catch configuration problems and inspect the planned resources.

```powershell
Set-Location .\terraform
terraform fmt -recursive
terraform init
terraform validate
terraform plan -out=tfplan
terraform apply tfplan
```

You can also run the equivalent Make targets (`make fmt`, `make init`, `make validate`, `make plan`, and `make apply`) if GNU Make is installed. `make apply` and `make destroy` ask Terraform for confirmation; they do not automatically approve changes.

After a successful apply, save the resource names from Terraform outputs for the following steps:

```powershell
$Bucket = terraform output -raw raw_bucket_name
$GlueJob = terraform output -raw glue_job_name
$CuratedDatabase = terraform output -raw curated_database
$AthenaWorkgroup = terraform output -raw athena_workgroup
Set-Location ..
```

To use a non-default AWS profile or region, configure it in your AWS CLI profile or pass the appropriate `--profile` and `--region` options to the AWS CLI commands.

## Upload data and run the Glue job

Upload the Glue script and sample CSV to the S3 bucket created by Terraform:

```powershell
python .\scripts\generate_sample_data.py
aws s3 cp .\glue_jobs\raw_to_curated.py "s3://$Bucket/scripts/raw_to_curated.py"
aws s3 cp .\data\sample.csv "s3://$Bucket/raw/sample.csv"
```

Alternatively, run `make upload` from the repository root after applying Terraform. It generates the sample CSV and uploads both the job script and CSV.

Start the Glue job and capture its run ID:

```powershell
$JobRunId = aws glue start-job-run `
    --job-name $GlueJob `
    --query JobRunId `
    --output text

Write-Output "Started Glue job run: $JobRunId"
```

Check the run status:

```powershell
aws glue get-job-run `
    --job-name $GlueJob `
    --run-id $JobRunId `
    --query "JobRun.JobRunState" `
    --output text
```

The job writes Parquet data under the bucket's `curated/` prefix, partitioned by `dt`. If the job fails, inspect the run details and the associated CloudWatch logs in the AWS console.

## Catalog the curated data and query it

The default Terraform project/environment values create a crawler named `de-portfolio-dev-curated-crawler`. If you changed those Terraform variables, use the corresponding crawler name shown in the AWS Glue console.

Start the curated-data crawler:

```powershell
aws glue start-crawler --name de-portfolio-dev-curated-crawler
```

Wait for the crawler to finish in the AWS Glue console, then open the Athena console. Select the workgroup printed by:

```powershell
Write-Output "Database: $CuratedDatabase"
Write-Output "Workgroup: $AthenaWorkgroup"
```

In the Athena query editor, select the curated database and run `SHOW TABLES;` to find the table created by the crawler. Then query it:

```sql
SELECT *
FROM "<crawler_table_name>"
LIMIT 10;
```

Athena requires an S3 location for query results. The Terraform workgroup is configured to use the bucket's `athena-results/` prefix.

## Remove AWS resources

Terraform configures the bucket with `force_destroy = true`. Destroying the stack can permanently delete objects in that bucket, including uploaded source data and query results. First make sure you no longer need anything stored there.

```powershell
Set-Location .\terraform
terraform destroy
```

Review the destroy plan and confirm only when you intend to remove the resources.

## Behavior and scope

- Rows with missing required fields, invalid timestamps, or amounts that cannot be cast to numbers are removed.
- Duplicate IDs retain the row with the latest event timestamp. Equal timestamps are resolved using the remaining columns for a repeatable result.
- The Glue job uses overwrite mode for the curated output path; each run replaces the existing curated output.
- The local test validates the transformation function, not the AWS deployment or Glue runtime.

The current example is intentionally small. Potential extensions include CI checks, a schema contract, example Athena queries, and automated deployment of the Glue script.
