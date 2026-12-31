# Deployment guide

## Local Compose

Use the root README to prepare models and replay data first. Run `docker compose config --quiet` to validate without printing secrets. The API and worker share a multi-stage image. Models and replay files are mounted read-only. PostgreSQL and Kafka use named volumes. The storage initialization container exits successfully after assigning the broker volume to its service UID. Redis is a disposable cache.

```bash
docker compose build api
docker compose up -d --no-build
docker compose ps
docker compose exec -T api python -m scripts.seed
python tests/live.py http://127.0.0.1:3000
docker compose logs --tail 40 worker
```

Wait for API health before seeding. The live test creates demo transactions. Stop with `docker compose down` to preserve volumes. Avoid deleting volumes containing records you need. To replace a model, stage a complete bundle, take a backup, stop API and worker, switch the artifact directory, regenerate the matching replay pool in demo mode and recreate both services. Keep the old bundle for rollback. Historical predictions retain their original version and scores.

In this Cloud workspace the Compose API uses host port 8300 and the preview uses port 3000. Use `HTTP_PORT=8300 docker compose up -d --no-build` to resume the prepared containers. If the preview process needs a manual start, run `.venv/bin/python -m scripts.preview` from the root. The Cloud image build required a temporary BuildKit certificate secret for its HTTPS proxy. The adjustment is local in `.local/cloud-build.sh`. Ordinary Docker installations use the standard Dockerfile.

## AWS EC2 and S3

This is an operator runbook. No AWS account was connected or infrastructure provisioned. Running these commands in an AWS account may incur charges.

1. Choose a private, versioned S3 bucket with Block Public Access enabled and encryption. Grant the publishing identity PutObject only on the release prefix. Use a separate EC2 role with GetObject for that prefix and ListBucket restricted to the prefix. Keep the data and secrets outside the release.
2. On the trusted training host install AWS CLI v2 and authenticate using a short-lived session. Run the commands below, substituting your bucket. The helper copies only model bundles and metrics. Use immutable release names. Record a signed manifest through an independent trusted release channel before loading serialized models.

```bash
export BUCKET=your-private-bucket
export VERSION=$(python -c "import json;print(json.load(open('artifacts/metrics.json'))['version'])")
bash scripts/aws_artifacts.sh upload
```

3. Use a private x86-64 Ubuntu EC2 instance with Docker Engine, Compose v2, Python 3.12, AWS CLI v2, an encrypted EBS volume, and an instance profile. Start with 4 vCPUs, 16 GiB RAM and 40 GiB disk for the demo. Allow outbound package and S3 access. Use SSM Session Manager and no public inbound ports. Copy the reviewed repository into a new release directory.
4. Retrieve the trusted release using its version. Verify the external manifest before loading. For a restricted installation generate a fresh .env, set DEMO_MODE=false before startup and use a separate database. The API accepts precomputed card features. Do not seed. For an isolated demonstration only, leave demo enabled and prepare the corresponding samples from the approved dataset on the instance following the README.

```bash
export BUCKET=your-private-bucket
export VERSION=d962ef193686
bash scripts/aws_artifacts.sh download
python3 scripts/configure.py
# Review .env and set DEMO_MODE for the intended private installation.
docker compose build api
docker compose up -d --no-build
curl --fail http://127.0.0.1:3000/api/v1/health
```

5. On the operator workstation, use the Session Manager plugin with the authenticated AWS CLI. Forward only the UI port and visit http://127.0.0.1:3000.

```bash
aws ssm start-session --target "$INSTANCE_ID" --document-name AWS-StartPortForwardingSession --parameters '{"portNumber":["3000"],"localPortNumber":["3000"]}'
```

For a shared service, replace the development credentials with managed secrets, use TLS termination and identity controls, and move the database, broker and cache to appropriately secured managed infrastructure. Back up PostgreSQL and test restore and rollback. Restrict MLflow to trusted operators. Stop or terminate unused infrastructure after preserving required data according to your retention policy.
