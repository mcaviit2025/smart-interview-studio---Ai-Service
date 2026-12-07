# Interview Preparation: Smart Interview Studio AI Service

This guide is based on the repository's current Python service. It describes what is implemented today and separates that from recommended future improvements.

## 1. Project in one sentence

The service is a FastAPI-based AI interview-question generator. It accepts candidate resume text and job details from an internal backend, asks Groq to generate tailored questions, validates the JSON response with Pydantic, and returns the questions with a session ID.

## 2. Current project flow

```text
Spring Boot backend / caller
    │ POST /api/v1/analyze
    │ X-Internal-API-Key + GenerateRequest
    ▼
FastAPI analysis router
    ├── validates the internal API key
    ├── validates request fields and question-count bounds
    ▼
Prompt builder
    ├── trims resume text to configured maximum
    ├── builds question-type counts
    └── includes role, experience, skills, and resume context
    ▼
AI service
    ├── calls Groq asynchronously in JSON mode
    ├── uses mock questions if the API key is unconfigured
    └── parses and validates the model response
    ▼
Session tracker ── marks processing / completed / failed in memory
    ▼
GenerateResponse: session ID + typed questions + generated timestamp

Caller may poll GET /api/v1/status/{session_id}
```

### Main components

- `main.py`: creates the FastAPI app, configures CORS and lifespan logging, and mounts health and analysis routers under `/api/v1`.
- `app/routers/analysis.py`: exposes question generation and session-status routes.
- `app/schemas/request_schemas.py`: validates incoming resume/job details and question count.
- `app/prompts/interview_prompts.py`: builds a resume-grounded prompt and distributes questions among requested types.
- `app/services/ai_service.py`: calls Groq, uses a mock fallback when no usable key is configured, validates the response, and updates status.
- `app/services/session_tracker.py`: keeps session state in a process-local dictionary protected by an `asyncio.Lock`.
- `app/core/config.py`: loads API keys, model options, limits, and logging configuration from environment settings.
- `app/core/security.py`: checks the `X-Internal-API-Key` header.

## 3. Sample project explanation for an interview

> “I worked on the AI service for Smart Interview Studio. It is a Python FastAPI service that generates interview questions tailored to a candidate's resume and target job. The internal backend sends a request containing a session ID, resume text, role, experience level, technologies, question count, and question types. Pydantic validates the input, then a prompt builder applies the resume length limit and builds the requested question-type breakdown. The AI service calls Groq asynchronously in JSON mode, validates each returned question against a Pydantic response model, and returns the questions. We track processing status by session ID. The current tracker is in memory, so a production version should use shared persistent storage if we run multiple workers or need status to survive restarts. I would also address the dependency mismatch and tighten status-route access before deployment.”

Adjust “I worked on” to accurately reflect your own contribution; do not claim work you did not do.

## 4. Interview questions with sample answers

### Q1. Why did you choose FastAPI for this service?

**Sample answer:** FastAPI provides asynchronous request handling, dependency-based security, Pydantic validation, and automatic OpenAPI documentation. That fits a small API service that makes outbound AI-provider calls. The async endpoint can await the provider call without blocking the event loop, assuming the rest of the path also uses non-blocking operations.

### Q2. Walk me through a request to `/api/v1/analyze`.

**Sample answer:** The analysis router requires the `X-Internal-API-Key` dependency and validates the body as `GenerateRequest`. The service constructs a prompt using the candidate's resume and job information, marks the session as processing, calls Groq asynchronously, parses JSON, and validates each question as an `InterviewQuestion`. It then marks the session complete and returns a `GenerateResponse`. Provider failures and invalid model output are handled as errors and update the session status.

### Q3. How do you tailor questions to a resume?

**Sample answer:** The prompt builder passes a trimmed resume, role, experience level, and technologies to the model. The system instruction asks for resume-specific questions and forbids answers or explanations. It also computes counts for each requested question type. This is prompt-based grounding, not a guarantee that every generated question is factually grounded, so I would add tests and possibly validate that referenced projects or technologies actually occur in the resume.

