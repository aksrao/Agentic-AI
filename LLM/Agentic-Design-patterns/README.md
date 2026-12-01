# Agentic Design Patterns — Chapter 1: Prompt Chaining with LangChain Expression Language (LCEL)

## 1. Introduction: Building blocks of Agentic AI

When we talk about Agentic AI, we often focus on autonomous agents, tool calling, planning, reasoning and multi-agent systems.

But before building complex autonomous systems, it is important to understand the fundamental design patterns that make these systems work.

One such fundamental pattern is **Prompt Chaining**.

Prompt chaining is a design pattern in which a complex task is divided into smaller, sequential subtasks. The output of one LLM operation becomes the input to the next operation.

Instead of asking an LLM to perform multiple tasks in one large prompt, we create a sequence of smaller, focused operations.

This provides better control over the workflow, makes debugging easier and allows us to inspect intermediate outputs.

In this chapter, we will implement prompt chaining using:

- Python
- LangChain
- LangChain Expression Language (LCEL)
- Google Gemini
- Custom logging
- Token usage callbacks

Our example will extract technical specifications from a washing machine product description and transform them into structured JSON.

---

## 2. Understanding the Prompt Chaining pattern

Imagine receiving a product description containing technical specifications.

For example:

"The AquaWash Pro 850 is a fully automatic front-load washing machine. It has an 8.5 kg washing capacity, a 2.2 GHz digital inverter motor, a maximum spin speed of 1400 RPM, a 60-litre stainless steel drum and Wi-Fi connectivity."

We want to convert this unstructured description into structured JSON.

We could ask an LLM to extract and structure everything in one prompt.

However, we will divide this into two operations.

**Stage 1: Information extraction**

Extract all technical specifications from the product description.

**Stage 2: Information transformation**

Convert the extracted specifications into a structured JSON object.

The output of Stage 1 becomes the input of Stage 2.

### Workflow architecture

Product Description → Extraction Prompt → Gemini → Extracted Specifications → Transformation Prompt → Gemini → Structured JSON

This is the basic idea behind prompt chaining.

---

## 3. Understanding the architecture

Before writing the code, let's understand the components.

| Component | Responsibility |
|---|---|
| ChatPromptTemplate | Defines the instructions and input variables |
| Gemini | Processes the prompt and generates a response |
| StrOutputParser | Converts the model's message into a string |
| LCEL | Connects individual components into a workflow |
| TokenUsageCallback | Captures token usage from model calls |
| Logger | Persists application logs and token records |

The interesting part is that we don't manually invoke each component and pass the results around.

LCEL allows us to connect components using the pipe operator (`|`).

For example:

`prompt_extract | gemini.llm | StrOutputParser()`

This creates a Runnable sequence.

---

## 4. Understanding LangChain Expression Language (LCEL)

LCEL provides a declarative way to compose LangChain components into execution pipelines.

Consider:

`extraction_chain = prompt_extract | gemini.llm | StrOutputParser()`

This represents three sequential operations:

1. `prompt_extract` formats the input using the prompt template.
2. `gemini.llm` sends the formatted prompt to Gemini.
3. `StrOutputParser()` extracts the generated text as a Python string.

Instead of manually executing these three operations, LCEL manages the sequence.

We can execute the entire chain using:

`extraction_chain.invoke({"text_input": input_text})`

### Understanding the dictionary mapping

One interesting LCEL feature is dictionary-based composition.

Consider:

`{"specifications": extraction_chain}`

This creates a mapping that executes the extraction chain and stores its output under the key `specifications`.

The next prompt expects a variable called `{specifications}`.

Therefore, the output from the first chain is automatically passed into the second prompt.

This is how we connect multiple LLM operations without manually managing intermediate values.

---

## 5. Implementing Prompt Chaining

### Step 1: Initialize the Gemini model

We first initialize Gemini through a reusable model wrapper.

```python
from models.gemini_model import GeminiModel

gemini = GeminiModel(
    model_name="YOUR_VALID_GEMINI_MODEL",
    temperature=0,
    max_output_tokens=400,
    top_p=0.9,
    top_k=5
)
```

Why create a separate model class?

Rather than initializing the model independently in every project module, we centralize configuration and API initialization.

