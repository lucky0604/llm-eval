"""Metric-schema compatibility validation."""

# Metric requirements: (needs expected_output, needs retrieval_context)
METRIC_REQUIREMENTS = {
    "answer_relevancy": (False, False),
    "faithfulness": (False, True),
    "contextual_relevancy": (False, True),
    "context_precision": (True, True),
    "context_recall": (True, True),
    "g_eval:correctness": (True, False),
    "g_eval:coherence": (False, False),
}

RAG_ONLY_METRICS = {"faithfulness", "contextual_relevancy", "context_precision", "context_recall"}


def validate_metrics_for_schema(
    metrics: list[str],
    schema_type: str,
    schema_snapshot: dict,
) -> list[str]:
    """Validate that metrics are compatible with the dataset schema.
    Returns list of error messages (empty if all valid)."""
    errors = []
    has_expected_output = "expected_output" in schema_snapshot
    has_retrieval_context = "retrieval_context" in schema_snapshot

    for metric in metrics:
        if metric not in METRIC_REQUIREMENTS:
            errors.append(f"Unknown metric: {metric}")
            continue

        needs_expected, needs_retrieval = METRIC_REQUIREMENTS[metric]

        # RAG metrics require rag schema
        if metric in RAG_ONLY_METRICS and schema_type != "rag":
            errors.append(f"Metric '{metric}' requires RAG dataset, got '{schema_type}'")

        if needs_expected and not has_expected_output:
            errors.append(f"Metric '{metric}' requires 'expected_output' field, which is missing from dataset")

        if needs_retrieval and not has_retrieval_context:
            errors.append(f"Metric '{metric}' requires 'retrieval_context' field, which is missing from dataset")

    return errors