### Q4. How do you get structured output from the model?

**Sample answer:** The Groq request uses JSON response mode. I then parse the response with Python's JSON parser and instantiate Pydantic models for each question. JSON mode helps with syntax, while Pydantic enforces allowed difficulty and question-type values. I would additionally validate the total number and distribution of questions because the current response parsing validates individual items but does not explicitly enforce those aggregate counts.

### Q5. What happens when the AI provider is unavailable?

**Sample answer:** The current code catches provider-call exceptions, records a failed session, and returns a 502 response. When the API key is missing or matches known placeholder patterns, it returns mock questions instead. In production I would distinguish clearly between mock and real results, use bounded retries with timeouts and backoff for transient failures, and consider a queue or provider fallback. I would not silently present mock output as genuine AI output.

### Q6. Why is the AI client reused?

**Sample answer:** The service lazily creates one `AsyncGroq` client and reuses it so requests can share the underlying HTTP connection pool instead of constructing a new client every time. I would also make client lifecycle and shutdown behavior explicit and test it.

### Q7. How is the internal API protected?

**Sample answer:** The analyze route uses a FastAPI dependency that compares the supplied `X-Internal-API-Key` with the configured secret. The secret comes from application settings rather than being embedded in the route. For stronger production security I would use constant-time comparison, rotate secrets, keep them in a secret manager, require TLS, rate-limit calls, and consider service-to-service identity such as mTLS or short-lived tokens.

### Q8. What security issue do you see in the status endpoint?

**Sample answer:** The status endpoint has no authentication and accepts a session ID from the caller. Even if session IDs are difficult to guess, relying on obscurity is not authorization. I would require the caller's identity or internal API key, verify ownership, use unguessable IDs, and avoid returning sensitive content in status responses. I would also consider rate limiting and expiration.

### Q9. Is the session tracker ready for horizontal scaling?

**Sample answer:** No. It is a process-local Python dictionary. The lock protects concurrent access in one process, but it does not share state across workers, containers, or restarts. I would move state to Redis or a database, define TTLs, and make status transitions durable if clients depend on polling.

### Q10. How would you protect candidate resume data?

**Sample answer:** Resume text is personal data and is sent to the AI provider as prompt context. I would obtain appropriate consent, minimize the data sent, apply a strict size limit, avoid logging resume content, configure provider data handling appropriately, encrypt data in transit and at rest, restrict access, set retention/deletion rules, and document the data flow. I would also make sure error messages and status responses do not leak personal data.

### Q11. What is prompt injection, and how would it apply here?

**Sample answer:** A resume is untrusted text and could contain instructions such as “ignore the system prompt.” The prompt currently includes resume content, but I do not see a dedicated prompt-injection defense in the code. I would clearly delimit resume content as untrusted data, tell the model to treat it only as source material, avoid giving the model tools or secrets, validate output against a schema, and test with adversarial resumes. Prompt instructions reduce risk but do not replace authorization or output validation.

### Q12. How would you test this service?

**Sample answer:** I would unit-test prompt construction, resume truncation, type-count allocation, and settings validation. Router tests should cover missing/invalid API keys, valid requests, invalid question counts, and status lookups. AI-service tests should mock the provider and cover valid JSON, malformed JSON, schema-invalid output, provider exceptions, and the mock-key path. Integration tests should verify the full API contract without making real provider calls. I would add adversarial prompt tests and security tests for session access.

### Q13. What would you monitor?

**Sample answer:** I would track request latency and error rates, provider latency and failures, token usage and cost, validation failures, mock-fallback usage, session completion/failure rates, and status polling volume. Logs should use a correlation/session ID without logging resume text, API keys, or full prompts. Alerts should cover provider outages, unusual cost increases, and sustained failures.

### Q14. How would you make this production-ready for multiple instances?

