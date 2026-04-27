"""Evaluation runner. Executes in a background thread via asyncio.to_thread()."""

import os
import uuid
import json
import time
import threading
import concurrent.futures
from datetime import datetime, timezone
from deepeval.test_case import LLMTestCase
from openai import OpenAI
from app.eval.enterprise_judge import EnterpriseJudgeLLM
from app.eval.metrics import build_metrics, metric_class_name


OPENAI_REQUEST_HEADERS = {
    "User-Agent": "IPSA-Eval/1.0",
}


def create_openai_client(base_url: str, api_key: str | None) -> OpenAI:
    return OpenAI(
        base_url=base_url,
        api_key=api_key or "dummy",
        default_headers=OPENAI_REQUEST_HEADERS,
    )


class EvaluationCancelledError(Exception):
    pass


def run_basic_evaluation(
    run_id: str,
    target_config: dict,
    dataset_rows: list[dict],
    cancel_event: threading.Event | None = None,
    concurrency: int = 5,
):
    from app.db import create_session
    from app.models.evaluation import EvaluationRun, SampleResult

    test_cases = []
    for row in dataset_rows:
        test_cases.append({
            "input": row["input"],
            "actual_output": "",
            "expected_output": row.get("expected_output"),
            "retrieval_context": row.get("retrieval_context", []),
            "error": None,
        })

    target_client = create_openai_client(
        base_url=target_config["base_url"],
        api_key=target_config.get("api_key"),
    )

    def call_target(index: int) -> None:
        max_retries = 2
        for attempt in range(max_retries + 1):
            try:
                response = target_client.chat.completions.create(
                    model=target_config["model_name"],
                    messages=[{"role": "user", "content": test_cases[index]["input"]}],
                )
                test_cases[index]["actual_output"] = response.choices[0].message.content or ""
                return
            except Exception as e:
                if attempt == max_retries:
                    test_cases[index]["actual_output"] = ""
                    test_cases[index]["error"] = str(e)
                    return
                time.sleep(2 ** attempt)

    with concurrent.futures.ThreadPoolExecutor(max_workers=concurrency) as executor:
        futures = {executor.submit(call_target, i): i for i in range(len(test_cases))}
        for future in concurrent.futures.as_completed(futures):
            if cancel_event and cancel_event.is_set():
                executor.shutdown(wait=False, cancel_futures=True)
                raise EvaluationCancelledError("Evaluation cancelled by user")
            try:
                future.result()
            except EvaluationCancelledError:
                raise
            except Exception:
                pass

    db = create_session()
    try:
        sample_dicts = []
        for i, tc in enumerate(test_cases):
            sample_dicts.append({
                "run_id": uuid.UUID(run_id),
                "sample_index": i,
                "input": tc["input"],
                "actual_output": tc["actual_output"],
                "expected_output": tc["expected_output"],
                "retrieval_context": tc["retrieval_context"] if tc["retrieval_context"] else None,
                "metric_scores": {},
                "judge_reasons": None,
                "langfuse_trace_id": None,
                "error": tc.get("error"),
            })

        BATCH_SIZE = 50
        for offset in range(0, len(sample_dicts), BATCH_SIZE):
            batch = sample_dicts[offset:offset + BATCH_SIZE]
            db.bulk_insert_mappings(SampleResult, batch)
            db.commit()

        run = db.query(EvaluationRun).filter(EvaluationRun.id == uuid.UUID(run_id)).first()
        if run:
            succeeded = sum(1 for tc in test_cases if tc.get("error") is None)
            failed = len(test_cases) - succeeded
            run.status = "succeeded"
            run.summary_results = {}
            run.succeeded_samples = succeeded
            run.failed_samples = failed
            run.completed_at = datetime.now(timezone.utc)
            db.commit()
    except Exception as e:
        run = db.query(EvaluationRun).filter(EvaluationRun.id == uuid.UUID(run_id)).first()
        if run:
            run.status = "failed"
            run.error_message = str(e)[:2000]
            run.completed_at = datetime.now(timezone.utc)
            db.commit()
    finally:
        db.close()


