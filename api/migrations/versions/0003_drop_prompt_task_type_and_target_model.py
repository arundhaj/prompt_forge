"""drop prompts.task_type and prompts.target_model; index the latest-version task filter

Revision ID: 0003
Revises: 0002
Create Date: 2026-12-31 12:00:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

# revision identifiers, used by Alembic.
revision: str = '0003'
down_revision: Union[str, Sequence[str], None] = '0002'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema. The settings now come with each refine and live on prompt_versions."""
    # The Library task-type filter now reads the latest version's task_type.
    op.create_index('prompt_versions_by_task', 'prompt_versions', ['task_type', 'prompt_id'], unique=False)

    op.drop_index('prompts_by_task', table_name='prompts', postgresql_where=sa.text('deleted_at IS NULL'))
    op.drop_constraint(op.f('fk_prompts_task_type_task_types'), 'prompts', type_='foreignkey')
    op.drop_constraint(op.f('fk_prompts_target_model_target_models'), 'prompts', type_='foreignkey')
    op.drop_column('prompts', 'task_type')
    op.drop_column('prompts', 'target_model')


def downgrade() -> None:
    """Downgrade schema. Each prompt gets its latest version's settings, else the default option."""
    op.add_column('prompts', sa.Column('task_type', sa.String(), nullable=True))
    op.add_column('prompts', sa.Column('target_model', sa.String(), nullable=True))

    # Latest version first, then the is_default option, then (no default configured) the first option by sort order.
    for column, lookup in (('task_type', 'task_types'), ('target_model', 'target_models')):
        op.execute(
            f"""
            UPDATE prompts AS p
            SET {column} = coalesce(
              (SELECT v.{column} FROM prompt_versions AS v WHERE v.prompt_id = p.id AND v.n = p.version_count),
              (SELECT code FROM {lookup} WHERE is_default),
              (SELECT code FROM {lookup} ORDER BY sort_order, code LIMIT 1)
            )
            """
        )
        op.alter_column('prompts', column, nullable=False)

    op.create_foreign_key(op.f('fk_prompts_task_type_task_types'), 'prompts', 'task_types', ['task_type'], ['code'])
    op.create_foreign_key(op.f('fk_prompts_target_model_target_models'), 'prompts', 'target_models', ['target_model'], ['code'])
    op.create_index('prompts_by_task', 'prompts', ['task_type', sa.literal_column('updated_at DESC'), sa.literal_column('id DESC')], unique=False, postgresql_where=sa.text('deleted_at IS NULL'))

    op.drop_index('prompt_versions_by_task', table_name='prompt_versions')
