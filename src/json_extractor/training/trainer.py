"""QLoRA fine-tuning with Unsloth. Needs a GPU and the 'train' dependency group."""

import json
from pathlib import Path

from json_extractor.training.config import TrainSettings

_TARGET_MODULES = ["q_proj", "k_proj", "v_proj", "o_proj", "gate_proj", "up_proj", "down_proj"]


def run_training(settings: TrainSettings) -> Path:
    """Train the adapter and save it, with a note of the settings, to output_dir."""
    try:
        # unsloth has to be imported before transformers and trl
        import unsloth  # noqa: F401
        from datasets import load_dataset
        from trl import SFTConfig, SFTTrainer
        from unsloth import FastLanguageModel
        from unsloth.chat_templates import train_on_responses_only
    except ImportError as error:
        raise RuntimeError("Install the 'train' dependency group first.") from error

    model, tokenizer = FastLanguageModel.from_pretrained(
        model_name=settings.base_model,
        max_seq_length=settings.max_seq_length,
        load_in_4bit=True,
    )
    model = FastLanguageModel.get_peft_model(
        model,
        r=settings.lora_r,
        target_modules=_TARGET_MODULES,
        lora_alpha=settings.lora_alpha,
        lora_dropout=settings.lora_dropout,
        bias="none",
        use_gradient_checkpointing="unsloth",
        random_state=settings.seed,
    )

    files = {"train": str(settings.train_file)}
    if settings.validation_file is not None and settings.validation_file.stat().st_size > 0:
        files["validation"] = str(settings.validation_file)
    data = load_dataset("json", data_files=files)

    def to_text(batch: dict) -> dict:
        texts = [
            tokenizer.apply_chat_template(chat, tokenize=False, add_generation_prompt=False)
            for chat in batch["messages"]
        ]
        return {"text": texts}

    data = data.map(to_text, batched=True, remove_columns=["messages"])

    output_dir = settings.output_dir
    trainer = SFTTrainer(
        model=model,
        tokenizer=tokenizer,
        train_dataset=data["train"],
        eval_dataset=data.get("validation"),
        args=SFTConfig(
            dataset_text_field="text",
            max_length=settings.max_seq_length,
            per_device_train_batch_size=settings.batch_size,
            gradient_accumulation_steps=settings.grad_accum,
            warmup_ratio=settings.warmup_ratio,
            num_train_epochs=settings.epochs,
            learning_rate=settings.learning_rate,
            logging_steps=settings.logging_steps,
            optim="adamw_8bit",
            weight_decay=settings.weight_decay,
            lr_scheduler_type="linear",
            seed=settings.seed,
            output_dir=str(output_dir / "checkpoints"),
            eval_strategy="epoch" if "validation" in data else "no",
            save_strategy="epoch",
            save_total_limit=1,
            report_to="none",
        ),
    )
    trainer = train_on_responses_only(
        trainer,
        instruction_part=settings.instruction_part,
        response_part=settings.response_part,
    )
    stats = trainer.train()

    output_dir.mkdir(parents=True, exist_ok=True)
    model.save_pretrained(str(output_dir))
    tokenizer.save_pretrained(str(output_dir))
    note = {"settings": json.loads(settings.model_dump_json()), "metrics": stats.metrics}
    (output_dir / "training_note.json").write_text(json.dumps(note, indent=2), encoding="utf-8")
    return output_dir
