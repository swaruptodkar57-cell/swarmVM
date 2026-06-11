import os
from typing import Optional

from dotenv import load_dotenv

from transpiler.faults import FaultReport, FaultType
from transpiler.parser import AssemblyParser, ParseError
from transpiler.prompt import build_prompt

load_dotenv()


class LLMTranspiler:
    """
    Model-agnostic transpiler that converts natural language tasks
    into SwarmVM assembly programs via LLM API calls.

    Supported model prefixes:
      "gpt-"        → OpenAI Chat Completions API
      "claude-"     → Anthropic Messages API
      "ollama/"     → OpenAI-compatible local endpoint
    """

    def __init__(
        self,
        model: str,
        api_key: Optional[str] = None,
        base_url: Optional[str] = None,
        max_retries: int = 2,
    ):
        self.model = model
        self.api_key = api_key
        self.base_url = base_url
        self.max_retries = max_retries
        self.parser = AssemblyParser()

    # ------------------------------------------------------------------ #
    #  Internal: pick the right client                                     #
    # ------------------------------------------------------------------ #

    def _is_anthropic(self) -> bool:
        return self.model.startswith("claude-")

    def _is_ollama(self) -> bool:
        return self.model.startswith("ollama/")

    def _get_openai_client(self):
        try:
            import openai
        except ImportError:
            raise RuntimeError(
                "openai package not installed. Run: pip install openai"
            )
        key = self.api_key or os.environ.get("OPENAI_API_KEY", "")
        if not key:
            raise RuntimeError(
                "OpenAI API key not found. Set OPENAI_API_KEY in your .env file."
            )
        kwargs = {"api_key": key}
        if self.base_url:
            kwargs["base_url"] = self.base_url
        return openai.OpenAI(**kwargs)

    def _get_anthropic_client(self):
        try:
            import anthropic
        except ImportError:
            raise RuntimeError(
                "anthropic package not installed. Run: pip install anthropic"
            )
        key = self.api_key or os.environ.get("ANTHROPIC_API_KEY", "")
        if not key:
            raise RuntimeError(
                "Anthropic API key not found. Set ANTHROPIC_API_KEY in your .env file."
            )
        return anthropic.Anthropic(api_key=key)

    def _get_ollama_client(self):
        try:
            import openai
        except ImportError:
            raise RuntimeError(
                "openai package not installed. Run: pip install openai"
            )
        return openai.OpenAI(
            base_url=self.base_url or "http://localhost:11434/v1",
            api_key="ollama",
        )

    # ------------------------------------------------------------------ #
    #  Internal: make the actual API call                                  #
    # ------------------------------------------------------------------ #

    def _call_api(self, prompt: str) -> str:
        """
        Call the appropriate LLM API and return raw text output.
        Raises RuntimeError on API failure.
        """
        if self._is_anthropic():
            client = self._get_anthropic_client()
            message = client.messages.create(
                model=self.model,
                max_tokens=1024,
                messages=[{"role": "user", "content": prompt}],
            )
            return message.content[0].text

        if self._is_ollama():
            client = self._get_ollama_client()
            model_name = self.model.replace("ollama/", "")
            response = client.chat.completions.create(
                model=model_name,
                messages=[{"role": "user", "content": prompt}],
                temperature=0,
            )
            return response.choices[0].message.content

        client = self._get_openai_client()
        response = client.chat.completions.create(
            model=self.model,
            messages=[{"role": "user", "content": prompt}],
            temperature=0,
        )
        return response.choices[0].message.content

    # ------------------------------------------------------------------ #
    #  Public: transpile a task to a SwarmVM program                      #
    # ------------------------------------------------------------------ #

    def transpile(
        self,
        task: str,
        memory_state: dict,
        available_tools: list[str],
    ) -> dict:
        """
        Transpile a natural language task into a SwarmVM program.

        Returns a dict:
        {
            "program":    list[tuple] | None,
            "raw_output": str,
            "fault":      FaultReport | None,
            "warnings":   list[str]
        }
        """
        prompt = build_prompt(task, memory_state, available_tools)
        last_raw = ""
        last_fault = None

        for attempt in range(self.max_retries + 1):
            try:
                raw = self._call_api(prompt)
                last_raw = raw

                if not raw or not raw.strip():
                    last_fault = FaultReport(
                        fault_type=FaultType.EMPTY_OUTPUT,
                        raw_llm_output=raw,
                        error_message="LLM returned empty response",
                        model=self.model,
                    )
                    continue

                cleaned = raw.strip()
                if cleaned.startswith("```"):
                    lines = cleaned.split("\n")
                    lines = [line for line in lines if not line.strip().startswith("```")]
                    cleaned = "\n".join(lines).strip()

                program = self.parser.parse(cleaned)
                warnings = self.parser.validate(program)

                return {
                    "program": program,
                    "raw_output": raw,
                    "fault": None,
                    "warnings": warnings,
                }

            except ParseError as exc:
                fault_type = (
                    FaultType.INVALID_OPCODE
                    if "Unknown opcode" in str(exc)
                    else FaultType.PARSE_ERROR
                )
                last_fault = FaultReport(
                    fault_type=fault_type,
                    raw_llm_output=last_raw,
                    error_message=str(exc),
                    model=self.model,
                )

            except Exception as exc:
                last_fault = FaultReport(
                    fault_type=FaultType.RUNTIME_ERROR,
                    raw_llm_output=last_raw,
                    error_message=f"API or unexpected error: {str(exc)}",
                    model=self.model,
                )

        return {
            "program": None,
            "raw_output": last_raw,
            "fault": last_fault,
            "warnings": [],
        }
