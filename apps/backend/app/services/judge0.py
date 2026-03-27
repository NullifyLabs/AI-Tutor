"""Judge0 API client service."""

import asyncio
import base64
import hashlib
import logging
from typing import Any

import httpx

from app.config import get_settings
from app.schemas.execution import Judge0Status

logger = logging.getLogger(__name__)

# Judge0 language IDs
# https://ce.judge0.com/languages
LANGUAGE_IDS = {
    "python": 71,  # Python 3.8.1
    "python3": 71,
    "javascript": 63,  # JavaScript (Node.js 12.14.0)
    "typescript": 74,  # TypeScript (3.7.4)
    "java": 62,  # Java (OpenJDK 13.0.1)
    "c": 50,  # C (GCC 9.2.0)
    "cpp": 54,  # C++ (GCC 9.2.0)
    "csharp": 51,  # C# (Mono 6.6.0.161)
    "go": 60,  # Go (1.13.5)
    "rust": 73,  # Rust (1.40.0)
    "ruby": 72,  # Ruby (2.7.0)
    "php": 68,  # PHP (7.4.1)
    "bash": 46,  # Bash (5.0.0)
    "sql": 82,  # SQL (SQLite 3.27.2)
}

LANGUAGE_NAMES = {
    71: "Python 3.8.1",
    63: "JavaScript (Node.js 12.14.0)",
    74: "TypeScript 3.7.4",
    62: "Java (OpenJDK 13.0.1)",
    50: "C (GCC 9.2.0)",
    54: "C++ (GCC 9.2.0)",
    51: "C# (Mono 6.6.0.161)",
    60: "Go 1.13.5",
    73: "Rust 1.40.0",
    72: "Ruby 2.7.0",
    68: "PHP 7.4.1",
    46: "Bash 5.0.0",
    82: "SQL (SQLite 3.27.2)",
}


class Judge0Error(Exception):
    """Exception for Judge0 API errors."""

    pass


