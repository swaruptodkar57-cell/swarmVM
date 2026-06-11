"""
Run this BEFORE the full benchmark to verify your API keys work.
Usage: python test_api_connection.py
"""

import os

from dotenv import load_dotenv

load_dotenv()


def test_openai() -> None:
    key = os.environ.get("OPENAI_API_KEY", "")
    if not key:
        print("[SKIP] OPENAI_API_KEY not set")
        return
    try:
        import openai

        client = openai.OpenAI(api_key=key)
        response = client.chat.completions.create(
            model="gpt-4o-mini",
            messages=[{"role": "user", "content": "Reply with only the word PONG"}],
            max_tokens=10,
        )
        reply = response.choices[0].message.content.strip()
        print(f"[OK] OpenAI gpt-4o-mini → {reply}")
    except Exception as exc:
        print(f"[FAIL] OpenAI: {exc}")


def test_anthropic() -> None:
    key = os.environ.get("ANTHROPIC_API_KEY", "")
    if not key:
        print("[SKIP] ANTHROPIC_API_KEY not set")
        return
    try:
        import anthropic

        client = anthropic.Anthropic(api_key=key)
        message = client.messages.create(
            model="claude-haiku-4-5-20251001",
            max_tokens=10,
            messages=[{"role": "user", "content": "Reply with only the word PONG"}],
        )
        reply = message.content[0].text.strip()
        print(f"[OK] Anthropic claude-haiku → {reply}")
    except Exception as exc:
        print(f"[FAIL] Anthropic: {exc}")


def test_transpiler_with_real_api() -> None:
    key = os.environ.get("OPENAI_API_KEY", "")
    if not key:
        print("[SKIP] Transpiler test skipped — no OpenAI key")
        return
    try:
        from transpiler.llm_client import LLMTranspiler
        from vm.executor import Executor
        from vm.memory import AgentMemory

        transpiler = LLMTranspiler(model="gpt-4o-mini")
        result = transpiler.transpile(
            task="Add the two numbers stored at memory[0] and memory[1]. Return the result.",
            memory_state={"0": 14, "1": 27},
            available_tools=[],
        )
        if result["fault"]:
            print(f"[FAIL] Transpiler fault: {result['fault'].error_message}")
        else:
            program = result["program"]
            print(f"[OK] Transpiler generated {len(program)} instructions")
            print(f"     Program: {program}")

            memory = AgentMemory()
            memory.load({"0": 14, "1": 27})
            executor = Executor(program, memory, {})
            vm_result = executor.run()
            print(f"     VM result: {vm_result['result']} (expected 41)")
            assert vm_result["result"] == 41, "Wrong answer!"
            print("[OK] Full pipeline works end-to-end")
    except Exception as exc:
        print(f"[FAIL] Transpiler test: {exc}")


if __name__ == "__main__":
    print("Testing API connections...\n")
    test_openai()
    test_anthropic()
    print()
    test_transpiler_with_real_api()
    print("\nDone.")
