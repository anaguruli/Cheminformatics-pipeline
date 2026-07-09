"""Molecule clustering using K-Means."""

from __future__ import annotations

import logging

import pandas as pd
from sklearn.cluster import KMeans
from sklearn.preprocessing import StandardScaler

from .constants import DEFAULT_N_CLUSTERS, KMEANS_RANDOM_STATE


FEATURE_COLUMNS = [
    "molecular_weight",
    "logp",
    "hba",
    "hbd",
    "tpsa",
    "rotatable_bonds",
    "heavy_atoms",
    "rings",
]


def cluster_molecules(df: pd.DataFrame) -> pd.DataFrame:
    """Cluster molecules based on calculated molecular properties."""

    missing_columns = [
        column for column in FEATURE_COLUMNS
        if column not in df.columns
    ]

    if missing_columns:
        raise ValueError(f"Missing columns for clustering: {missing_columns}")

    if df.empty:
        raise ValueError("Cannot cluster an empty dataframe.")

    clustered_df = df.copy()

    features = clustered_df[FEATURE_COLUMNS]

    scaler = StandardScaler()
    scaled_features = scaler.fit_transform(features)

    n_clusters = min(DEFAULT_N_CLUSTERS, len(clustered_df))

    model = KMeans(
        n_clusters=n_clusters,
        random_state=KMEANS_RANDOM_STATE,
        n_init="auto",
    )

    clustered_df["cluster"] = model.fit_predict(scaled_features)

    logging.info(
        "Clustered %d molecules into %d clusters.",
        len(clustered_df),
        n_clusters,
    )

    return clustered_df
