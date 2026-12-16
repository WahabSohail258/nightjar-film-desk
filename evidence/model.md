# Local model record for Notice 1

## Reproduce the run

The model is Qwen2.5-0.5B-Instruct, GGUF Q4_K_M from Qwen, revision `9217f5db79a29953eb74d5343926648285ec7e67`. License Apache 2.0. No fine tuning or adapters. The tokenizer is embedded in the same GGUF as the weights, so its file hash is the GGUF hash. [Model card and files](https://huggingface.co/Qwen/Qwen2.5-0.5B-Instruct-GGUF/tree/9217f5db79a29953eb74d5343926648285ec7e67) · [License](https://huggingface.co/Qwen/Qwen2.5-0.5B-Instruct-GGUF/blob/9217f5db79a29953eb74d5343926648285ec7e67/LICENSE)

| File | SHA-256 |
| --- | --- |
| qwen2.5-0.5b-instruct-q4_k_m.gguf, locally qwen.gguf | `74a4da8c9fdbcd15bd1f6d01d621410d31c6fc00986f5eb687824e7b93d7a9db` |
| llama-b8100-bin-ubuntu-x64.tar.gz | `b3904681289ef2e380f9bbe9649a1ade7944b79ac6b05376bdd4505caaa410cd` |

The runtime is llama.cpp b8100, build c0d043034, Linux x86-64 CPU. On this machine WSL2 reported an Intel Core i7-11800H with 16 logical CPUs and 7.6 GiB RAM. The server used four CPU threads, one slot, context 2048, zero GPU layers, offline mode and loopback port 18765. Each request uses native /completion, temperature 0, seed 17, a maximum of 12 output tokens, cache_prompt false and a grammar limiting the output to the two valid labels for its task. The full prompts and checks live in nightjar/model.py. [Runtime release](https://github.com/ggml-org/llama.cpp/releases/tag/b8100) · [Server parameters and completion API](https://github.com/ggml-org/llama.cpp/blob/b8100/tools/server/README.md)

Use the Docker commands in OPERATIONS.md for the tested container setup. The separate model image uses libgomp1 14.2.0-19 on Debian trixie. For a native run with Python 3.14, libstdc++ and libgomp1 installed, run the first command with network access once. The second verifies the model and runtime archive and starts the server from the prepared directory without downloading. Keep the directory outside the source tree.

```sh
python3 model_tool.py prepare "$HOME/.local/share/nightjar-model"
python3 model_tool.py serve "$HOME/.local/share/nightjar-model"
```

In a second Linux terminal with the project environment active, run the same handoff scenarios using each backend.

```sh
NIGHTJAR_TEST_MODE=stand-in python -m pytest -q -p no:cacheprovider tests/test_handoffs.py
NIGHTJAR_TEST_MODE=real python -m pytest -q -p no:cacheprovider tests/test_handoffs.py
```

## What the model can decide

The correspondent classifies the saved handling to select a review request. The examiner independently checks the current lab status under its own credential. For this demonstration only, an accepted review means the record shows lab confirmation. A return asks a person to follow up. The brief leaves this policy open. Neither agent can certify the physical condition of film. A review cannot change a job, its intake or the bill.

Names, tokens, message IDs, free text and order notes stay out of prompts. Caller identity sets the studio. The operator specifies an examiner and message ID. A wrong label, disagreement with the saved record, model outage or malformed response stops the agent. The agent log and receipt show where to resume. The stand-in implements the same policy directly. Only inference calls use the model.

## Evaluation and limits

The original examiner prompt predicted return on all six combinations. It missed both confirmed cases. After comparing four shorter prompts, the selected prompt produced these observed raw labels in Linux. The automated matrix also supplies unrelated instructions in free-text fields to check that the agent ignores them.

| Handling | Saved lab state | Correspondent focus | Examiner decision |
| --- | --- | --- | --- |
| ordinary | confirmed | ordinary | accept |
| ordinary | pending | ordinary | return |
| ordinary | refused | ordinary | return |
| sealed | confirmed | sealed | accept |
| sealed | pending | sealed | return |
| sealed | refused | sealed | return |

The selected prompts matched all 12 labels on the six combinations used during development. This measures the defined labels after prompt selection. It provides no independent estimate of performance on unfamiliar tasks. The tests also ran real agent programs against a restarted counter and deliberately injected an incorrect decision to verify the guard. A separate Docker run stopped the model mid-workflow and verified inbox recovery. Keep the deterministic checks and human escalation in place if model or prompt versions change.
