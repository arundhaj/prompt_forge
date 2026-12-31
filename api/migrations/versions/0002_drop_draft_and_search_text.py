"""drop prompts.draft and prompts.search_text; store the refine instruction on every refined version

Revision ID: 0002
Revises: 0001
Create Date: 2026-12-31 10:00:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

# revision identifiers, used by Alembic.
revision: str = '0002'
down_revision: Union[str, Sequence[str], None] = '0001'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

# The append-only trigger from 0001; switched off only around the data statements below.
_NO_UPDATE = "ALTER TABLE prompt_versions {} TRIGGER prompt_versions_no_update"


def upgrade() -> None:
    """Upgrade schema."""
    # 1. The old check forbids an instruction on 'refined' versions; drop it before backfilling.
    op.drop_constraint(op.f('ck_prompt_versions_instruction_only_rerefined'), 'prompt_versions', type_='check')

    # 2. Backfill the instruction from the prompt's draft for every refine-sourced version that has none:
    #    version 1 ('refined') and the old "re-refine from draft" versions ('rerefined', NULL instruction).
    #    Drafts of prompts that never got a version are lost when the column is dropped below.
    op.execute(_NO_UPDATE.format("DISABLE"))
    op.execute(
        """
        UPDATE prompt_versions AS v
        SET instruction = p.draft
        FROM prompts AS p
        WHERE p.id = v.prompt_id
          AND v.source IN ('refined', 'rerefined')
          AND v.instruction IS NULL
        """
    )
    op.execute(_NO_UPDATE.format("ENABLE"))

    # 3. instruction is present exactly on refine-sourced versions (restored/manual have none).
    op.create_check_constraint(
        op.f('ck_prompt_versions_instruction_matches_source'),
        'prompt_versions',
        "(source IN ('refined', 'rerefined')) = (instruction IS NOT NULL)",
    )

    # 4. Search moves to the title and the versions' text, so index those instead of search_text.
    op.drop_index('prompts_search_trgm', table_name='prompts', postgresql_using='gin', postgresql_ops={'search_text': 'gin_trgm_ops'})
    op.create_index('prompts_title_trgm', 'prompts', ['title'], unique=False, postgresql_using='gin', postgresql_ops={'title': 'gin_trgm_ops'})
    op.create_index('prompt_versions_content_trgm', 'prompt_versions', ['content'], unique=False, postgresql_using='gin', postgresql_ops={'content': 'gin_trgm_ops'})
    op.create_index('prompt_versions_instruction_trgm', 'prompt_versions', ['instruction'], unique=False, postgresql_using='gin', postgresql_ops={'instruction': 'gin_trgm_ops'})

    # 5. Drop the columns (search_text was written by the application; no trigger or function maintains it).
    op.drop_constraint(op.f('ck_prompts_draft_length'), 'prompts', type_='check')
    op.drop_column('prompts', 'search_text')
    op.drop_column('prompts', 'draft')


def downgrade() -> None:
    """Downgrade schema. The columns come back; draft is restored from each prompt's first refine instruction."""
    op.add_column('prompts', sa.Column('draft', sa.Text(), server_default=sa.text("''"), nullable=False))
    op.add_column('prompts', sa.Column('search_text', sa.Text(), server_default=sa.text("''"), nullable=False))
    op.create_check_constraint(op.f('ck_prompts_draft_length'), 'prompts', 'char_length(draft) <= 10000')

    # Version 1 was refined from the draft, so its instruction is the best guess for it.
    op.execute(
        """
        UPDATE prompts AS p
        SET draft = v.instruction
        FROM prompt_versions AS v
        WHERE v.prompt_id = p.id AND v.n = 1 AND v.source = 'refined' AND v.instruction IS NOT NULL
        """
    )
    # Rebuild search_text as the old application did: lower-cased title, labels, draft and latest content.
    op.execute(
        """
        UPDATE prompts AS p
        SET search_text = lower(concat_ws(
          E'\\n',
          p.title,
          (SELECT label FROM task_types WHERE code = p.task_type),
          (SELECT label FROM target_models WHERE code = p.target_model),
          p.draft,
          coalesce((SELECT content FROM prompt_versions WHERE prompt_id = p.id AND n = p.version_count), '')
        ))
        """
    )

    op.drop_index('prompt_versions_instruction_trgm', table_name='prompt_versions', postgresql_using='gin', postgresql_ops={'instruction': 'gin_trgm_ops'})
    op.drop_index('prompt_versions_content_trgm', table_name='prompt_versions', postgresql_using='gin', postgresql_ops={'content': 'gin_trgm_ops'})
    op.drop_index('prompts_title_trgm', table_name='prompts', postgresql_using='gin', postgresql_ops={'title': 'gin_trgm_ops'})
    op.create_index('prompts_search_trgm', 'prompts', ['search_text'], unique=False, postgresql_using='gin', postgresql_ops={'search_text': 'gin_trgm_ops'})

    # The old check allows an instruction only on 'rerefined' versions, so clear it on 'refined' ones.
    op.drop_constraint(op.f('ck_prompt_versions_instruction_matches_source'), 'prompt_versions', type_='check')
    op.execute(_NO_UPDATE.format("DISABLE"))
    op.execute("UPDATE prompt_versions SET instruction = NULL WHERE source = 'refined'")
    op.execute(_NO_UPDATE.format("ENABLE"))
    op.create_check_constraint(
        op.f('ck_prompt_versions_instruction_only_rerefined'),
        'prompt_versions',
        "instruction IS NULL OR source = 'rerefined'",
    )
