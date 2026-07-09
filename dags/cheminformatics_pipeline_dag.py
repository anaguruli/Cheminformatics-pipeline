from datetime import timedelta

from airflow.providers.standard.operators.empty import EmptyOperator
from airflow.providers.standard.operators.python import PythonOperator
from airflow.sdk import DAG, Param

from lib.cheminformatics.ingestion import (
    resolve_datasets,
    process_dataset,
)
from lib.utils.teams import send_teams_alert


with DAG(
    dag_id='cheminformatics_pipeline_dag',
    schedule='@weekly',
    start_date=None,
    catchup=False,
    tags=['cheminformatics', 'de_school', 'P2'],
    params={
        'dataset_id': Param(default='', type='string'),
        'overwrite': Param(default=False, type='boolean'),
    },
    dagrun_timeout=timedelta(minutes=30),
    default_args={
        'owner': 'data-platform',
        'retries': 1,
        'retry_delay': timedelta(minutes=1),
        'retry_exponential_backoff': True,
        'max_retry_delay': timedelta(minutes=30),
        'on_failure_callback': send_teams_alert,
    },
) as dag:

    start_op = EmptyOperator(
        task_id='start',
    )

    resolve_datasets_op = PythonOperator(
        task_id='resolve_datasets',
        python_callable=resolve_datasets,
    )

    process_dataset_op = PythonOperator.partial(
        task_id='process_dataset',
        python_callable=process_dataset,
    ).expand(
        op_args=resolve_datasets_op.output,
    )

    finish_op = EmptyOperator(
        task_id='finish',
    )

    start_op >> resolve_datasets_op >> process_dataset_op >> finish_op
