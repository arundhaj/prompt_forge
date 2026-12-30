"""Input limits shared by the options endpoint and (later) request validation.

Keep in step with the CHECK constraints in migrations/versions/0001_initial_schema.py.
"""

from datetime import timedelta

MAX_DRAFT_CHARS = 10_000
MAX_INSTRUCTION_CHARS = 10_000
MAX_TITLE_CHARS = 80
MAX_NOTE_CHARS = 120
MAX_CONTENT_CHARS = 100_000
MAX_FILES = 10
MAX_FILE_BYTES = 1_048_576
FILE_EXTENSIONS = (".md", ".txt", ".json", ".yaml", ".yml", ".py", ".ts", ".sql", ".pdf")

# A refine lease (prompts.refine_started_at) older than this is stale and no longer blocks
# delete; refine itself reuses it to decide whether it may take over.
REFINE_LEASE_TIMEOUT = timedelta(minutes=5)

# Stored when a prompt is created or renamed without a usable title.
DEFAULT_TITLE = "Untitled prompt"
