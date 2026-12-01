import os
from dotenv import load_dotenv
from langchain_google_genai import ChatGoogleGenerativeAI

from utils.logger import get_logger, log_token_usage

load_dotenv()


class GeminiModel:

    def __init__(
        self,
        model_name: str,
        api_key: str = None,
        temperature: float = 0,
        max_output_tokens: int = 2048,
        max_input_tokens: int = 2048,
        top_p: float = 0.95,
        top_k: int = 40,
        validate_connection: bool = True
    ):
        self.logger = get_logger(__name__)

        # 1. Load API key
        self.api_key = api_key or os.getenv("GOOGLE_API_KEY")

        if not self.api_key or not self.api_key.strip():
            raise ValueError(
                "Google API key is missing. "
                "Provide api_key or set GOOGLE_API_KEY in .env"
            )

        # 2. Store user configuration
        self.model_name = model_name
        self.temperature = temperature
        self.max_input_tokens = max_input_tokens
        self.logger.info("API key loaded successfully.")
        self.logger.info(f"Selected Gemini model: {self.model_name}")

        # 3. Initialize Gemini
        self.llm = ChatGoogleGenerativeAI(
            model=self.model_name,
            google_api_key=self.api_key,
            temperature=temperature,
            max_output_tokens=max_output_tokens,
            max_input_tokens=max_input_tokens,
            top_p=top_p,
            top_k=top_k
        )

        # 4. Validate API credentials and model access
        if validate_connection:
            self.validate_model_access()

    def validate_model_access(self):

        try:
            self.logger.info(
                f"Validating access to model: {self.model_name}"
            )

            # A small real API request
            response = self.llm.invoke(
                "Reply with only the word OK."
            )

            if not response.content:
                raise RuntimeError(
                    "Gemini responded, but returned empty content."
                )

            self.logger.info(
                f"API key and model access validated: {self.model_name}"
            )

            return True

        except Exception as e:
            self.logger.exception(
                f"Gemini validation failed for model: {self.model_name}"
            )

            raise RuntimeError(
                "Gemini validation failed. Check the API key, "
                "model availability, permissions, quota and network."
            ) from e