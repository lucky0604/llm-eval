"""Evaluation runner. Executes in a background thread via asyncio.to_thread()."""

import uuid
import time
import threading
import concurrent.futures
from datetime import datetime, timezone
from deepeval.test_case import LLMTestCase
from openai import OpenAI
from app.eval.enterprise_judge import EnterpriseJudgeLLM
from app.eval.metrics import build_metrics
import logging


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


def _init_langfuse(langfuse_config: dict):
    """Initialize Langfuse client from config dict.

    Returns a Langfuse client on success, or None on failure. This function now
    logs structured diagnostics when initialization fails so failures are visible
    in the backend logs instead of being swallowed silently by the evaluation flow.
    """
    logger = logging.getLogger("langfuse.init")
    if not langfuse_config or not langfuse_config.get("public_key"):
        logger.debug("Langfuse init skipped: missing public_key in config")
        return None
    host = langfuse_config.get("host") or "https://cloud.langfuse.com"
    public_key = langfuse_config["public_key"]
    secret_key = langfuse_config.get("secret_key", "")

    try:
        from langfuse import Langfuse
        client = Langfuse(
            public_key=public_key,
            secret_key=secret_key,
            host=host,
        )
        return client
    except Exception as e:
        # Surface the exact problem in logs for diagnosability
        logger.exception("Langfuse init failed: %s", str(e))
        return None


