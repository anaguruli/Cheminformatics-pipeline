"""Cheminformatics pipeline configuration."""

# Airflow connections
S3_CONN_ID = 'aws_s3'
DWH_CONN_ID = 'dwh_connection'

# Object storage
BRONZE_BUCKET = 'bronze'
SILVER_BUCKET = 'silver'

# S3 paths
INPUT_PREFIX = 'cheminformatics/input/'
OUTPUT_PREFIX = 'cheminformatics/output/'

SCAFFOLDS_SUFFIX = '_scaffolds.csv'
R_GROUPS_SUFFIX = '_r_groups.csv'

MOLECULES_FILE = 'molecules.csv'
PROPERTIES_FILE = 'properties.csv'
CLUSTERED_MOLECULES_FILE = 'clustered_molecules.csv'

# CSV format
SMILES_COLUMN = 'smiles'

# Clustering
DEFAULT_N_CLUSTERS = 5
KMEANS_RANDOM_STATE = 42

# MS Teams
TEAMS_WEBHOOK_VARIABLE = 'cheminformatics_teams_webhook_url'

# Soda data-quality checks
SILVER_DATA_SOURCE = 'cheminformatics_silver'
SILVER_CHECKS_FILE = 'cheminformatics/checks_silver.yml'
