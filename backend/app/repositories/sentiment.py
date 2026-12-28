"""Review sentiment from a small pretrained model (DistilBERT, 22 languages, Arabic and English among them). It runs inside the backend.

The model gives five probabilities, from "very negative" to "very positive"; the score is their weighted average.
"""

from __future__ import annotations

from functools import cache

import numpy as np
from huggingface_hub import hf_hub_download
from onnxruntime import InferenceSession
from tokenizers import Tokenizer

MODEL = "onnx-community/multilingual-sentiment-analysis-ONNX"  # tabularisai/multilingual-sentiment-analysis, compressed: 136 MB, downloaded once
REVISION = "e7d38038c1188f43fa0d62aef03763c528f5ebb3"  # exactly this version, so scores do not change by themselves
WEIGHTS = np.array([-1, -0.5, 0, 0.5, 1])  # very negative, negative, neutral, positive, very positive


@cache
def load_sentiment_model() -> tuple[Tokenizer, InferenceSession]:
    tokenizer = Tokenizer.from_file(hf_hub_download(MODEL, "tokenizer.json", revision=REVISION))
    tokenizer.enable_truncation(512)  # the longest text the model reads
    tokenizer.no_padding()
    return tokenizer, InferenceSession(hf_hub_download(MODEL, "onnx/model_quantized.onnx", revision=REVISION))


def sentiment_score(text: str) -> float:
    """-1 (very negative) to +1 (very positive)."""
    tokenizer, session = load_sentiment_model()
    words = tokenizer.encode(text)
    logits = np.asarray(
        session.run(None, {"input_ids": np.array([words.ids]), "attention_mask": np.array([words.attention_mask])})[0]
    )[0]
    probabilities = np.exp(logits - logits.max())
    return float(probabilities / probabilities.sum() @ WEIGHTS)