This makes it easier to reuse the same model configuration across different agentic design patterns.

### Step 2: Create the extraction prompt

```python
from langchain_core.prompts import ChatPromptTemplate

prompt_extract = ChatPromptTemplate.from_template("""
You are a technical specification extraction assistant.

Extract ALL technical specifications from the following
product description.

Instructions:
1. Do not omit any specification.
2. Preserve numerical values and units.
3. Do not invent missing information.
4. Organize the specifications into meaningful categories.

Product description:
{text_input}
""")
```

The variable `{text_input}` is a placeholder.

When we invoke the chain, the supplied dictionary value replaces this placeholder.

### Step 3: Create the transformation prompt

```python
prompt_transform = ChatPromptTemplate.from_template("""
Convert the following extracted product specifications
into a valid JSON object.

Instructions:
1. Include every extracted specification.
2. Use meaningful JSON keys.
3. Preserve numerical values and units.
4. Use nested objects for related specifications.
5. Return only valid JSON.

Specifications:
{specifications}
""")
```

Notice that this prompt expects `{specifications}`.

This matches the dictionary key we will use when connecting the two chains.

### Step 4: Build the extraction chain

```python
from langchain_core.output_parsers import StrOutputParser

extraction_chain = (
    prompt_extract
    | gemini.llm
    | StrOutputParser()
)
```

This is our first LLM workflow.

It accepts a product description and returns extracted technical specifications as text.

### Step 5: Build the complete chain

```python
full_chain = (
    {"specifications": extraction_chain}
    | prompt_transform
    | gemini.llm
    | StrOutputParser()
)
```

This is where the actual prompt chaining happens.

The execution sequence is:

1. Run the extraction chain.
2. Store its output under `specifications`.
3. Pass that output to `prompt_transform`.
4. Send the transformation prompt to Gemini.
5. Convert the final response into a string.

### Step 6: Execute the workflow

```python
input_text = """
The AquaWash Pro 850 is a fully automatic front-load
washing machine with an 8.5 kg washing capacity.

It has a 2.2 GHz digital inverter motor,
a maximum spin speed of 1400 RPM,
and a 60-litre stainless steel drum.

It consumes approximately 55 litres of water per
standard wash cycle and operates on a 220-240V AC
power supply at 50 Hz.

It includes 16 wash programs, Wi-Fi connectivity,
a 5-inch LED touchscreen and steam cleaning technology.

Its dimensions are 600 x 850 x 570 mm,
and its weight is 68 kg.
"""

response = full_chain.invoke({
    "text_input": input_text
})

print(response)
```

The expected output should be a JSON representation of the extracted product specifications.

Note: `StrOutputParser()` returns a string. It does not validate whether the response is valid JSON. For actual JSON parsing and validation, we should use `JsonOutputParser` or a schema-based approach such as Pydantic.

---

## 6. Adding observability: Tracking LLM token usage

Building an LLM workflow is only one part of the implementation.

In real-world applications, we also need to understand:

- How many tokens does each LLM operation consume?
- Which model is being invoked?
- Which application workflow triggered the request?
- How much does each operation contribute to overall usage?

For this, I implemented a custom token usage callback.

### Why use callbacks?

Our LCEL chain invokes `gemini.llm` directly.

It does not call a custom Python method such as `generate_response()` that contains token logging logic.

LangChain callbacks allow us to observe model execution events without modifying the chain itself.

For example:

- `on_llm_start`: Called when an LLM operation starts.
- `on_llm_end`: Called when an LLM operation completes.
- `on_llm_error`: Called when an LLM operation fails.

We use `on_llm_end` to inspect the response and retrieve usage metadata.

Conceptually:

```python
from langchain_core.callbacks import BaseCallbackHandler

class TokenUsageCallback(BaseCallbackHandler):

    def __init__(self, model_name, caller):
        self.model_name = model_name
        self.caller = caller

    def on_llm_end(self, response, **kwargs):

        for generations in response.generations:
            for generation in generations:

                message = getattr(
                    generation,
                    "message",
                    None
                )

                usage = (
                    getattr(message, "usage_metadata", None)
                    or {}
                )

                input_tokens = usage.get("input_tokens")
                output_tokens = usage.get("output_tokens")

                if input_tokens is not None and output_tokens is not None:
                    # Send usage to the logging function
                    pass
```

