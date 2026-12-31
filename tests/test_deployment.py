"""Offline checks of the EC2 transfer helper. No requests to AWS."""

import json
import os
import subprocess
from pathlib import Path


def test_s3_command(tmp_path):
    version = json.loads(Path("artifacts/metrics.json").read_text())["version"]
    fake = tmp_path / "aws"
    fake.write_text('#!/bin/sh\nprintf "%s\\n" "$@"\n')
    fake.chmod(0o700)
    env = {
        **os.environ,
        "PATH": f"{tmp_path}:" + os.environ["PATH"],
        "VERSION": version,
        "BUCKET": "test-bucket",
    }
    args = ["bash", "scripts/aws_artifacts.sh", "upload"]
    output = subprocess.check_output(args, text=True, env=env)
    assert f"s3://test-bucket/fraudguard/{version}/" in output
    assert "AES256" in output and "metrics.json" in output
    assert subprocess.run(args, env={**env, "VERSION": "invalid"}).returncode == 2
