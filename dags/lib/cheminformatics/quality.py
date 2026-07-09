"""Data quality checks for the cheminformatics pipeline."""

from __future__ import annotations

import logging

import pandas as pd
from rdkit import Chem

from .constants import SMILES_COLUMN


def check_not_empty(df: pd.DataFrame, dataset_name: str) -> None:
    if df.empty:
        raise ValueError(f"{dataset_name} dataframe is empty.")


def check_smiles_column(df: pd.DataFrame, dataset_name: str) -> None:
    if SMILES_COLUMN not in df.columns:
        raise ValueError(f"{dataset_name} must contain '{SMILES_COLUMN}' column.")


def check_no_missing_smiles(df: pd.DataFrame, dataset_name: str) -> None:
    if df[SMILES_COLUMN].isna().any():
        raise ValueError(f"{dataset_name} contains missing SMILES values.")


def check_no_duplicate_smiles(df: pd.DataFrame, dataset_name: str) -> None:
    duplicate_count = df[SMILES_COLUMN].duplicated().sum()

    if duplicate_count > 0:
        raise ValueError(
            f"{dataset_name} contains {duplicate_count} duplicate SMILES values."
        )


def check_valid_smiles(df: pd.DataFrame, dataset_name: str) -> None:
    invalid_smiles = []

    for smiles in df[SMILES_COLUMN].dropna():
        clean_smiles = str(smiles).replace("*0", "C").replace("*", "C")
        mol = Chem.MolFromSmiles(clean_smiles)

        if mol is None:
            invalid_smiles.append(smiles)

    if invalid_smiles:
        raise ValueError(
            f"{dataset_name} contains invalid SMILES values: {invalid_smiles[:10]}"
        )


def check_required_property_columns(df: pd.DataFrame) -> None:
    required_columns = [
        "molecular_weight",
        "logp",
        "hba",
        "hbd",
        "tpsa",
        "rotatable_bonds",
        "heavy_atoms",
        "rings",
    ]

    missing_columns = [
        column for column in required_columns
        if column not in df.columns
    ]

    if missing_columns:
        raise ValueError(f"Properties dataframe is missing columns: {missing_columns}")


def check_required_cluster_columns(df: pd.DataFrame) -> None:
    if "cluster" not in df.columns:
        raise ValueError("Clustered dataframe is missing 'cluster' column.")


def check_positive_molecular_weight(df: pd.DataFrame) -> None:
    if (df["molecular_weight"] <= 0).any():
        raise ValueError("Some molecules have non-positive molecular weight.")


def validate_input_files(
    scaffolds_df: pd.DataFrame,
    r_groups_df: pd.DataFrame,
) -> None:
    check_not_empty(scaffolds_df, "Scaffolds")
    check_not_empty(r_groups_df, "R-groups")

    check_smiles_column(scaffolds_df, "Scaffolds")
    check_smiles_column(r_groups_df, "R-groups")

    check_no_missing_smiles(scaffolds_df, "Scaffolds")
    check_no_missing_smiles(r_groups_df, "R-groups")

    check_valid_smiles(scaffolds_df, "Scaffolds")
    check_valid_smiles(r_groups_df, "R-groups")

    logging.info("Input file quality checks passed.")


def validate_generated_molecules(molecules_df: pd.DataFrame) -> None:
    check_not_empty(molecules_df, "Generated molecules")
    check_smiles_column(molecules_df, "Generated molecules")
    check_no_missing_smiles(molecules_df, "Generated molecules")
    check_no_duplicate_smiles(molecules_df, "Generated molecules")
    check_valid_smiles(molecules_df, "Generated molecules")

    logging.info("Generated molecule quality checks passed.")


def validate_properties(properties_df: pd.DataFrame) -> None:
    check_not_empty(properties_df, "Properties")
    check_smiles_column(properties_df, "Properties")
    check_required_property_columns(properties_df)
    check_positive_molecular_weight(properties_df)

    logging.info("Property quality checks passed.")


def validate_clustered_molecules(clustered_df: pd.DataFrame) -> None:
    check_not_empty(clustered_df, "Clustered molecules")
    check_smiles_column(clustered_df, "Clustered molecules")
    check_required_property_columns(clustered_df)
    check_required_cluster_columns(clustered_df)

    if clustered_df["cluster"].isna().any():
        raise ValueError("Clustered dataframe contains missing cluster values.")

    logging.info("Clustering quality checks passed.")
