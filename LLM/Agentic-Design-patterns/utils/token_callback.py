from langchain_core.callbacks import BaseCallbackHandler

from utils.logger import log_token_usage, get_logger


class TokenUsageCallback(BaseCallbackHandler):

    def __init__(self, model_name, caller):
        self.model_name = model_name
        self.caller = caller
        self.logger = get_logger(__name__)

    def on_llm_end(self, response, **kwargs):

        try:
            for generation_list in response.generations:
                for generation in generation_list:

                    usage = generation.message.usage_metadata or {}

                    input_tokens = usage.get("input_tokens")
                    output_tokens = usage.get("output_tokens")

                    if input_tokens is not None and output_tokens is not None:

                        log_token_usage(
                            model=self.model_name,
                            caller=self.caller,
                            input_tokens=input_tokens,
                            output_tokens=output_tokens
                        )

                        self.logger.info(
                            f"Token usage logged: "
                            f"input={input_tokens}, "
                            f"output={output_tokens}"
                        )

        except Exception:
            self.logger.exception("Token logging failed")