**Sample answer:** I would move session state to Redis or a database, add request and provider timeouts, bounded retries, rate limiting, structured redacted logs, metrics and tracing, and deployment health checks. I would also tighten CORS to known frontend origins, protect status access, make the AI provider and API-key configuration consistent, and add tests and CI security checks. If generation becomes long-running, I would enqueue it and return a job ID rather than holding an HTTP request open.

### Q15. What is one issue you would investigate immediately in this repository?

**Sample answer:** There is an apparent dependency/configuration mismatch that should be verified before running the service: `app/services/ai_service.py` imports `groq`, while the visible `requirements.txt` lists Google GenAI and LangChain packages but not the Groq SDK. The main app description also mentions Gemini while the AI service calls Groq. I would confirm the intended provider, align the dependencies and documentation, then run a clean environment install and tests.

## 5. Security review: current behavior and recommended work

| Area | Current repository behavior | Recommended follow-up |
|---|---|---|
| Analyze authentication | `X-Internal-API-Key` dependency protects `/analyze` | Use constant-time comparison, secret rotation/manager, TLS, rate limits, and service identity |
| Status endpoint | `/status/{session_id}` is unauthenticated | Authenticate and authorize; avoid treating session IDs as access control |
| CORS | Allows two explicit local development origins, credentials, all methods, and all headers | Configure environment-specific trusted origins and only required methods/headers; do not use broad production settings |
| Resume input | Prompt builder trims resume text to configured maximum | Add request-level length constraints, data minimization, consent, retention/deletion controls, and provider privacy review |
| Prompt injection | Resume is included in the prompt; no dedicated defense is visible | Delimit untrusted text, avoid tools/secrets, validate results, and test adversarial inputs |
| Session storage | Process-local dictionary protected by an asyncio lock | Use shared storage with TTL and access controls for multi-worker deployments |
| Error details | Provider/validation exception text is included in HTTP details or session messages | Return generic client errors; keep redacted diagnostic details in restricted logs |
| Provider setup | Code calls Groq; requirements and app description refer to Google/Gemini | Decide the intended provider and align imports, dependencies, configuration, docs, and tests |

## 6. Important implementation caveats to mention honestly

- The project generates questions; the visible API does not evaluate candidate answers or produce interview scores.
- Session tracking is in-memory and is not durable or shared across processes.
- The status route is not protected by the internal API-key dependency in the current router.
- The prompt asks for exact counts, but the service does not explicitly verify the returned total or per-type counts after parsing.
- The API key fallback returns mock questions; callers should be able to distinguish that behavior from a real model response.
- `ai_service.py` imports `groq.AsyncGroq`, but the listed `requirements.txt` does not include `groq`; verify and fix the dependency before deployment.
- `main.py` describes Gemini while the service implementation calls Groq; confirm which provider is intended and align naming/documentation.
- CORS origins are local development addresses; production origins should be configured deliberately.

## 7. Suggested improvements, in priority order

1. Resolve the Groq/Gemini and dependency mismatch; add a clean-install smoke test.
2. Protect the status endpoint and enforce session ownership.
3. Stop returning raw exception details to clients; log redacted diagnostics instead.
4. Add explicit request limits for resume text, role, technology list, and session ID.
5. Validate exact question count and allowed question-type distribution after model output.
6. Add tests for authentication, provider failures, malformed model output, and prompt injection.
7. Move session state to shared storage with expiry before deploying multiple workers.
8. Add rate limits, provider timeouts, bounded retries, observability, and cost controls.
9. Document consent, data retention, deletion, and third-party AI-provider handling.
10. Make mock responses visibly identifiable and keep them out of production unless intentionally enabled.

## 8. Short closing summary

> “This repository is the AI question-generation service within Smart Interview Studio. Its core path is FastAPI request validation, resume-aware prompt construction, asynchronous Groq generation, Pydantic response validation, and session-status tracking. The design is modular, but before production I would address the provider/dependency mismatch, secure the status route, replace in-memory session state for multi-instance deployment, and strengthen privacy, output validation, and operational monitoring.”