def run_basic_evaluation(
    run_id: str,
    target_config: dict,
    dataset_rows: list[dict],
    langfuse_config: dict | None = None,
    cancel_event: threading.Event | None = None,
    concurrency: int = 5,
):
    from app.db import create_session
    from app.models.evaluation import EvaluationRun, SampleResult

    lf = _init_langfuse(langfuse_config)

    trace = None
    if lf:
        trace = lf.trace(
            name=f"eval-basic-{run_id[:8]}",
            id=run_id,
            metadata={"mode": "basic", "model": target_config.get("model_name", "")},
            tags=[f"run_id:{run_id}", "mode:basic"],
        )

    test_cases = []
    for row in dataset_rows:
        test_cases.append({
            "input": row["input"],
            "actual_output": "",
            "expected_output": row.get("expected_output"),
            "retrieval_context": row.get("retrieval_context", []),
            "error": None,
            "_start_time": None,
            "_end_time": None,
            "_usage": None,
        })

    target_client = create_openai_client(
        base_url=target_config["base_url"],
        api_key=target_config.get("api_key"),
    )

    def call_target(index: int) -> None:
        max_retries = 2
        for attempt in range(max_retries + 1):
            try:
                test_cases[index]["_start_time"] = time.time()
                response = target_client.chat.completions.create(
                    model=target_config["model_name"],
                    messages=[{"role": "user", "content": test_cases[index]["input"]}],
                )
                test_cases[index]["_end_time"] = time.time()
                test_cases[index]["actual_output"] = response.choices[0].message.content or ""
                if response.usage:
                    test_cases[index]["_usage"] = {
                        "input": response.usage.prompt_tokens,
                        "output": response.usage.completion_tokens,
                    }
                return
            except Exception as e:
                test_cases[index]["_end_time"] = time.time()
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

    trace_ids = []
    if trace:
        for i, tc in enumerate(test_cases):
            if tc["_start_time"] and tc["_end_time"]:
                trace.generation(
                    name=f"target-call-{i}",
                    model=target_config.get("model_name", "unknown"),
                    input=[{"role": "user", "content": tc["input"]}],
                    output=tc["actual_output"] if tc["actual_output"] else None,
                    metadata={"sample_index": i, "error": tc.get("error")},
                    usage=tc["_usage"],
                    start_time=datetime.fromtimestamp(tc["_start_time"], tz=timezone.utc),
                    end_time=datetime.fromtimestamp(tc["_end_time"], tz=timezone.utc),
                )
            trace_ids.append(trace.id)
        lf.flush()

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
                "langfuse_trace_id": trace_ids[i] if i < len(trace_ids) else None,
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

    # Step 0: Initialize Langfuse
    lf = _init_langfuse(langfuse_config)

    trace = None
    if lf:
        trace = lf.trace(
            name=f"eval-scored-{run_id[:8]}",
            id=run_id,
            metadata={
                "mode": "scored",
                "model": target_config.get("model_name", ""),
                "judge": judge_config.get("model_name", ""),
                "metrics": metric_names,
            },
            tags=[f"run_id:{run_id}", "mode:scored"],
        )

    # Step 1: Build TestCases
    test_cases = []
    for row in dataset_rows:
        tc = LLMTestCase(
            input=row["input"],
            actual_output="",
            expected_output=row.get("expected_output"),
            retrieval_context=row.get("retrieval_context", []),
        )
        tc._start_time = None
        tc._end_time = None
        tc._usage = None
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
                tc._start_time = time.time()
                response = target_client.chat.completions.create(
                    model=target_config["model_name"],
                    messages=[{"role": "user", "content": tc.input}],
                )
                tc._end_time = time.time()
                tc.actual_output = response.choices[0].message.content or ""
                if response.usage:
                    tc._usage = {
                        "input": response.usage.prompt_tokens,
                        "output": response.usage.completion_tokens,
                    }
                return
            except Exception as e:
                tc._end_time = time.time()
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

    if trace:
        for i, tc in enumerate(test_cases):
            if tc._start_time and tc._end_time:
                trace.generation(
                    name=f"target-call-{i}",
                    model=target_config.get("model_name", "unknown"),
                    input=[{"role": "user", "content": tc.input}],
                    output=tc.actual_output if tc.actual_output else None,
                    metadata={"sample_index": i, "error": getattr(tc, '_error', None)},
                    usage=tc._usage,
                    start_time=datetime.fromtimestamp(tc._start_time, tz=timezone.utc),
                    end_time=datetime.fromtimestamp(tc._end_time, tz=timezone.utc),
                )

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

        sample_span = None
        if trace:
            sample_span = trace.span(
                name=f"score-sample-{i}",
                input={"input": tc.input, "expected_output": tc.expected_output},
                metadata={"sample_index": i},
            )

        sample_scores = {}
        sample_reasons = {}
        for metric in metrics:
            try:
                metric_start = time.time()
                metric.measure(tc)
                metric_end = time.time()
                mname = metric.__class__.__name__
                sample_scores[mname] = metric.score
                if hasattr(metric, 'reason') and metric.reason:
                    sample_reasons[mname] = metric.reason

                if sample_span:
                    sample_span.generation(
                        name=f"judge-{mname}",
                        model=judge_config.get("model_name", "unknown"),
                        input={"input": tc.input, "metric": mname},
                        output={"score": metric.score, "reason": getattr(metric, 'reason', None)},
                        metadata={"metric": mname, "score": metric.score},
                        start_time=datetime.fromtimestamp(metric_start, tz=timezone.utc),
                        end_time=datetime.fromtimestamp(metric_end, tz=timezone.utc),
                    )
            except Exception as e:
                mname = metric.__class__.__name__
                sample_scores[mname] = None
                sample_reasons[mname] = f"Judge error: {str(e)}"

        if sample_span:
            sample_span.end(
                output={"scores": sample_scores, "reasons": sample_reasons},
            )
            for mname, score in sample_scores.items():
                if score is not None:
                    trace.score(
                        name=mname,
                        value=score,
                        comment=sample_reasons.get(mname),
                        metadata={"sample_index": i},
                    )

        sample_results.append({"index": i, "scores": sample_scores, "reasons": sample_reasons, "error": None})

    # Flush Langfuse before writing to DB
    if lf:
        lf.flush()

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
                "langfuse_trace_id": trace.id if trace else None,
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
