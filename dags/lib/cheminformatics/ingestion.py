"""S3 ingestion utilities for the cheminformatics pipeline."""

from __future__ import annotations

import io
import logging
import os
import tempfile
from typing import Iterable

import pandas as pd
from airflow.exceptions import AirflowException

from .generation import generate_molecules
from .properties import calculate_properties
from .clustering import cluster_molecules
from .notifications import notify_dataset_success, notify_dataset_failure

from .constants import (
    BRONZE_BUCKET,
    SILVER_BUCKET,
    S3_CONN_ID,
    INPUT_PREFIX,
    OUTPUT_PREFIX,
    SCAFFOLDS_SUFFIX,
    R_GROUPS_SUFFIX,
)

from .quality import (
    validate_input_files,
    validate_generated_molecules,
    validate_properties,
    validate_clustered_molecules,
)

from ..utils.s3 import download_object, upload_bytes


def build_scaffolds_key(dataset_id: str) -> str:
    return f"{INPUT_PREFIX}{dataset_id}{SCAFFOLDS_SUFFIX}"


def build_r_groups_key(dataset_id: str) -> str:
    return f"{INPUT_PREFIX}{dataset_id}{R_GROUPS_SUFFIX}"


def build_output_key(dataset_id: str, filename: str) -> str:
    return f"{OUTPUT_PREFIX}{dataset_id}/{filename}"


def read_csv_from_s3(s3_key: str, bucket: str = BRONZE_BUCKET) -> pd.DataFrame:
    logging.info("Reading file from s3://%s/%s", bucket, s3_key)

    raw_bytes = download_object(
        s3_key,
        bucket,
        S3_CONN_ID,
    )

    return pd.read_csv(io.BytesIO(raw_bytes))


def upload_dataframe_to_s3(
    df: pd.DataFrame,
    s3_key: str,
    bucket: str = SILVER_BUCKET,
    replace: bool = True,
) -> str:
    logging.info("Uploading dataframe to s3://%s/%s", bucket, s3_key)

    csv_buffer = io.StringIO()
    df.to_csv(csv_buffer, index=False)

    upload_bytes(
        csv_buffer.getvalue().encode("utf-8"),
        s3_key,
        bucket,
        S3_CONN_ID,
        replace=replace,
    )

    return s3_key


def read_dataset_files(dataset_id: str) -> tuple[pd.DataFrame, pd.DataFrame]:
    scaffolds_key = build_scaffolds_key(dataset_id)
    r_groups_key = build_r_groups_key(dataset_id)

    scaffolds_df = read_csv_from_s3(scaffolds_key, BRONZE_BUCKET)
    r_groups_df = read_csv_from_s3(r_groups_key, BRONZE_BUCKET)

    return scaffolds_df, r_groups_df


def save_molecules(dataset_id: str, df: pd.DataFrame) -> str:
    output_key = build_output_key(dataset_id, "molecules.csv")
    return upload_dataframe_to_s3(df, output_key, SILVER_BUCKET, replace=True)


def save_properties(dataset_id: str, df: pd.DataFrame) -> str:
    output_key = build_output_key(dataset_id, "properties.csv")
    return upload_dataframe_to_s3(df, output_key, SILVER_BUCKET, replace=True)


def save_clustered_molecules(dataset_id: str, df: pd.DataFrame) -> str:
    output_key = build_output_key(dataset_id, "clustered_molecules.csv")
    return upload_dataframe_to_s3(df, output_key, SILVER_BUCKET, replace=True)


def extract_dataset_id_from_key(s3_key: str, suffix: str) -> str:
    filename = os.path.basename(s3_key)

    if not filename.endswith(suffix):
        raise AirflowException(f"Invalid key for suffix {suffix}: {s3_key}")

    return filename.replace(suffix, "")


def find_matching_dataset_ids(keys: Iterable[str]) -> list[str]:
    scaffold_ids = set()
    r_group_ids = set()

    for key in keys:
        filename = os.path.basename(key)

        if filename.endswith(SCAFFOLDS_SUFFIX):
            scaffold_ids.add(filename.replace(SCAFFOLDS_SUFFIX, ""))

        elif filename.endswith(R_GROUPS_SUFFIX):
            r_group_ids.add(filename.replace(R_GROUPS_SUFFIX, ""))

    matched_ids = sorted(scaffold_ids.intersection(r_group_ids))

    logging.info("Found %s complete dataset pair(s): %s", len(matched_ids), matched_ids)

    return matched_ids


def list_input_keys() -> list[str]:
    """
    Lists files from the bronze bucket input prefix.

    This function uses Airflow's S3Hook directly because the existing project utils
    usually provide download/upload helpers but not listing helpers.
    """
    from airflow.providers.amazon.aws.hooks.s3 import S3Hook

    s3_hook = S3Hook(aws_conn_id=S3_CONN_ID)

    keys = s3_hook.list_keys(
        bucket_name=BRONZE_BUCKET,
        prefix=INPUT_PREFIX,
    )

    return keys or []


def list_available_dataset_ids() -> list[str]:
    keys = list_input_keys()
    return find_matching_dataset_ids(keys)


def output_exists(dataset_id: str, filename: str) -> bool:
    from airflow.providers.amazon.aws.hooks.s3 import S3Hook

    s3_hook = S3Hook(aws_conn_id=S3_CONN_ID)
    output_key = build_output_key(dataset_id, filename)

    return s3_hook.check_for_key(
        key=output_key,
        bucket_name=SILVER_BUCKET,
    )


def should_process_dataset(dataset_id: str, overwrite: bool) -> bool:
    if overwrite:
        return True

    required_outputs = [
        "molecules.csv",
        "properties.csv",
        "clustered_molecules.csv",
    ]

    already_done = all(
        output_exists(dataset_id, filename)
        for filename in required_outputs
    )

    return not already_done


def get_dataset_ids_to_process(dataset_id: str | None, overwrite: bool) -> list[str]:
    """
    Used by the DAG.

    Step 1:
    If dataset_id is provided, process only that dataset.

    Step 2:
    If dataset_id is empty, scan S3 and process all complete pairs.
    """
    if dataset_id:
        dataset_ids = [dataset_id]
    else:
        dataset_ids = list_available_dataset_ids()

    dataset_ids = [
        current_id
        for current_id in dataset_ids
        if should_process_dataset(current_id, overwrite)
    ]

    if not dataset_ids:
        raise AirflowException("No datasets to process.")

    return dataset_ids


def resolve_datasets(**context):
    params = context['params']

    return get_dataset_ids_to_process(
        dataset_id=params.get('dataset_id'),
        overwrite=params.get('overwrite', False),
    )


def process_dataset(dataset_id):
    try:
        scaffolds_df, r_groups_df = read_dataset_files(dataset_id)
        validate_input_files(scaffolds_df, r_groups_df)

        molecules_df = generate_molecules(scaffolds_df, r_groups_df)
        validate_generated_molecules(molecules_df)
        save_molecules(dataset_id, molecules_df)

        properties_df = calculate_properties(molecules_df)
        validate_properties(properties_df)
        save_properties(dataset_id, properties_df)

        clustered_df = cluster_molecules(properties_df)
        validate_clustered_molecules(clustered_df)
        save_clustered_molecules(dataset_id, clustered_df)

        notify_dataset_success(dataset_id)

        return dataset_id

    except Exception as error:
        notify_dataset_failure(dataset_id, str(error))
        raise