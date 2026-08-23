# Real-data setup

1. Create a virtual environment.
2. Install `backend/requirements.txt`.
3. Copy `.env.example` to `.env`.
4. Add your own API credentials:
   - `TAVILY_API_KEY` for live web search.
   - `OPENAI_API_KEY` (or `LLM_API_KEY`) for synthesis.
   - `GOOGLE_MAPS_API_KEY` for local competitor lookup.
5. Start with:
   `uvicorn backend.main:app --reload --port 8000`
6. Open `http://127.0.0.1:8000/`.

This package intentionally contains no API secrets. It also does not invent market curves, prices, scores, or risk levels when the LLM is unavailable.
