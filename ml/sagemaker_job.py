"""Launch ml/train.py-equivalent training as a SageMaker job (SATURDAY USE; needs AWS credentials; not run in dev).

    uv pip install sagemaker
    uv run python -m ml.sagemaker_job --bucket <paala-bucket> --role <sagemaker-execution-role-arn>

Steps: build nights.parquet locally (ml.nights.load_all), upload to s3://<bucket>/training/nights.parquet, stage the
ml sources, run an sklearn-framework training job on ml.m5.large (max 30 min), model.tar.gz lands under
s3://<bucket>/training/output/. Unpack model.json from it into ml/export/ (or S3 model/model.json).
"""
import argparse
import shutil
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC = ["__init__.py", "features.py", "labels.py", "train.py", "export.py", "sagemaker_entry.py"]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--bucket", required=True)
    ap.add_argument("--role", required=True)
    ap.add_argument("--region", default="ap-southeast-2")
    a = ap.parse_args()
    import boto3
    from sagemaker.sklearn.estimator import SKLearn
    from sagemaker.session import Session
    from ml.nights import load_all

    stage = Path(tempfile.mkdtemp())
    (stage / "ml").mkdir()
    for f in SRC:
        shutil.copy(ROOT / "ml" / f, stage / "ml" / f)
    shutil.copy(ROOT / "ml" / "sagemaker_entry.py", stage / "sagemaker_entry.py")
    (stage / "requirements.txt").write_text("pyarrow\n")
    nights = stage / "nights.parquet"
    load_all().to_parquet(nights)
    sess = Session(boto_session=boto3.Session(region_name=a.region), default_bucket=a.bucket)
    uri = sess.upload_data(str(nights), bucket=a.bucket, key_prefix="training")
    nights.unlink()
    est = SKLearn(entry_point="sagemaker_entry.py", source_dir=str(stage), framework_version="1.2-1",
                  py_version="py3", role=a.role, instance_type="ml.m5.large", instance_count=1,
                  max_run=30 * 60, output_path=f"s3://{a.bucket}/training/output", sagemaker_session=sess)
    est.fit({"train": uri.rsplit("/", 1)[0]})
    print("model:", est.model_data)


if __name__ == "__main__":
    main()
