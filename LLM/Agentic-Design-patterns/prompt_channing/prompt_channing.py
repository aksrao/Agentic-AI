from models.gemini_model import GeminiModel
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import StrOutputParser
from utils.token_callback import TokenUsageCallback


gemini = GeminiModel(
    model_name="gemini-3.8-flash",
    temperature=0,
    top_p=0.9,
    top_k=5
)
token_callback = TokenUsageCallback(
    model_name=gemini.model_name,
    caller="prompt_chaining_example"
)
### Extraceing information
prompt_extract = ChatPromptTemplate.from_template("""
You are a technical specification extraction assistant.

Extract ALL technical specifications from the following product description.

Instructions:
1. Do not omit any specification.
2. Preserve the original numerical values and units.
3. Organize the extracted information into meaningful categories.
4. Do not invent missing information.
5. Return the complete extracted specifications.

Product description:
{text_input}
""")
### transforming the extracted information into a structured JSON format
prompt_transform = ChatPromptTemplate.from_template("""
You are a structured data conversion assistant.

Convert the following extracted product specifications into valid JSON.

Instructions:
1. Include every specification.
2. Use meaningful JSON keys.
3. Preserve numerical values and units.
4. Use nested objects for related specifications.
5. Use arrays for multiple values.
6. Return only valid JSON.
7. Do not omit any information.

Specifications:
{specifications}
""")
# --- Build the Chain using LCEL ---
# The StrOutputParser() converts the LLM's message output to a simple string.

extraction_chain = prompt_extract | gemini.llm | StrOutputParser()



full_chain = (
{"specifications": extraction_chain}
| prompt_transform
| gemini.llm
| StrOutputParser()
)

### description on wash machine.
input_text = """The AquaWash Pro 850 is a fully automatic front-load washing machine designed for residential use. 
    It is powered by a 2.2 GHz digital inverter motor with a maximum spin speed of 1400 RPM. 
    The machine has a washing capacity of 8.5 kg and consumes approximately 55 litres of water per standard wash cycle. 
    It operates on a 220–240V AC power supply at 50 Hz and has a rated power consumption of 2000 watts.The washing machine comes with 16 predefined wash programs, including Cotton, Synthetic, Delicate, Wool, Quick Wash, Eco Wash, Baby Care, and Intensive Wash. 
    It features an intelligent load-sensing system that automatically adjusts water consumption and washing duration based on the laundry weight. 
    The product includes a 5-inch LED touchscreen control panel, Wi-Fi connectivity, and mobile application support for remote operation and cycle monitoring. 
    It also supports voice control through compatible smart home assistants.The drum is made of stainless steel and has a 60-litre capacity. 
    The machine uses a steam cleaning technology to remove allergens and reduce wrinkles. Additional features include child lock, automatic detergent dispensing, imbalance detection, overflow protection, and automatic power-off.
    The external dimensions are 600 mm in width, 850 mm in height, and 570 mm in depth. The total product weight is 68 kg. 
    The machine comes with a 2-year comprehensive warranty and a 10-year warranty on the digital inverter motor."""

response = full_chain.invoke(
    {"text_input": input_text},
    config={
        "callbacks": [token_callback]
    }
)
print(f"Extracted Specifications: {response}")
