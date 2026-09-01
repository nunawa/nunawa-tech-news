from mypy_boto3_s3 import S3Client


class R2Storage:
    def __init__(self, client: S3Client, *, bucket: str) -> None:
        self._client = client
        self._bucket = bucket

    def upload(self, key: str, data: str) -> None:
        self._client.put_object(
            Bucket=self._bucket,
            Key=key,
            Body=data.encode("utf-8"),
            ContentType="application/json",
        )

    def copy(self, src: str, dst: str) -> None:
        self._client.copy_object(
            Bucket=self._bucket,
            Key=dst,
            CopySource={"Bucket": self._bucket, "Key": src},
        )
