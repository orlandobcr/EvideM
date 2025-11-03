"""
Model loading and caching utilities for NLP extractors.
"""
from __future__ import annotations

import os
from dataclasses import dataclass
from typing import Any, Dict, Optional

from transformers import AutoTokenizer, AutoModelForTokenClassification, pipeline


@dataclass
class ModelConfig:
    model_name: str
    task: str = "token-classification"
    aggregation_strategy: str = "simple"  # for token-classification
    device: Optional[str] = None  # "cpu" or "cuda"


class ModelLoader:
    """Lazy-loading and caching for Hugging Face pipelines.

    - Supports token-classification (NER-like) tasks
    - Device selection via env MODEL_DEVICE (cpu/cuda)
    - Allows injection of custom pipelines for testing
    """

    def __init__(self, default_device: Optional[str] = None):
        self._cache: Dict[str, Any] = {}
        self._default_device = default_device or os.getenv("MODEL_DEVICE", "cpu")

    def clear_cache(self) -> None:
        self._cache.clear()

    def get_token_classification_pipeline(
        self,
        name: str,
        model_name: str,
        aggregation_strategy: str = "simple",
        device: Optional[str] = None,
        custom_pipeline: Optional[Any] = None,
    ) -> Any:
        """Get or create a token-classification pipeline.

        Args:
            name: Logical name under which to cache the pipeline
            model_name: HF model repo id
            aggregation_strategy: Strategy for aggregating subword tokens
            device: "cpu" or "cuda" (defaults to env or cpu)
            custom_pipeline: If provided, will be cached under this name
        """
        if name in self._cache:
            return self._cache[name]

        if custom_pipeline is not None:
            self._cache[name] = custom_pipeline
            return custom_pipeline

        resolved_device = device or self._default_device
        hf_device = 0 if resolved_device.startswith("cuda") else -1

        tok = AutoTokenizer.from_pretrained(model_name)
        mdl = AutoModelForTokenClassification.from_pretrained(model_name)
        nlp = pipeline(
            "token-classification",
            model=mdl,
            tokenizer=tok,
            aggregation_strategy=aggregation_strategy,
            device=hf_device,
        )
        self._cache[name] = nlp
        return nlp
