import os

# OpenRouter settings
OPENROUTER_API_KEY = os.getenv("OPENROUTER_API_KEY", "")
OPENROUTER_BASE_URL = "https://openrouter.ai/api/v1"

# Model tiering
# :free suffix routes through OpenRouter's free tier ($0 cost)
CHEAP_MODEL = "google/gemma-2-2b-it:free"      # Free, for extraction
SMART_MODEL = "qwen/qwen-2.5-7b-instruct:free" # Free, for generation
OPENROUTER_MODEL = SMART_MODEL                  # Default fallback

# Token budgets
LLM_MAX_TOKENS_SIMPLE = 1024   # extraction, classification (was 512 — too tight)
LLM_MAX_TOKENS_COMPLEX = 2048  # chapter writing

# Sentence-transformers model for clustering
EMBEDDING_MODEL = "all-MiniLM-L6-v2"

# Clustering settings
CLUSTER_MIN_SAMPLES = 2
MAX_CLUSTER_SUMMARIES = 50

# PDF parsing
PDF_CHUNK_MIN_CHARS = 500
MAX_ATOMIZER_CHARS = 1500
MAX_INTENT_CHARS = 3000

# OpenRouter rate limiting (free tier ~5 RPM)
SECONDS_BETWEEN_REQUESTS = 12
MAX_RETRIES = 3

# Max PDF upload size (50 MB)
MAX_PDF_SIZE_MB = 50
