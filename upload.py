import argparse
from pathlib import Path
import boto3
from botocore.exceptions import ClientError
from types_boto3_s3 import S3Client


def get_metadata() -> str:
    shared_readme_content = f"""# Directory Profile: test
    
    ### Storage Provenance
    - **Target Directory S3 Path:** `s3://test/`
    - **Operational Tag:** Vehicle test
    - **Total Files Tracked:** test
    
    ### Included Files
    files
    
    ### Structural Records & Notes
    This file serves as the centralized metadata record for all assets uploaded from the `test_name` directory."""

    return shared_readme_content

def check_object_exists(s3_client:S3Client, bucket_name:str, key:str):
    """Helper function to check if an object already exists in S3."""
    try:
        s3_client.head_object(Bucket=bucket_name, Key=key)
        return True
    except ClientError as e:
        error_code = e.response.get("Error", {}).get("Code")
        if error_code in ("404", "NoSuchKey", "Not Found"):
            return False
        # If it's another error (like permissions), raise it or handle accordingly
        raise e


def upload_directory_with_shared_metadata(
    dir_path:str, bucket_name:str, base_directory:str, vehicle_tag:str, endpoint:str, username:str, password:str, force_overwrite:bool=False
):
    # Initialize the S3 client using provided credentials
    session = boto3.Session(
        aws_access_key_id=username,
        aws_secret_access_key=password,
        region_name="us-east-1",
    )
    s3_client = session.client("s3", endpoint_url=endpoint)

    source_dir = Path(dir_path)
    if not source_dir.exists() or not source_dir.is_dir():
        print(f"Error: Directory '{dir_path}' does not exist or is not a directory.")
        return

    # Define the single shared metadata S3 path inside the bucket prefix
    shared_readme_key = f"{base_directory}/Metadata.md"

    # Collect files to upload
    files = [f for f in source_dir.rglob("*") if f.is_file()]

    if not files:
        print(f"Warning: No files were found inside directory '{dir_path}'.")
        return

    print(f"Found {len(files)} file(s) to process under '{dir_path}/'.")

    # 1. Check/Upload the single shared Metadata.md file
    try:
        if not force_overwrite and check_object_exists(s3_client, bucket_name, shared_readme_key):
            print(f"Skipped - already exists: {shared_readme_key}")
        else:            
            s3_client.put_object(
                Bucket=bucket_name,
                Key=shared_readme_key,
                Body=get_metadata().encode("utf-8"),
                ContentType="text/markdown",
                Tagging=f"vehicle={vehicle_tag}",
            )
            print(f"Successfully uploaded shared metadata file: {shared_readme_key}")
    except ClientError as e:
        print(f"AWS Error while handling shared metadata: {e}")
        return

    # 2. Iterate and process each file
    for file_path in files:
        relative_path = file_path.relative_to(source_dir)
        object_name = f"{base_directory}/{relative_path}"

        try:
            # Check if file already exists in S3
            if check_object_exists(s3_client, bucket_name, object_name):
                print(f"Skipped - already exists: {object_name}")
                continue

            with open(file_path, "rb") as file_data:
                content_type = (
                    "application/pdf"
                    if file_path.suffix.lower() == ".pdf"
                    else "text/plain"
                )

                s3_client.put_object(
                    Bucket=bucket_name,
                    Key=object_name,
                    Body=file_data,
                    ContentType=content_type,
                    Tagging=f"vehicle={vehicle_tag}",
                    Metadata={
                        # "vehicle": str(vehicle_tag),
                        "linked-metadata-key": shared_readme_key,
                    },
                )
            print(
                f"Successfully uploaded '{object_name}' (linked to {shared_readme_key})."
            )

        except ClientError as e:
            print(f"AWS Error while processing {file_path.name}: {e}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Upload directory contents to S3/MinIO with a shared central metadata file avoiding overwrites."
    )
    parser.add_argument(
        "--dir",
        required=True,
        help="Path to the directory containing files to upload (e.g., data)",
    )
    parser.add_argument(
        "--bucket", required=True, help="Target S3 bucket name"
    )
    parser.add_argument(
        "--prefix",
        required=True,
        help="Destination directory/prefix in the bucket",
    )
    parser.add_argument(
        "--vehicle", required=True, help="Vehicle tag value (e.g., 102)"
    )
    parser.add_argument(
        "--url",
        default="http://localhost:9000",
        help="S3 endpoint URL (default: http://localhost:9000)",
    )
    parser.add_argument(
        "--username",
        default="user",
        help="AWS Access Key ID / Username (default: user)",
    )
    parser.add_argument(
        "--password",
        default="password1234",
        help="AWS Secret Access Key / Password",
    )
    parser.add_argument(
        "--force",
        type=bool,
        default=False,
        help="force overwrite if file exists",
    )

    args = parser.parse_args()

    upload_directory_with_shared_metadata(
        dir_path=args.dir,
        bucket_name=args.bucket,
        base_directory=args.prefix,
        vehicle_tag=args.vehicle,
        endpoint=args.url,
        username=args.username,
        password=args.password,
        force_overwrite=args.force,
    )