class Judge0Service:
    """Service for interacting with Judge0 API."""

    def __init__(self):
        settings = get_settings()
        self.base_url = settings.judge0_url
        self.timeout = httpx.Timeout(30.0, connect=10.0)

        # Resource limits from project requirements
        self.cpu_time_limit = 5.0  # seconds
        self.memory_limit = 256000  # KB (256MB)
        self.max_output_size = 4096  # bytes (4KB - Judge0 limit)

    @staticmethod
    def get_language_id(language: str) -> int:
        """Get Judge0 language ID from language name."""
        language_lower = language.lower().strip()
        if language_lower not in LANGUAGE_IDS:
            raise Judge0Error(f"Unsupported language: {language}")
        return LANGUAGE_IDS[language_lower]

    @staticmethod
    def get_language_name(language_id: int) -> str:
        """Get human-readable language name."""
        return LANGUAGE_NAMES.get(language_id, f"Language {language_id}")

    @staticmethod
    def get_supported_languages() -> list[dict[str, Any]]:
        """Get list of supported languages."""
        return [
            {"id": lang_id, "name": name, "key": key}
            for key, lang_id in LANGUAGE_IDS.items()
            if key == key.lower()  # Avoid duplicates like python/python3
            for name in [LANGUAGE_NAMES.get(lang_id, key)]
        ]

    @staticmethod
    def encode_base64(text: str | None) -> str | None:
        """Encode text to base64."""
        if text is None:
            return None
        return base64.b64encode(text.encode("utf-8")).decode("utf-8")

    @staticmethod
    def decode_base64(text: str | None) -> str | None:
        """Decode base64 text."""
        if text is None:
            return None
        try:
            return base64.b64decode(text).decode("utf-8")
        except Exception:
            return text  # Return as-is if decoding fails

    @staticmethod
    def hash_code(code: str) -> str:
        """Generate SHA-256 hash of code."""
        return hashlib.sha256(code.encode("utf-8")).hexdigest()

    async def submit_code(
        self,
        code: str,
        language: str,
        stdin: str | None = None,
        expected_output: str | None = None,
    ) -> dict[str, Any]:
        """
        Submit code for execution.

        Returns the submission token for polling results.
        """
        language_id = self.get_language_id(language)

        payload = {
            "source_code": self.encode_base64(code),
            "language_id": language_id,
            "cpu_time_limit": self.cpu_time_limit,
            "memory_limit": self.memory_limit,
            "max_file_size": self.max_output_size,
        }

        if stdin:
            payload["stdin"] = self.encode_base64(stdin)

        if expected_output:
            payload["expected_output"] = self.encode_base64(expected_output)

        async with httpx.AsyncClient(timeout=self.timeout) as client:
            try:
                response = await client.post(
                    f"{self.base_url}/submissions?base64_encoded=true&wait=false",
                    json=payload,
                )
                response.raise_for_status()
                return response.json()
            except httpx.HTTPStatusError as e:
                logger.error(f"Judge0 submission error: {e.response.text}")
                raise Judge0Error(f"Failed to submit code: {e.response.status_code}")
            except httpx.RequestError as e:
                logger.error(f"Judge0 connection error: {e}")
                raise Judge0Error("Failed to connect to code execution service")

    async def get_submission(self, token: str) -> dict[str, Any]:
        """
        Get submission result by token.

        Returns the full submission data including output.
        """
        async with httpx.AsyncClient(timeout=self.timeout) as client:
            try:
                response = await client.get(
                    f"{self.base_url}/submissions/{token}?base64_encoded=true"
                )
                response.raise_for_status()
                data = response.json()

                # Decode base64 fields
                for field in ["stdout", "stderr", "compile_output", "message"]:
                    if data.get(field):
                        data[field] = self.decode_base64(data[field])

                return data
            except httpx.HTTPStatusError as e:
                logger.error(f"Judge0 get submission error: {e.response.text}")
                raise Judge0Error(f"Failed to get submission: {e.response.status_code}")
            except httpx.RequestError as e:
                logger.error(f"Judge0 connection error: {e}")
                raise Judge0Error("Failed to connect to code execution service")

    async def wait_for_result(
        self,
        token: str,
        max_wait: float = 30.0,
        poll_interval: float = 0.5,
    ) -> dict[str, Any]:
        """
        Poll for submission result until finished or timeout.
        """
        elapsed = 0.0
        while elapsed < max_wait:
            result = await self.get_submission(token)
            status_id = result.get("status", {}).get("id", 0)

            if Judge0Status.is_finished(status_id):
                return result

            await asyncio.sleep(poll_interval)
            elapsed += poll_interval

        raise Judge0Error("Execution timed out waiting for results")

    async def execute_code(
        self,
        code: str,
        language: str,
        stdin: str | None = None,
        wait: bool = True,
    ) -> dict[str, Any]:
        """
        Execute code and optionally wait for results.

        This is the main method for running practice code.
        """
        # Submit the code
        submission = await self.submit_code(code, language, stdin)
        token = submission.get("token")

        if not token:
            raise Judge0Error("No token received from submission")

        if not wait:
            return {
                "token": token,
                "status": "submitted",
                "status_id": Judge0Status.IN_QUEUE,
            }

        # Wait for result
        result = await self.wait_for_result(token)

        # Format response
        status = result.get("status", {})
        return {
            "token": token,
            "status": status.get("description", "Unknown"),
            "status_id": status.get("id", 0),
            "stdout": result.get("stdout"),
            "stderr": result.get("stderr"),
            "compile_output": result.get("compile_output"),
            "message": result.get("message"),
            "time": float(result.get("time", 0)) if result.get("time") else None,
            "memory": result.get("memory"),
            "exit_code": result.get("exit_code"),
        }

    async def run_test_case(
        self,
        code: str,
        language: str,
        stdin: str,
        expected_output: str,
    ) -> dict[str, Any]:
        """
        Run code against a test case.

        Returns result with pass/fail status.
        """
        submission = await self.submit_code(
            code, language, stdin, expected_output
        )
        token = submission.get("token")

        if not token:
            raise Judge0Error("No token received from submission")

        result = await self.wait_for_result(token)
        status = result.get("status", {})
        status_id = status.get("id", 0)

        return {
            "token": token,
            "status": status.get("description", "Unknown"),
            "status_id": status_id,
            "passed": status_id == Judge0Status.ACCEPTED,
            "stdout": result.get("stdout"),
            "stderr": result.get("stderr"),
            "compile_output": result.get("compile_output"),
            "time": float(result.get("time", 0)) if result.get("time") else None,
            "memory": result.get("memory"),
        }

    async def health_check(self) -> bool:
        """Check if Judge0 is available."""
        async with httpx.AsyncClient(timeout=self.timeout) as client:
            try:
                response = await client.get(f"{self.base_url}/about")
                return response.status_code == 200
            except Exception:
                return False
