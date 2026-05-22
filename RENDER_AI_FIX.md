# Fix AI 502 errors on Render

## What was wrong

1. **Guardrails ran after loading LangChain + Anthropic** — even blocked requests could time out or OOM.
2. **RAG** loads `sentence-transformers` (~400MB RAM) on every allowed chat — too heavy for Render free tier.
3. **Missing `ANTHROPIC_API_KEY`** on Render → opaque 502 instead of a clear error.
4. Render HTTP proxy **~30s limit** — full LLM meals can still timeout; guardrail blocks are now instant.

## Code changes (deploy these)

- Guardrails run **before** the AI pipeline in `ChatView`.
- LLM client is **lazy-loaded** only when a message is allowed.
- `AI_ENABLE_RAG=false` by default on production.
- Stronger food rules for `hypertension` / `diabetes` (fries, coke, salty, etc.).
- `GET /api/v1/ai/health/` — check config without calling Claude.

## What you must do on Render

1. **Push / deploy** the updated `gymfuel_backend` to Render (Manual Deploy or git push).

2. **Environment variables** (Render → gymfuel-backend → Environment):

   | Key | Value |
   |-----|--------|
   | `ANTHROPIC_API_KEY` | Your Anthropic API key (`sk-ant-...`) — **required** |
   | `AI_ENABLE_RAG` | `false` (unless you upgraded RAM and seeded Chroma at build) |

3. **Redeploy** after saving env vars.

4. **Verify** (after deploy):

   ```bash
   # Login first, then:
   curl -H "Authorization: Bearer YOUR_ACCESS_TOKEN" \
     https://backend-gymfuel-2.onrender.com/api/v1/ai/health/
   ```

   Expect: `"anthropic_configured": true`

5. **Re-run sync test**:

   ```powershell
   cd "C:\Users\IBBI\Desktop\gym fuel\gymfuel"
   node test_frontend_api_sync.js
   ```

   TEST 10 guardrail should return **200** with `"blocked": true` in under a few seconds.

## If real meal AI still times out

That is normal on free tier for long Claude calls. Options:

- Upgrade Render plan / instance RAM.
- Use shorter prompts or `LLM_MAX_TOKENS` in env.
- Move LLM work to Celery worker (async) — future improvement.
