"""Molecule generation from scaffolds and R-groups."""

from __future__ import annotations

import logging

import pandas as pd
from rdkit import Chem

from .constants import SMILES_COLUMN


def clean_r_group(r_group_smiles: str) -> str:
    """
    Remove the R-group attachment marker.

    Example:
    *0O  -> O
    *0Cl -> Cl
    *0CC -> CC
    """
    return (
        str(r_group_smiles)
        .strip()
        .replace("*0", "")
        .replace("*", "")
    )


def attach_r_group(scaffold_smiles: str, r_group_smiles: str) -> str:
    """
    Attach one R-group to one scaffold.

    Example:
    scaffold: CCC*
    r_group:  *0O
    result:   CCCO
    """
    scaffold_smiles = str(scaffold_smiles).strip()
    cleaned_r_group = clean_r_group(r_group_smiles)

    return scaffold_smiles.replace("*", cleaned_r_group)


def canonicalize_smiles(smiles: str) -> str | None:
    """
    Convert generated SMILES to canonical RDKit SMILES.

    Returns None if the molecule is invalid.
    """
    mol = Chem.MolFromSmiles(smiles)

    if mol is None:
        return None

    return Chem.MolToSmiles(mol)


def generate_molecules(
    scaffolds_df: pd.DataFrame,
    r_groups_df: pd.DataFrame,
) -> pd.DataFrame:
    """
    Generate molecules by combining each scaffold with each R-group.

    Parameters
    ----------
    scaffolds_df:
        DataFrame with a 'smiles' column containing scaffold SMILES.
        Example: CCC*

    r_groups_df:
        DataFrame with a 'smiles' column containing R-group SMILES.
        Example: *0O

    Returns
    -------
    pd.DataFrame
        DataFrame with scaffold, r_group, and generated molecule SMILES.
    """

    if SMILES_COLUMN not in scaffolds_df.columns:
        raise ValueError(f"Scaffolds file must contain '{SMILES_COLUMN}' column.")

    if SMILES_COLUMN not in r_groups_df.columns:
        raise ValueError(f"R-groups file must contain '{SMILES_COLUMN}' column.")

    rows = []
    invalid_count = 0

    for scaffold in scaffolds_df[SMILES_COLUMN].dropna():
        for r_group in r_groups_df[SMILES_COLUMN].dropna():
            generated_smiles = attach_r_group(scaffold, r_group)
            canonical_smiles = canonicalize_smiles(generated_smiles)

            if canonical_smiles is None:
                invalid_count += 1
                logging.warning(
                    "Invalid generated molecule skipped: scaffold=%s, r_group=%s, generated=%s",
                    scaffold,
                    r_group,
                    generated_smiles,
                )
                continue

            rows.append(
                {
                    "scaffold": scaffold,
                    "r_group": r_group,
                    SMILES_COLUMN: canonical_smiles,
                }
            )

    molecules_df = pd.DataFrame(rows)

    if molecules_df.empty:
        raise ValueError("No valid molecules were generated.")

    molecules_df = molecules_df.drop_duplicates(subset=[SMILES_COLUMN]).reset_index(drop=True)

    logging.info(
        "Generated %d unique valid molecules. Invalid skipped: %d",
        len(molecules_df),
        invalid_count,
    )

    return molecules_df
