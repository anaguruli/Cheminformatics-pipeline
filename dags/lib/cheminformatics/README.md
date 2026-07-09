# Cheminformatics Pipeline with Apache Airflow

## Overview

This project implements an end-to-end **Cheminformatics pipeline** using **Apache Airflow**.

Scientists upload two CSV files into an S3 bucket during the week:

- `<dataset_id>_scaffolds.csv`
- `<dataset_id>_r_groups.csv`

Each file contains a single column named `smiles`.

The pipeline automatically processes every dataset by:

1. Reading scaffold and R-group files from S3.
2. Generating molecules by attaching R-groups to scaffolds.
3. Calculating molecular descriptors using RDKit.
4. Clustering molecules using K-Means.
5. Performing data quality validation.
6. Saving processed datasets back to S3.
7. Sending notifications to Microsoft Teams.

---

# Project Structure

```
dags/
│
├── cheminformatics_pipeline_dag.py
│
└── lib/
    └── cheminformatics/
        ├── __init__.py
        ├── constants.py
        ├── ingestion.py
        ├── generation.py
        ├── properties.py
        ├── clustering.py
        ├── quality.py
        └── notifications.py
```

---

# Pipeline Workflow

```
S3 Input
      │
      ▼
Resolve datasets
      │
      ▼
Read scaffold and R-group files
      │
      ▼
Input Quality Checks
      │
      ▼
Generate Molecules
      │
      ▼
Generated Molecule Quality Checks
      │
      ▼
Calculate Molecular Properties
      │
      ▼
Property Quality Checks
      │
      ▼
Cluster Molecules (K-Means)
      │
      ▼
Cluster Quality Checks
      │
      ▼
Upload Results to S3
      │
      ▼
Microsoft Teams Notification
```

---

# Pipeline Modules

## ingestion.py

Responsible for all interactions with S3.

Functions include:

- locating datasets
- reading scaffold files
- reading R-group files
- uploading generated datasets
- checking whether outputs already exist
- supporting overwrite mode

---

## generation.py

Generates molecules from scaffold and R-group combinations.

Each scaffold is combined with every available R-group.

Example:

```
Scaffold:

CCC*

R-group:

*0OH

Generated:

CCCOH
```

Generated molecules are validated and converted into canonical SMILES using RDKit.

---

## properties.py

Calculates molecular descriptors for every generated molecule.

Calculated descriptors include:

- Molecular Weight
- LogP
- Hydrogen Bond Acceptors (HBA)
- Hydrogen Bond Donors (HBD)
- Topological Polar Surface Area (TPSA)
- Rotatable Bonds
- Heavy Atom Count
- Ring Count
- Lipinski Rule of Five

---

## clustering.py

Clusters molecules using **K-Means**.

Before clustering:

- numerical descriptors are standardized using StandardScaler

Features used:

- Molecular Weight
- LogP
- HBA
- HBD
- TPSA
- Rotatable Bonds
- Heavy Atoms
- Ring Count

Each molecule receives a cluster label.

---

## quality.py

Performs data validation during every stage of the pipeline.

Checks include:

### Input validation

- dataframe is not empty
- SMILES column exists
- no missing SMILES
- valid SMILES

### Generated molecules

- duplicate SMILES
- valid molecules
- missing values

### Property validation

- required descriptor columns exist
- molecular weights are positive

### Cluster validation

- cluster column exists
- every molecule belongs to a cluster

Any failed validation raises an exception and stops the pipeline.

---

## notifications.py

Sends notifications to Microsoft Teams.

Notifications are generated for:

- successful dataset processing
- failed dataset processing
- quality check failures

The existing project-wide Teams webhook utility is reused.

---

# Airflow DAG

The pipeline is orchestrated by

```
cheminformatics_pipeline_dag.py
```

The DAG supports both manual and scheduled execution.

## Manual execution

Parameters:

```json
{
    "dataset_id": "experiment01",
    "overwrite": false
}
```

Only the specified dataset is processed.

---

## Weekly execution

Schedule:

```
@weekly
```

The DAG automatically scans S3 for all matching scaffold/R-group pairs.

Only datasets that have not already been processed are executed unless:

```
overwrite = true
```

---

# Input Format

Scaffold file:

```csv
smiles
CCC*
CCN*
```

R-group file:

```csv
smiles
*0O
*0Cl
*0CC
```

---

# Output Files

The following datasets are produced:

```
molecules.csv
properties.csv
clustered_molecules.csv
```

Example structure:

```
silver/
└── cheminformatics/
    └── output/
        └── experiment01/
            ├── molecules.csv
            ├── properties.csv
            └── clustered_molecules.csv
```

---

# Technologies Used

- Apache Airflow
- Python
- Pandas
- RDKit
- Scikit-learn
- Amazon S3
- Microsoft Teams Webhooks

---

# Features Implemented

## Step 1

✔ Manual execution using dataset ID parameter.

---

## Step 2

✔ Weekly scheduled execution.

✔ Automatic discovery of new datasets.

✔ Overwrite parameter.

---

## Step 3

✔ Data quality validation.

✔ Microsoft Teams notifications.

---

# Future Improvements

The current implementation provides placeholders for future extensions such as:

- ChemProp property prediction
- Faerun visualization
- Additional molecular descriptors
- Alternative clustering algorithms