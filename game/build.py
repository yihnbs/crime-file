"""Vercel 에 올릴 때 한 번 돈다: 언어 모델 두 개를 models/ 에 받아 둔다. 켜질 때마다 받으면 너무 느리다."""
import os
from pathlib import Path

os.environ["HF_HUB_DISABLE_XET"] = "1"          # 평범한 내려받기로. 따로 깔 부품이 없어도 된다
from huggingface_hub import snapshot_download  # noqa: E402

FILES = ["*.json", "model_optimized.onnx", "model.safetensors"]
REPOS = {"words": ("minishlab/potion-multilingual-128M", "73908c3438cf03b6a01bcb9611d62b23d0726f08"),
         "sentences": ("Qdrant/paraphrase-multilingual-MiniLM-L12-v2-onnx-Q", "faf4aa4225822f3bc6376869cb1164e8e3feedd0")}

for name, (repo, version) in REPOS.items():
    print(snapshot_download(repo, revision=version, allow_patterns=FILES, local_dir=Path(__file__).resolve().parent / "models" / name))