def run_evaluation(
    run_id: str,
    judge_config: dict,
    target_config: dict,
    dataset_rows: list[dict],
    metric_names: list[str],
    thresholds: dict,
    langfuse_config: dict,
    cancel_event: threading.Event | None = None,
    concurrency: int = 5,
):
    """Run evaluation. Called from asyncio.to_thread() in a background thread.
    All parameters are serializable dicts/strs/lists.
    Writes results directly to PostgreSQL using an independent DB session."""

    from app.db import create_session
    from app.models.evaluation import EvaluationRun, SampleResult

    # Step 0: Configure Langfuse via env vars
    if langfuse_config and langfuse_config.get("public_key"):
        os.environ["LANGFUSE_PUBLIC_KEY"] = langfuse_config["public_key"]
        os.environ["LANGFUSE_SECRET_KEY"] = langfuse_config.get("secret_key", "")
        os.environ["LANGFUSE_HOST"] = langfuse_config.get("host", "")

    # Step 1: Build TestCases
    test_cases = []
    for row in dataset_rows:
        tc = LLMTestCase(
            input=row["input"],
            actual_output="",
            expected_output=row.get("expected_output"),
            retrieval_context=row.get("retrieval_context", []),
        )
        test_cases.append(tc)

    # Step 2: Call target model with ThreadPoolExecutor (parallel, with retry)
    target_client = create_openai_client(
        base_url=target_config["base_url"],
        api_key=target_config.get("api_key"),
    )

    def call_target(tc: LLMTestCase) -> None:
        max_retries = 2
        for attempt in range(max_retries + 1):
            try:
                response = target_client.chat.completions.create(
                    model=target_config["model_name"],
                    messages=[{"role": "user", "content": tc.input}],
                )
                tc.actual_output = response.choices[0].message.content or ""
                return
            except Exception as e:
                if attempt == max_retries:
                    tc.actual_output = ""
                    tc._error = str(e)
                    return
                time.sleep(2 ** attempt)

    with concurrent.futures.ThreadPoolExecutor(max_workers=concurrency) as executor:
        futures = {executor.submit(call_target, tc): i for i, tc in enumerate(test_cases)}
        for future in concurrent.futures.as_completed(futures):
            if cancel_event and cancel_event.is_set():
                executor.shutdown(wait=False, cancel_futures=True)
                raise EvaluationCancelledError("Evaluation cancelled by user")
            try:
                future.result()
            except EvaluationCancelledError:
                raise
            except Exception:
                pass  # Individual sample errors handled in _error field

    judge_model = EnterpriseJudgeLLM(
        base_url=judge_config["base_url"],
        model_name=judge_config["model_name"],
        api_key=judge_config.get("api_key"),
        timeout=judge_config.get("timeout") or 60,
        temperature=judge_config.get("temperature"),
        max_tokens=judge_config.get("max_tokens"),
    )

    metrics = build_metrics(metric_names, judge_model)

    # Step 4: Run metrics per-sample (try/except for partial results)
    sample_results = []
    for i, tc in enumerate(test_cases):
        if hasattr(tc, '_error') and tc.actual_output == "":
            sample_results.append({"index": i, "error": tc._error, "scores": {}, "reasons": {}})
            continue

        if cancel_event and cancel_event.is_set():
            raise EvaluationCancelledError("Evaluation cancelled by user")

        sample_scores = {}
        sample_reasons = {}
        for metric in metrics:
            try:
                metric.measure(tc)
                mname = metric.__class__.__name__
                sample_scores[mname] = metric.score
                if hasattr(metric, 'reason') and metric.reason:
                    sample_reasons[mname] = metric.reason
            except Exception as e:
                mname = metric.__class__.__name__
                sample_scores[mname] = None
                sample_reasons[mname] = f"Judge error: {str(e)}"

        sample_results.append({"index": i, "scores": sample_scores, "reasons": sample_reasons, "error": None})

    # Step 5: Batch write SampleResult to PostgreSQL
    db = create_session()
    try:
        sample_dicts = []
        for sr in sample_results:
            tc = test_cases[sr["index"]]
            sample_dicts.append({
                "run_id": uuid.UUID(run_id),
                "sample_index": sr["index"],
                "input": tc.input,
                "actual_output": tc.actual_output,
                "expected_output": tc.expected_output,
                "retrieval_context": tc.retrieval_context if tc.retrieval_context else None,
                "metric_scores": sr["scores"],
                "judge_reasons": sr["reasons"] if sr["reasons"] else None,
                "langfuse_trace_id": None,
                "error": sr.get("error"),
            })

        BATCH_SIZE = 50
        for offset in range(0, len(sample_dicts), BATCH_SIZE):
            batch = sample_dicts[offset:offset + BATCH_SIZE]
            db.bulk_insert_mappings(SampleResult, batch)
            db.commit()

        # Compute summary results
        metric_summaries = {}
        for metric_key in set().union(*(sr["scores"].keys() for sr in sample_results if sr["scores"])):
            scores = [sr["scores"][metric_key] for sr in sample_results if sr["scores"].get(metric_key) is not None]
            if scores:
                sorted_scores = sorted(scores)
                metric_summaries[metric_key] = {
                    "mean": round(sum(scores) / len(scores), 4),
                    "p50": round(sorted_scores[len(sorted_scores) // 2], 4),
                    "p90": round(sorted_scores[int(len(sorted_scores) * 0.9)], 4) if len(sorted_scores) >= 10 else None,
                    "min": round(min(scores), 4),
                    "count": len(scores),
                    "passed_threshold": all(s >= thresholds.get(metric_key, 0) for s in scores) if metric_key in thresholds else None,
                }

        # Update EvaluationRun
        run = db.query(EvaluationRun).filter(EvaluationRun.id == uuid.UUID(run_id)).first()
        if run:
            succeeded = sum(1 for sr in sample_results if sr.get("error") is None)
            failed = len(sample_results) - succeeded
            run.status = "succeeded"
            run.summary_results = metric_summaries
            run.succeeded_samples = succeeded
            run.failed_samples = failed
            run.completed_at = datetime.now(timezone.utc)
            db.commit()
    except Exception as e:
        run = db.query(EvaluationRun).filter(EvaluationRun.id == uuid.UUID(run_id)).first()
        if run:
            run.status = "failed"
            run.error_message = str(e)[:2000]
            run.completed_at = datetime.now(timezone.utc)
            db.commit()
    finally:
        db.close()
