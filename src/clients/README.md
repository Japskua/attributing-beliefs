# Model clients

Code that sends one prompt to a model and returns its reply. Only the
collection scripts in `scripts/` use it. The analysis and the tests of the
instrument do not.

## Files

| File | Contents |
|---|---|
| `base.py` | `ModelConfig`, the settings of one model (its id, token limit, temperature and seed), and `LLMClient`, the interface every client follows. The file also holds direct clients for other providers, which the scripts here do not use |
| `openrouter.py` | `OpenRouterClient`, the client for hosted models, which are called through OpenRouter. `OPENROUTER_MODEL_CONFIGS` is a table of model settings. The models of this study are the ones that `scripts/run_study.py` names |
| `ollama.py` | The client for models served on the local machine by an OpenAI-compatible server (oMLX or Ollama). `create_local_client` builds one |

## How to use it

You do not call these files directly. `scripts/run_study.py` and
`scripts/run_after_review.py` create the clients they need.

- Hosted models need the environment variable `OPENROUTER_API_KEY`.
- Local models need a running local server. `ollama.py` lists the addresses
  it tries and the two variables that override them, `LOCAL_LLM_BASE_URL`
  and `LOCAL_LLM_API_KEY`.

In this study five models ran locally and the others through OpenRouter.
The lists are at the top of `scripts/run_study.py`.
