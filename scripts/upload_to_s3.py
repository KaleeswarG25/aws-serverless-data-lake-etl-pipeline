"""Upload the Glue job and generated sample CSV to the Terraform S3 bucket."""
import subprocess
from pathlib import Path


ROOT = Path(__file__).resolve().parent.parent


def main():
    bucket_name = subprocess.run(
        [
            "terraform",
            "-chdir=terraform",
            "output",
            "-raw",
            "raw_bucket_name",
        ],
        cwd=ROOT,
        check=True,
        capture_output=True,
        text=True,
    ).stdout.strip()

    uploads = [
        (ROOT / "glue_jobs" / "raw_to_curated.py", "scripts/raw_to_curated.py"),
        (ROOT / "data" / "sample.csv", "raw/sample.csv"),
    ]

    for local_path, object_key in uploads:
        subprocess.run(
            [
                "aws",
                "s3",
                "cp",
                str(local_path),
                f"s3://{bucket_name}/{object_key}",
            ],
            cwd=ROOT,
            check=True,
        )


if __name__ == "__main__":
    main()
