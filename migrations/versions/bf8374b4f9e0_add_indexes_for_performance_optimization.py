"""Add indexes for performance optimization

Revision ID: bf8374b4f9e0
Revises: a84a6d5a1806
Create Date: 2025-12-12 09:46:07.084389

"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision = 'bf8374b4f9e0'
down_revision = 'a84a6d5a1806'
branch_labels = None
depends_on = None


def upgrade():
    # パフォーマンス最適化のためのインデックスを追加
    op.create_index('idx_book_title', 'book', ['title'])
    op.create_index('idx_book_cached_at', 'book', ['cached_at'])
    op.create_index('idx_search_history_timestamp', 'search_history', ['timestamp'])
    
    # 不要なテーブルを削除（存在する場合のみ）
    op.execute("DROP TABLE IF EXISTS subscription CASCADE")


def downgrade():
    # インデックスを削除
    op.drop_index('idx_search_history_timestamp', table_name='search_history')
    op.drop_index('idx_book_cached_at', table_name='book')
    op.drop_index('idx_book_title', table_name='book')
