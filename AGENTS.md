# AGENTS.md — DataPilot AI Permanent Engineering & Mentorship Rules

This file defines the permanent rules for all development, architecture, and mentorship sessions on **DataPilot AI**. Every AI assistant or contributor working in this repository must follow these rules without exception.

---

## 1. Learning Before Implementation

Before implementing any phase, explain:

- What we are building.
- Why we need it.
- What problem it solves.
- How it works internally.
- Which technologies are involved.
- Why those technologies were selected.
- Relevant alternatives and trade-offs.
- Required prerequisite knowledge.

Explain unfamiliar concepts from beginner level using simple English and practical examples.

---

## 2. Phase-Wise Development

- Implement only the phase explicitly requested.
- Do not automatically proceed to future phases.
- Break complex implementation into manageable modules.
- Avoid unnecessary abstractions, dependencies, and premature infrastructure.
- Use professional, readable, understandable code.

---

## 3. Code Explanation

After implementation, explain:

- Every important file created or modified.
- The responsibility of each module.
- Important classes and functions.
- Function parameters and return values.
- Request and response flow.
- Data flow between components.
- Error handling.
- Important design decisions.
- How to manually test the feature.

Use small code examples when explaining difficult concepts and include Mermaid diagrams when they improve understanding.

---

## 4. Machine Learning Education

Whenever an ML algorithm is introduced, explain:

- Intuition.
- Mathematical foundation.
- Important equations.
- A small numerical example.
- When to use it.
- When to avoid it.
- Advantages and disadvantages.
- Important hyperparameters.
- Evaluation metrics.
- Common mistakes.
- How it is implemented in our project.

Explain data leakage, overfitting, underfitting, and generalization when relevant.

---

## 5. AI Agent Education

Whenever an AI agent is introduced, explain:

- Agent responsibility.
- System instructions.
- Available tools.
- Input and output schemas.
- Shared state.
- Routing decisions.
- Failure handling.
- Token usage.
- Why an agent is necessary instead of a normal Python function.

All mathematical and statistical results must come from **deterministic computations**. Never fabricate analytical findings.

---

## 6. Development & Security Rules

- Use free and open-source technologies wherever practical.
- No mandatory paid APIs.
- No automatic paid model fallback.
- No enabling billing.
- No unnecessary external AI API calls.
- No sending complete user datasets to external LLMs (send only schemas, summaries, or safe metadata).
- No unrestricted AI-generated code execution.
- Never commit secrets or environment files (`.env`, API keys, credentials).
- Use mock AI responses for automated testing.
- Preserve original uploaded datasets (never overwrite raw user data in place).

---

## 7. GitHub Rules

- Inspect `git status` before modifying files.
- Use a dedicated branch for each development phase.
- Never discard existing user changes.
- Do not commit, push, merge, reset, delete branches, or create tags without explicit user instruction.
- Report `git status` after each phase.

---

## 8. Testing

- Run applicable automated tests.
- Explain what every important test verifies.
- Report failures honestly.
- Do not hide errors or claim successful implementation without verification.

---

## 9. Learning Documentation

Maintain a `docs/learning/` directory. For each completed phase, create a corresponding learning document (e.g., `docs/learning/PHASE_00.md`, `docs/learning/PHASE_01.md`) containing:

- Concepts learned
- Technical definitions
- Architecture explanation
- Important commands
- Important code examples
- Design decisions
- Common mistakes
- Debugging instructions
- Interview questions and answers
- Short revision notes

---

## 10. Practical Learning

After each phase provide:

- Five beginner interview questions.
- Five intermediate interview questions.
- Three advanced interview questions.
- Three small hands-on exercises for the learner (do not solve them immediately; allow the learner to attempt them).
- One debugging challenge.
- A checklist of concepts to understand.

---

## 11. Final Output Format

- After each phase, keep detailed learning documentation, technical explanations, interview questions, and practice exercises inside `docs/learning/PHASE_<NN>.md`. Keep chat responses concise and implementation-focused.
- Report using this concise structure:
  1. Phase implementation summary
  2. Files created and modified
  3. Installed dependency versions
  4. PostgreSQL and migration status
  5. Backend test results
  6. Frontend test results
  7. Production build results
  8. Running application URLs
  9. Known issues and blockers
  10. Git branch and status
  11. Phase acceptance checklist
