.PHONY: init plan apply destroy test fmt validate sample upload clean

init:
	cd terraform && terraform init

plan:
	cd terraform && terraform plan

apply:
	cd terraform && terraform apply

destroy:
	cd terraform && terraform destroy

fmt:
	terraform fmt -recursive terraform

validate:
	cd terraform && terraform validate

test:
	python -m pytest tests/ -v

sample:
	python scripts/generate_sample_data.py

upload: sample
	python scripts/upload_to_s3.py

clean:
	python -c "from pathlib import Path; path = Path('data/sample.csv'); path.exists() and path.unlink()"
