import logging
import json
import os
import re
from typing import Any

from deepeval.models.base_model import DeepEvalBaseLLM
from openai import AsyncOpenAI, OpenAI


logger = logging.getLogger(__name__)


class EnterpriseJudgeLLM(DeepEvalBaseLLM):
    def __init__(
        self,
        *,
        base_url: str,
        model_name: str,
        api_key: str | None,
        timeout: int = 60,
        temperature: float | None = None,
        max_tokens: int | None = None,
        headers: dict[str, str] | None = None,
    ):
        self.base_url = base_url
        self.api_key = api_key or "dummy"
        self.timeout = timeout
        self.temperature = temperature
        self.max_tokens = max_tokens
        merged_headers = {"User-Agent": "IPSA-Eval/1.0"}
        if headers:
            merged_headers.update(headers)
        self.headers = merged_headers
        self.async_client = AsyncOpenAI(
            base_url=self.base_url,
            api_key=self.api_key,
            timeout=self.timeout,
            default_headers=self.headers,
        )
        super().__init__(model_name=model_name)

    def load_model(self, *args, **kwargs):
        return OpenAI(
            base_url=self.base_url,
            api_key=self.api_key,
            timeout=self.timeout,
            default_headers=self.headers,
        )

    def _request_kwargs(self) -> dict[str, Any]:
        payload: dict[str, Any] = {"model": self.model_name}
        if self.temperature is not None:
            payload["temperature"] = self.temperature
        if self.max_tokens is not None:
            payload["max_tokens"] = self.max_tokens
        return payload

    def _prompt_messages(self, prompt: str, schema=None) -> list[dict[str, str]]:
        if schema is None:
            return [{"role": "user", "content": prompt}]

        schema_json = json.dumps(schema.model_json_schema(), ensure_ascii=False)
        return [{
            "role": "user",
            "content": (
                f"{prompt}\n\n"
                "Return only valid JSON that matches this JSON Schema. "
                f"Do not include markdown fences or extra commentary.\n{schema_json}"
            ),
        }]

    def _extract_content(self, response) -> str:
        return response.choices[0].message.content or ""

    def _debug_enabled(self) -> bool:
        return os.getenv("IPSA_EVAL_JUDGE_DEBUG", "").lower() in {"1", "true", "yes", "on"}

    def _log_judge_payload(self, *, stage: str, content: str, extracted: Any = None, error: Exception | None = None):
        payload = {
            "stage": stage,
            "model": self.model_name,
            "content_preview": content[:300],
        }
        if extracted is not None:
            payload["extracted_preview"] = str(extracted)[:300]
        if error is not None:
            payload["error"] = str(error)

        if error is not None:
            logger.warning("judge-payload-diagnostic %s", payload)
        elif self._debug_enabled():
            logger.debug("judge-payload-diagnostic %s", payload)

    def _extract_json_payload(self, content: str) -> dict[str, Any]:
        # Robust JSON extraction from arbitrary text returned by the LLM.
        # Strategy:
        # 1) Try to parse the entire content as JSON.
        # 2) If that fails, strip common wrappers like a leading "JSON:" prefix.
        # 3) Try to parse from the first balanced JSON substring using a tolerant decoder.
        # 4) If needed, fall back to a balanced-brace scan to extract a single JSON object.
        stripped = content.strip()

        # 1) Clean common wrappers to help the LLM stay within JSON only
        stripped_no_prefix = re.sub(r"^\s*```(?:json)?\s*", "", stripped, flags=re.IGNORECASE)
        stripped_no_prefix = re.sub(r"\s*```\s*$", "", stripped_no_prefix)
        stripped_no_prefix = re.sub(r"^\s*JSON\s*:\s*", "", stripped_no_prefix, flags=re.IGNORECASE)
        stripped_no_prefix = stripped_no_prefix.strip()

        # 2) Try to parse the whole string first
        try:
            data = json.loads(stripped_no_prefix)
            self._log_judge_payload(stage="json-direct", content=content, extracted=data)
            return data
        except json.JSONDecodeError as exc:
            self._log_judge_payload(stage="json-direct-failed", content=content, error=exc)
            pass

        # 3) Try to decode from the first encountered JSON-like section using a tolerant decoder
        first_brace = stripped_no_prefix.find("{")
        if first_brace != -1:
            try:
                decoder = json.JSONDecoder()
                obj, idx = decoder.raw_decode(stripped_no_prefix[first_brace:])
                self._log_judge_payload(stage="json-raw-decode", content=content, extracted=obj)
                return obj
            except json.JSONDecodeError as exc:
                self._log_judge_payload(stage="json-raw-decode-failed", content=content, error=exc)
                pass

        # 4) Fall back to a manual balanced-brace extractor to capture a single JSON object
        s = stripped_no_prefix
        start = s.find("{")
        if start == -1:
            # Also try arrays as a fallback
            start = s.find("[")
        if start != -1:
            depth = 0
            end = None
            for i in range(start, len(s)):
                ch = s[i]
                if ch == "{" or ch == "[":
                    depth += 1
                elif ch == "}" or ch == "]":
                    depth -= 1
                    if depth == 0:
                        end = i
                        break
            if end is not None:
                candidate = s[start:end + 1]
                try:
                    data = json.loads(candidate)
                    self._log_judge_payload(stage="json-balanced-scan", content=content, extracted=data)
                    return data
                except json.JSONDecodeError as exc:
                    self._log_judge_payload(stage="json-balanced-scan-failed", content=content, error=exc)
                    pass

        error = ValueError(f"Judge response is not valid JSON: {content[:200]}")
        self._log_judge_payload(stage="json-extraction-failed", content=content, error=error)
        raise error

    def _coerce_response(self, content: str, schema=None):
        if schema is None:
            return content
        data = self._extract_json_payload(content)
        try:
            coerced = schema(**data)
            self._log_judge_payload(stage="schema-coerce", content=content, extracted=coerced)
            return coerced
        except Exception as exc:
            self._log_judge_payload(stage="schema-coerce-failed", content=content, extracted=data, error=exc)
            raise

    def generate(self, prompt: str, schema=None):
        response = self.model.chat.completions.create(
            messages=self._prompt_messages(prompt, schema=schema),
            **self._request_kwargs(),
        )
        content = self._extract_content(response)
        self._log_judge_payload(stage="generate-raw", content=content)
        return self._coerce_response(content, schema=schema)

    async def a_generate(self, prompt: str, schema=None):
        response = await self.async_client.chat.completions.create(
            messages=self._prompt_messages(prompt, schema=schema),
            **self._request_kwargs(),
        )
        content = self._extract_content(response)
        self._log_judge_payload(stage="a_generate-raw", content=content)
        return self._coerce_response(content, schema=schema)

    def get_model_name(self, *args, **kwargs) -> str:
        return self.model_name
