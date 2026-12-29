"""Runs a Hugging Face model, with an optional LoRA adapter, in 4-bit on the local GPU."""

from typing import Any

from json_extractor.model.base import LanguageModel, ModelError, language_models
from json_extractor.records import Message


@language_models.register("transformers")
class TransformersModel(LanguageModel):
    """Loads lazily so the tool starts fast and works without these packages."""

    def __init__(
        self,
        model_path: str,
        adapter_path: str | None = None,
        load_in_4bit: bool = True,
        max_new_tokens: int = 4096,
        temperature: float = 0.0,
    ) -> None:
        self.model_path = model_path
        self.adapter_path = adapter_path
        self.load_in_4bit = load_in_4bit
        self.max_new_tokens = max_new_tokens
        self.temperature = temperature
        self._model: Any = None
        self._tokenizer: Any = None

    def _load(self) -> None:
        if self._model is not None:
            return
        try:
            import torch
            from transformers import AutoModelForCausalLM, AutoTokenizer, BitsAndBytesConfig
        except ImportError as error:
            raise ModelError("Install torch and the 'hf' dependency group first.") from error
        quantization = None
        if self.load_in_4bit:
            quantization = BitsAndBytesConfig(
                load_in_4bit=True,
                bnb_4bit_quant_type="nf4",
                bnb_4bit_use_double_quant=True,
                bnb_4bit_compute_dtype=torch.bfloat16,
            )
        self._tokenizer = AutoTokenizer.from_pretrained(self.model_path)
        model = AutoModelForCausalLM.from_pretrained(
            self.model_path, quantization_config=quantization, device_map="auto"
        )
        if self.adapter_path:
            from peft import PeftModel

            model = PeftModel.from_pretrained(model, self.adapter_path)
        model.eval()
        self._model = model

    def complete(self, messages: list[Message]) -> str:
        self._load()
        prompt = self._tokenizer.apply_chat_template(
            [message.model_dump() for message in messages],
            tokenize=False,
            add_generation_prompt=True,
        )
        inputs = self._tokenizer(prompt, return_tensors="pt").to(self._model.device)
        settings: dict[str, Any] = {"max_new_tokens": self.max_new_tokens}
        if self.temperature > 0:
            settings.update(do_sample=True, temperature=self.temperature)
        else:
            settings["do_sample"] = False
        output = self._model.generate(**inputs, **settings)
        new_tokens = output[0][inputs["input_ids"].shape[1] :]
        return str(self._tokenizer.decode(new_tokens, skip_special_tokens=True))
