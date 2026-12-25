"""Manual check of the language model connection and the fallback question bank.

Run from the backend folder, with the virtual environment active:
    python -m scripts.check_llm
"""
import time

from app.config import get_settings
from app.services import llm
from app.services.question_bank import pick_questions


def main() -> None:
    settings = get_settings()
    print(f"Provider URL : {settings.llm_base_url}")
    print(f"Model        : {settings.llm_model}")
    print(f"API key set  : {'yes' if llm.is_configured() else 'no'}")  # the key itself is never printed

    print("\n1. Language model")
    if not llm.is_configured():
        print("   Skipped: LLM_API_KEY is empty in backend/.env.")
    else:
        started = time.time()
        try:
            reply = llm.complete(
                [{"role": "user", "content": "Reply with the single word: ready"}], max_tokens=256, temperature=0
            )
            print(f"   OK in {time.time() - started:.1f}s. The model said: {reply!r}")
            data = llm.complete_json(
                [
                    {"role": "system", "content": "Reply only with a JSON object."},
                    {"role": "user", "content": 'Give {"questions": [one short HR interview question]}'},
                ]
            )
            print(f"   JSON reply parsed: {data}")
        except llm.LLMError as error:
            print(f"   FAILED: {error}")

    print("\n2. Fallback question bank (works without any key)")
    for question in pick_questions("mixed", 4, skills=["python", "sql"], difficulty="medium", seed=1):
        print(f"   [{question['type']}/{question['difficulty']}] {question['text']}")


if __name__ == "__main__":
    main()