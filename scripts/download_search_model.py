from pathlib import Path
from huggingface_hub import snapshot_download
ROOT=Path(__file__).resolve().parents[1]
snapshot_download('Xenova/multilingual-e5-small',revision='761b726dd34fb83930e26aab4e9ac3899aa1fa78',local_dir=ROOT/'models/semantic',allow_patterns=['onnx/model_quantized.onnx','tokenizer.json','tokenizer_config.json','config.json','README.md'],max_workers=2)
