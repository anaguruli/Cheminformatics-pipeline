"""Molecular property calculation using RDKit."""

from __future__ import annotations

import logging

import pandas as pd
from rdkit import Chem
from rdkit.Chem import Crippen, Descriptors, Lipinski

from .constants import SMILES_COLUMN


def calculate_properties(df: pd.DataFrame) -> pd.DataFrame:
    """Calculate molecular descriptors for generated molecules."""

    if SMILES_COLUMN not in df.columns:
        raise ValueError(f"Column '{SMILES_COLUMN}' not found.")

    rows = []
    invalid_count = 0

    for _, row in df.iterrows():
        smiles = row[SMILES_COLUMN]
        mol = Chem.MolFromSmiles(smiles)

        if mol is None:
            invalid_count += 1
            logging.warning("Invalid SMILES skipped during property calculation: %s", smiles)
            continue

        molecule = row.to_dict()

        molecule.update(
            {
                "molecular_weight": Descriptors.MolWt(mol),
                "logp": Crippen.MolLogP(mol),
                "hba": Lipinski.NumHAcceptors(mol),
                "hbd": Lipinski.NumHDonors(mol),
                "tpsa": Descriptors.TPSA(mol),
                "rotatable_bonds": Lipinski.NumRotatableBonds(mol),
                "heavy_atoms": Lipinski.HeavyAtomCount(mol),
                "rings": Lipinski.RingCount(mol),
            }
        )

        molecule["lipinski_pass"] = (
            molecule["molecular_weight"] <= 500
            and molecule["logp"] <= 5
            and molecule["hba"] <= 10
            and molecule["hbd"] <= 5
        )

        rows.append(molecule)

    properties_df = pd.DataFrame(rows)

    if properties_df.empty:
        raise ValueError("No valid molecules available for property calculation.")

    logging.info(
        "Calculated molecular properties for %d molecules. Invalid skipped: %d",
        len(properties_df),
        invalid_count,
    )

    return properties_df
