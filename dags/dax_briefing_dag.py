"""Airflow DAG for the DAX pre-market briefing pipeline."""
import pendulum
from airflow import DAG
from airflow.providers.standard.operators.bash import BashOperator

PROJECT = "/Users/vishwasreddy/Desktop/dax-premarket-briefing"
PY = f"{PROJECT}/venv/bin/python"


def step(name):
    return f"cd {PROJECT} && {PY} -m src.run_step {name}"


with DAG(
    dag_id="dax_premarket_briefing",
    schedule="0 7 * * 1-5",
    start_date=pendulum.datetime(2026, 6, 1, tz="Europe/Berlin"),
    catchup=False,
    tags=["bi", "dax"],
) as dag:
    extract = BashOperator(task_id="extract", bash_command=step("extract"))
    transform = BashOperator(task_id="transform", bash_command=step("transform"))
    load = BashOperator(task_id="load", bash_command=step("load"))
    visualize = BashOperator(task_id="visualize", bash_command=step("visualize"))
    briefing = BashOperator(task_id="briefing", bash_command=step("briefing"))
    notify = BashOperator(task_id="notify", bash_command=step("notify"))

    extract >> transform >> load >> visualize >> briefing >> notify
