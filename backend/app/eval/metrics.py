"""DeepEval metrics instantiation and mapping."""

from deepeval.metrics import (
    AnswerRelevancyMetric,
    FaithfulnessMetric,
    ContextualRelevancyMetric,
    ContextualPrecisionMetric,
    ContextualRecallMetric,
    GEval,
)


def build_metrics(metric_names: list[str], judge_model_name: str) -> list:
    """Instantiate DeepEval metric objects. Must be called inside the eval thread."""
    metrics = []
    for name in metric_names:
        if name == "answer_relevancy":
            metrics.append(AnswerRelevancyMetric(model=judge_model_name, include_reason=True))
        elif name == "faithfulness":
            metrics.append(FaithfulnessMetric(model=judge_model_name, include_reason=True))
        elif name == "contextual_relevancy":
            metrics.append(ContextualRelevancyMetric(model=judge_model_name, include_reason=True))
        elif name == "context_precision":
            metrics.append(ContextualPrecisionMetric(model=judge_model_name, include_reason=True))
        elif name == "context_recall":
            metrics.append(ContextualRecallMetric(model=judge_model_name, include_reason=True))
        elif name == "g_eval:correctness":
            metrics.append(GEval(
                name="correctness",
                criteria="Check whether the output is factually correct based on the input and expected output",
                model=judge_model_name,
            ))
        elif name == "g_eval:coherence":
            metrics.append(GEval(
                name="coherence",
                criteria="Check whether the output is logically coherent and well-structured",
                model=judge_model_name,
            ))
    return metrics


def metric_class_name(metric_name: str) -> str:
    """Map metric name to DeepEval class name for score storage."""
    mapping = {
        "answer_relevancy": "AnswerRelevancyMetric",
        "faithfulness": "FaithfulnessMetric",
        "contextual_relevancy": "ContextualRelevancyMetric",
        "context_precision": "ContextualPrecisionMetric",
        "context_recall": "ContextualRecallMetric",
        "g_eval:correctness": "GEval_correctness",
        "g_eval:coherence": "GEval_coherence",
    }
    return mapping.get(metric_name, metric_name)