The actual implementation calls our existing `log_token_usage()` function to persist the records.

We attach the callback when invoking the chain:

```python
token_callback = TokenUsageCallback(
    model_name=gemini.model_name,
    caller="prompt_chaining_example"
)

response = full_chain.invoke(
    {"text_input": input_text},
    config={
        "callbacks": [token_callback]
    }
)
```

An important advantage is that the callback is propagated through the nested LCEL workflow.

Since our workflow contains two Gemini calls, we can capture token usage for both operations.

### Observed execution

During my implementation, I received the following logs:

```text
Token usage logged: input=334, output=396
Token usage logged: input=30, output=218
```

This confirmed that the callback was receiving usage information from both model calls.

However, the second call's unusually small input token count led me to investigate the intermediate output and understand how data flows between LCEL components.

This is an important lesson: observability is not just about collecting metrics. It also helps us investigate unexpected application behaviour.

---

## 7. Debugging the workflow

During implementation, I encountered an interesting issue.

The final LLM response was:

"It looks like the specifications were cut off at the end of your message! Please paste the technical specifications."

Initially, this looked like a prompt engineering problem.

However, instead of immediately changing the prompts, I separated the execution stages.

```python
# Execute extraction independently

extracted = extraction_chain.invoke({
    "text_input": input_text
})

print("EXTRACTION OUTPUT:")
print(extracted)
```

Then I inspected the second prompt:

```python
transformed = prompt_transform.invoke({
    "specifications": extracted
})

print("TRANSFORMATION PROMPT:")
print(transformed)
```

This allowed me to inspect the intermediate data rather than treating the entire chain as a black box.

The lesson:

**Always inspect intermediate outputs when debugging multi-stage LLM workflows.**

A failure in the final stage does not necessarily mean the final prompt is incorrect. The problem may originate in an earlier stage.

---

## 8. Important lessons learned

Through this implementation, I learned several important concepts.

**1. Prompt chaining is workflow composition.**

A complex task can be decomposed into smaller LLM operations, with each stage having a clearly defined responsibility.

**2. LCEL reduces orchestration code.**

The pipe operator allows us to compose prompts, models and parsers into reusable execution pipelines.

**3. Intermediate outputs matter.**

Debugging becomes easier when we inspect the output of every stage rather than looking only at the final response.

**4. Observability should be independent of business logic.**

Callbacks allow us to monitor LLM execution without adding token-tracking code to every prompt or chain.

**5. Structured output needs validation.**

Asking an LLM to return JSON does not guarantee valid JSON. Production workflows should parse and validate the result against a defined schema.

---

## 9. Is Prompt Chaining an Agentic AI pattern?

Prompt chaining is one of the important building blocks used in agentic systems.

However, it is important to distinguish a predefined LLM workflow from an autonomous agent.

In our implementation:

- The execution order is predefined.
- The next operation is already known.
- The LLM does not independently decide which operation to execute.
- There is no autonomous planning or tool selection.

Therefore, this implementation is a deterministic multi-step LLM workflow, not a fully autonomous agent.

But it establishes the foundation for more advanced systems.

For example, future implementations could introduce:

- Conditional routing based on extraction results.
- Validation and retry loops.
- Tool calling.
- Dynamic model selection.
- Agent-driven task planning.

These capabilities move us towards more sophisticated agentic architectures.

---

## 10. What's next?

This is the first implementation in my Agentic Design Patterns learning series.

My next step is to explore additional patterns and understand when each one is useful.

Planned topics:

1. Prompt Chaining
2. Routing
3. Parallelization
4. Reflection
5. Tool Use
6. Planning
7. Multi-Agent Collaboration

The objective is not just to understand these patterns theoretically, but to implement them, observe their behaviour, identify limitations and understand how they can be applied in production AI systems.

**The goal: Move from simply calling LLM APIs to engineering reliable, observable and composable AI workflows.**

#AgenticAI #LangChain #LCEL #LLM #GenerativeAI #AIEngineering #MLOps #Python